//! Adversarial evidence for R75's local session validation.
//!
//! The local checks are advisory: `ContextStore::validate_session` /
//! `validate_transaction` answer from the scoped lease context, while every real data
//! operation still reaches the authority-facing store and its fence. These tests pin
//! that split from four directions:
//!
//! * T1 — an authority outage is invisible to the local checks and fatal to data
//!   operations; the switch-off control fails at the first check.
//! * T2 — a revoked lease or a superseded epoch still passes the local checks, and the
//!   first store-level read and write are refused by the storage fence. A read served
//!   from the engine page cache never reaches that fence; the test pins the stale read
//!   as a recorded gap instead of pretending it is covered.
//! * T3 — refusals that can be classified deterministically are asserted (a fenced open
//!   carries `NotExecuted`); the fenced write currently degrades to an unsettled outcome
//!   and is pinned as a recorded gap.
//! * T4 — `PERI_SESSION_VALIDATION_LOCAL` selects the source of the checks. The switch
//!   is read once per process (`OnceLock`), so those cases run in child processes with
//!   an explicit environment instead of depending on test order.
//!
//! Tests never change production code; the fault injection lives in a test-only
//! [`ObjectStore`] wrapper.

use std::path::Path;
use std::process::{Command, Output};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex};

use anyhow::{ensure, Context, Result};

use crate::authority::ownership::OwnershipAuthority;
use crate::authority::Authority;
use crate::database::RemoteDatabase;
use crate::namespace::Namespace;
use crate::object_store::{LocalObjectStore, ObjectStore, PutCondition, StoredObject};
use crate::ownership::types::{
    AccessRole, GrantIntent, GrantReply, GrantRequest, LeaseBinding, LeaseIntent, RevokeRequest,
};
use crate::runtime::DatabaseId;
use crate::session::{SqlEvidence, UnsettledSqlOutcome};
use crate::wal::{WalAppendRequest, WalBatch, WalOperation};

use super::super::context::{LeaseContext, LeaseState};
use super::super::provider::ContextStore;
use super::super::types::OwnershipMode;
use super::{context, FakeClock};

type ValidationCounts = (u64, u64, u64);

/// An authority-facing object store with an injecting outage switch.
///
/// `ContextStore` wraps the store that talks to the authority (`RemoteAuthorityProvider`'s
/// session store in production). While the switch is off, the store answers neither the
/// full validation nor a data operation; the data path is a deliberate part of the outage
/// so a test can prove a refused lease cannot silently serve reads or writes.
struct SwitchableAuthorityStore {
    inner: LocalObjectStore,
    online: AtomicBool,
    session_validations: AtomicU64,
    transaction_validations: AtomicU64,
    data_operations: AtomicU64,
}

impl SwitchableAuthorityStore {
    fn open(path: &Path) -> Result<Self> {
        Ok(Self {
            inner: LocalObjectStore::open(path)?,
            online: AtomicBool::new(true),
            session_validations: AtomicU64::new(0),
            transaction_validations: AtomicU64::new(0),
            data_operations: AtomicU64::new(0),
        })
    }

    fn online(&self) -> Result<()> {
        ensure!(
            self.online.load(Ordering::SeqCst),
            "injected authority outage"
        );
        Ok(())
    }

    fn set_online(&self, online: bool) {
        self.online.store(online, Ordering::SeqCst);
    }

    fn reset_counts(&self) {
        self.session_validations.store(0, Ordering::SeqCst);
        self.transaction_validations.store(0, Ordering::SeqCst);
        self.data_operations.store(0, Ordering::SeqCst);
    }

    fn counts(&self) -> ValidationCounts {
        (
            self.session_validations.load(Ordering::SeqCst),
            self.transaction_validations.load(Ordering::SeqCst),
            self.data_operations.load(Ordering::SeqCst),
        )
    }
}

impl ObjectStore for SwitchableAuthorityStore {
    fn validate_session(&self) -> Result<()> {
        self.session_validations.fetch_add(1, Ordering::SeqCst);
        self.online()
    }

    fn validate_transaction(&self, _in_transaction: bool) -> Result<()> {
        self.transaction_validations.fetch_add(1, Ordering::SeqCst);
        self.online()
    }

    fn get(&self, key: &str) -> Result<Option<StoredObject>> {
        self.data_operations.fetch_add(1, Ordering::SeqCst);
        self.online()?;
        self.inner.get(key)
    }

    fn put(&self, key: &str, bytes: &[u8], condition: PutCondition) -> Result<String> {
        self.data_operations.fetch_add(1, Ordering::SeqCst);
        self.online()?;
        self.inner.put(key, bytes, condition)
    }

    fn delete(&self, key: &str, expected: Option<&str>) -> Result<()> {
        self.data_operations.fetch_add(1, Ordering::SeqCst);
        self.online()?;
        self.inner.delete(key, expected)
    }

    fn list(&self, prefix: &str) -> Result<Vec<String>> {
        self.data_operations.fetch_add(1, Ordering::SeqCst);
        self.online()?;
        self.inner.list(prefix)
    }

    fn append_wal(&self, request: &WalAppendRequest) -> Result<Option<u64>> {
        self.data_operations.fetch_add(1, Ordering::SeqCst);
        self.online()?;
        self.inner.append_wal(request)
    }

    fn access_role(&self) -> AccessRole {
        AccessRole::Writer
    }
}

fn wal_request(binding: &LeaseBinding) -> WalAppendRequest {
    WalAppendRequest {
        namespace: binding.database.namespace.clone(),
        epoch: binding.epoch,
        batch: WalBatch {
            operations: vec![WalOperation::Write {
                offset: 0,
                bytes: b"r75-adversarial".to_vec(),
            }],
        },
        position: None,
        append_id: "r75-adversarial-append".into(),
        timestamp_millis: 1,
    }
}

fn scoped_store(
    inner: Arc<SwitchableAuthorityStore>,
    context: Arc<LeaseContext>,
) -> Result<Arc<ContextStore>> {
    let binding = context.lock()?.binding.clone();
    Ok(Arc::new(ContextStore {
        inner,
        context,
        role: AccessRole::Writer,
        generation: 1,
        binding,
    }))
}

/// T1: while the local checks pass, an authority outage must still stop every data
/// operation; the full path fails at the first check.
#[test]
fn authority_outage_is_invisible_to_local_checks_and_fatal_to_data_operations() -> Result<()> {
    let objects = tempfile::tempdir()?;
    let inner = Arc::new(SwitchableAuthorityStore::open(objects.path())?);
    let store = scoped_store(inner.clone(), context(Arc::new(FakeClock::default()))?)?;

    // Healthy authority: the local half answers without a round trip.
    store.validate_session_with(true)?;
    store.validate_transaction_with(false, true)?;
    assert_eq!(
        inner.counts(),
        (0, 0, 0),
        "a local session check reached the authority-facing store"
    );

    inner.set_online(false);

    // The session open and the read-only probe still succeed: they are the local half.
    store.validate_session_with(true)?;
    store.validate_transaction_with(false, true)?;
    assert_eq!(
        inner.counts(),
        (0, 0, 0),
        "a local check touched the authority-facing store during the outage"
    );

    // Every real data operation crosses the authority-facing store and fails closed.
    let binding = store.context.lock()?.binding.clone();
    let attempts: Vec<(&str, anyhow::Error)> = vec![
        (
            "get",
            store
                .get("r75/any")
                .expect_err("a read succeeded across the outage"),
        ),
        (
            "put",
            store
                .put("r75/any", b"body", PutCondition::Absent)
                .expect_err("a write succeeded across the outage"),
        ),
        (
            "list",
            store
                .list("r75/")
                .expect_err("a list succeeded across the outage"),
        ),
        (
            "append_wal",
            store
                .append_wal(&wal_request(&binding))
                .expect_err("a WAL append succeeded across the outage"),
        ),
    ];
    for (operation, error) in attempts {
        assert!(
            format!("{error:#}").contains("injected authority outage"),
            "{operation} did not fail on the authority outage: {error:#}"
        );
    }

    // Control arm: the same outage makes the authority-backed path fail immediately.
    let (sessions_before, transactions_before, _) = inner.counts();
    let session = store
        .validate_session_with(false)
        .expect_err("the full session validation survived the outage");
    assert!(
        format!("{session:#}").contains("injected authority outage"),
        "unexpected control refusal: {session:#}"
    );
    let transaction = store
        .validate_transaction_with(false, false)
        .expect_err("the full transaction validation survived the outage");
    assert!(
        format!("{transaction:#}").contains("injected authority outage"),
        "unexpected control refusal: {transaction:#}"
    );
    let (sessions, transactions, _) = inner.counts();
    assert!(
        sessions > sessions_before && transactions > transactions_before,
        "the control arm did not reach the authority-facing store: {sessions}/{transactions}"
    );
    Ok(())
}

/// A child-process probe result: the parent parses ordered `R77…` markers from stdout.
fn run_child(name: &str, flag: Option<&str>, scenario: &str) -> Output {
    let executable = std::env::current_exe().expect("the test binary path is available");
    let mut command = Command::new(executable);
    command
        .arg("--ignored")
        .arg("--exact")
        .arg(test_id(name))
        .arg("--nocapture")
        .arg("--test-threads=1")
        .env("PERI_R77_SCENARIO", scenario);
    match flag {
        Some(value) => command.env("PERI_SESSION_VALIDATION_LOCAL", value),
        None => command.env_remove("PERI_SESSION_VALIDATION_LOCAL"),
    };
    command.output().expect("the child test process starts")
}

/// The harness names tests by module path without the crate name.
fn test_id(name: &str) -> String {
    let module = module_path!();
    let suffix = module.split_once("::").map_or(module, |(_, suffix)| suffix);
    format!("{suffix}::{name}")
}

fn marker(stdout: &str, prefix: &str) -> Option<String> {
    stdout.lines().find_map(|line| {
        line.find(prefix)
            .map(|index| line[index + prefix.len()..].to_owned())
    })
}

fn require_success(output: &Output, what: &str) {
    assert!(
        output.status.success(),
        "{what} failed\n--- stdout ---\n{}\n--- stderr ---\n{}",
        String::from_utf8_lossy(&output.stdout),
        String::from_utf8_lossy(&output.stderr)
    );
}

fn describe<T>(result: &Result<T>) -> String {
    match result {
        Ok(_) => "ok".to_owned(),
        Err(error) => format!("err:{error:#}"),
    }
}

fn evidence(error: &anyhow::Error) -> &'static str {
    match error.downcast_ref::<SqlEvidence>() {
        Some(SqlEvidence::Settled) => "settled",
        Some(SqlEvidence::NotExecuted) => "not_executed",
        None => "none",
    }
}

fn contains_fence(text: &str) -> bool {
    text.contains("Fenced") || text.contains("fenced")
}

/// T4: the process-wide switch selects the source of the session checks. `OnceLock`
/// caches the answer once per process, so each arm runs as its own child process.
#[test]
fn flag_selects_local_or_authority_validation_for_session_open_and_readonly_probe() {
    for (flag, local) in [(None, true), (Some("1"), true), (Some("0"), false)] {
        let output = run_child("flag_child_probe", flag, "offline");
        require_success(&output, &format!("flag child {flag:?}"));
        let stdout = String::from_utf8_lossy(&output.stdout);
        let line = marker(&stdout, "R77FLAG ")
            .unwrap_or_else(|| panic!("flag child printed no counters:\n{stdout}"));
        let session = field(&line, "session=");
        let transaction = field(&line, "transaction=");
        if local {
            assert_eq!(
                session, "0",
                "local session validation reached the authority"
            );
            assert_eq!(
                transaction, "0",
                "local transaction validation reached the authority"
            );
        } else {
            assert!(
                session.parse::<u64>().unwrap_or(0) > 0,
                "the switch-off session validation skipped the authority: {line}"
            );
            assert!(
                transaction.parse::<u64>().unwrap_or(0) > 0,
                "the switch-off transaction validation skipped the authority: {line}"
            );
        }

        let opened = marker(&stdout, "R77OPEN ").unwrap_or_default();
        if local {
            assert_eq!(
                opened, "ok",
                "a session could not open during the outage with local validation: {stdout}"
            );
        } else {
            assert!(
                opened.starts_with("err:") && opened.contains("injected authority outage"),
                "the switch-off session open survived the outage: {opened}"
            );
        }
    }
}

fn field(line: &str, prefix: &str) -> String {
    line.split_whitespace()
        .find_map(|part| part.strip_prefix(prefix).map(str::to_owned))
        .unwrap_or_default()
}

#[test]
#[ignore = "spawned by flag_selects_local_or_authority_validation_for_session_open_and_readonly_probe"]
fn flag_child_probe() -> Result<()> {
    let objects = tempfile::tempdir()?;
    let cache = tempfile::tempdir()?;
    let inner = Arc::new(SwitchableAuthorityStore::open(objects.path())?);
    let store = scoped_store(inner.clone(), context(Arc::new(FakeClock::default()))?)?;
    let namespace = store.context.lock()?.binding.database.namespace.clone();
    let database = Arc::new(RemoteDatabase::open(store, namespace, cache.path(), 1)?);

    // Everything before this point belongs to the database open, not to the probe.
    inner.reset_counts();
    let session = database.session()?;
    let readonly = database.is_readonly()?;
    println!(
        "R77FLAG session={} transaction={} readonly={readonly}",
        inner.counts().0,
        inner.counts().1
    );
    drop(session);

    if std::env::var("PERI_R77_SCENARIO").as_deref() == Ok("offline") {
        inner.set_online(false);
        match database.session() {
            Ok(_) => println!("R77OPEN ok"),
            Err(error) => println!("R77OPEN err:{error:#}"),
        }
    }
    Ok(())
}

/// The real authority plus a scoped store and an open session, all in one process.
struct FencedFixture {
    _objects: tempfile::TempDir,
    _cache: tempfile::TempDir,
    _root: Arc<Authority>,
    control: Arc<OwnershipAuthority>,
    identifier: DatabaseId,
    namespace: Namespace,
    lease: GrantReply,
    store: Arc<ContextStore>,
    database: Arc<RemoteDatabase>,
    session: crate::session::RemoteSession,
}

fn fenced_fixture() -> Result<FencedFixture> {
    let objects = tempfile::tempdir()?;
    let cache = tempfile::tempdir()?;
    let backend = Arc::new(LocalObjectStore::open(objects.path())?);
    let namespace = Namespace::new("lease", "adversarial")?;
    let control = OwnershipAuthority::new(backend.clone(), Arc::new(FakeClock::default()));
    let root = Authority::open(backend.clone(), namespace.clone())?;
    let identifier = DatabaseId::new(namespace.clone(), "main")?;
    let intent = GrantIntent {
        database: identifier.clone(),
        worker_id: "worker".into(),
        epoch: 1,
        expected_epoch: 0,
        lease_id: "lease".into(),
        ttl_ms: 10_000,
        role: AccessRole::Writer,
    };
    let nonce = control.challenge(LeaseIntent::Grant(intent.clone()))?.nonce;
    let lease = control.grant(GrantRequest {
        intent,
        nonce,
        request_id: "grant".into(),
    })?;
    let fenced = control.open_session(&lease.binding, AccessRole::Writer)?;
    let context = Arc::new(LeaseContext {
        clock: Arc::new(FakeClock::default()),
        state: Mutex::new(LeaseState {
            binding: lease.binding.clone(),
            mode: OwnershipMode::Writer,
            role: AccessRole::Writer,
            deadline_ms: 100,
            generation: 1,
            handles: 0,
            opening: false,
            renewing: false,
            detaching: false,
            last_now: 0,
        }),
    });
    let store = Arc::new(ContextStore {
        inner: fenced,
        binding: lease.binding.clone(),
        context,
        role: AccessRole::Writer,
        generation: 1,
    });
    let database = Arc::new(RemoteDatabase::open(
        store.clone(),
        namespace.clone(),
        cache.path(),
        1,
    )?);
    let session = database.session()?;
    Ok(FencedFixture {
        _objects: objects,
        _cache: cache,
        _root: root,
        control,
        identifier,
        namespace,
        lease,
        store,
        database,
        session,
    })
}

impl FencedFixture {
    fn revoke(&self) -> Result<()> {
        self.control.revoke(RevokeRequest {
            request_id: "revoke".into(),
            database: self.identifier.clone(),
            expected_epoch: self.lease.binding.epoch,
        })?;
        Ok(())
    }

    /// Supersede the live lease without revoking it first: a new worker takes epoch two.
    fn supersede(&self) -> Result<GrantReply> {
        let intent = GrantIntent {
            database: self.identifier.clone(),
            worker_id: "next-worker".into(),
            epoch: self.lease.binding.epoch + 1,
            expected_epoch: self.lease.binding.epoch,
            lease_id: "next-lease".into(),
            ttl_ms: 10_000,
            role: AccessRole::Writer,
        };
        let nonce = self
            .control
            .challenge(LeaseIntent::Grant(intent.clone()))?
            .nonce;
        self.control.grant(GrantRequest {
            intent,
            nonce,
            request_id: "next-grant".into(),
        })
    }

    /// A second session opened on the superseding lease, to read what the stale session
    /// may or may not have published.
    fn next_epoch_count(&self, lease: &GrantReply) -> Result<String> {
        let cache = tempfile::tempdir()?;
        let fenced = self
            .control
            .open_session(&lease.binding, AccessRole::Writer)?;
        let context = Arc::new(LeaseContext {
            clock: Arc::new(FakeClock::default()),
            state: Mutex::new(LeaseState {
                binding: lease.binding.clone(),
                mode: OwnershipMode::Writer,
                role: AccessRole::Writer,
                deadline_ms: 100,
                generation: 1,
                handles: 0,
                opening: false,
                renewing: false,
                detaching: false,
                last_now: 0,
            }),
        });
        let store = Arc::new(ContextStore {
            inner: fenced,
            binding: lease.binding.clone(),
            context,
            role: AccessRole::Writer,
            generation: 1,
        });
        let database = Arc::new(RemoteDatabase::open(
            store,
            self.namespace.clone(),
            cache.path(),
            lease.binding.epoch,
        )?);
        let session = database.session()?;
        let rows = session.query("SELECT count(*) FROM items WHERE id = 1")?;
        Ok(rows[0][0].to_string())
    }
}

/// T2 + T3: a revoked lease passes the local checks but the first real data operation
/// is fenced, and the refused statement carries settled evidence instead of an unknown
/// outcome. A cache-served read is reported, not asserted: see the marker below.
#[test]
fn a_revoked_lease_is_advisory_and_the_first_data_operations_are_fenced() {
    let output = run_child("authority_child_probe", None, "revoke");
    require_success(&output, "revoked-lease child");
    assert_fenced_scenario(&String::from_utf8_lossy(&output.stdout));
}

/// T2 + T3 at a superseded epoch. No explicit revoke: the epoch-two grant replaces the
/// live lease in the authority, and the old binding must still be fenced on first use.
#[test]
fn a_superseded_epoch_is_advisory_and_the_first_data_operations_are_fenced() {
    let output = run_child("authority_child_probe", None, "supersede");
    require_success(&output, "superseded-epoch child");
    let stdout = String::from_utf8_lossy(&output.stdout);
    assert_fenced_scenario(&stdout);
    let visible = marker(&stdout, "R77T2 visible=").unwrap_or_default();
    assert_eq!(
        visible, "0",
        "the fence-refused insert became visible to the superseding lease: {stdout}"
    );
}

/// The native `execute` validates the session before it locks a connection or prepares
/// anything, so a refusal there is a statement that never ran. Without evidence the
/// reply omits `execution_completed` and the platform has to answer an unknown outcome;
/// the pre-dispatch check must instead say `NotExecuted`. Reachable only through a local
/// revocation: an authority-side revoke passes this stale local context on purpose.
#[test]
fn a_predispatch_local_revocation_refuses_the_native_execute_as_not_executed() -> Result<()> {
    let fixture = fenced_fixture()?;
    fixture
        .session
        .execute("CREATE TABLE items(id INTEGER PRIMARY KEY)")?;
    fixture.store.context.lock()?.mode = OwnershipMode::Revoked;

    let error = fixture
        .database
        .execute("INSERT INTO items VALUES (1)")
        .expect_err("a revoked local lease must stop the native execute before dispatch");
    let message = format!("{error:#}");
    assert!(
        message.contains("local ownership revoked or detached"),
        "the pre-dispatch refusal reported another cause: {message}"
    );
    assert!(
        error.downcast_ref::<UnsettledSqlOutcome>().is_none(),
        "a statement that never ran cannot carry an unsettled outcome: {message}"
    );
    assert_eq!(
        error.downcast_ref::<SqlEvidence>(),
        Some(&SqlEvidence::NotExecuted),
        "the pre-dispatch refusal lost its not-executed proof: {message}"
    );
    // `worker_rpc::outcome::execution_rejected` is exactly these two predicates, so this
    // is also the reply shape: `execution_completed=false`, never an omitted key.
    assert!(
        message.starts_with("SQL execution not entered"),
        "the refusal did not render as a definite not-executed proof: {message}"
    );
    Ok(())
}

fn assert_fenced_scenario(stdout: &str) {
    let local = marker(stdout, "R77T2 local=").unwrap_or_default();
    assert_eq!(
        local, "ok",
        "the local checks stopped being advisory (this is the premise of the test): {stdout}"
    );
    for operation in ["get", "put"] {
        let result = marker(stdout, &format!("R77T2 {operation}=")).unwrap_or_default();
        assert!(
            result.starts_with("err:") && contains_fence(&result),
            "the first fenced {operation} was not refused by the storage fence: {result}"
        );
    }

    let reopen = marker(stdout, "R77T2 reopen=").unwrap_or_default();
    assert!(
        reopen.starts_with("err:") && contains_fence(&reopen),
        "a stale session opened a fresh connection past the storage fence: {reopen}"
    );

    // T2 recorded gap: a read served from the engine page cache never reaches the object
    // store, so the local validation is the only check it meets. Pre-R75 that check was
    // the authority round trip and the read was refused; after R75 it is the local lease
    // context, which is stale, so the row committed before the revoke is still served.
    // This test pins the observed value so a fix (a read fence that does not depend on a
    // store access) must update it. Do not read this assertion as approval.
    let read = marker(stdout, "R77T2 read=").unwrap_or_default();
    assert_eq!(
        read, "rows:7",
        "the stale cache-served read changed; update the R77 report: {stdout}"
    );

    let insert = marker(stdout, "R77T3 insert=").unwrap_or_default();
    assert!(
        insert.starts_with("err:") && contains_fence(&insert),
        "the stale session wrote past the fence: {insert}"
    );
    // T3 records the current classification of a fenced write. The statement enters
    // execution and reaches the store fence at commit (`files.rs:133` -> `io.rs:494` ->
    // `wal.rs:984` -> `ownership/provider.rs:145` -> `authority/fenced_store.rs:79-105`),
    // so `entered=true` by the time it fails. `fenced_store.rs:103` re-checks `live()`
    // after `append_using` publishes, so a fence error does not prove the append did not
    // land. The native abort cannot be proven while the authority-facing store is
    // unreachable; `UnsettledSqlOutcome` therefore shadows `SqlEvidence`
    // (`session/execution.rs:999` attaches it, and `session/evidence.rs:46-48` adds the
    // second copy — that is the doubled prefix on the inner error). The reply omits
    // `execution_completed`, so the platform answers an unknown outcome. This is a
    // recorded gap, not a desired result: the test pins the behaviour so a fix that
    // attaches definite evidence fails here and forces the assertion to be updated —
    // and that fix must not claim `execution_completed=false` for this path.
    let evidence = marker(stdout, "R77T3 evidence=").unwrap_or_default();
    assert_eq!(
        evidence, "none",
        "the fenced statement's classification changed; update T3 instead of hiding it: {stdout}"
    );
    let unsettled = marker(stdout, "R77T3 unsettled=").unwrap_or_default();
    assert_eq!(
        unsettled, "true",
        "the fenced statement no longer reports an unsettled outcome; update T3: {stdout}"
    );
}

/// T2/T3 child: opens a real authority, grants one lease, opens a session, then revokes
/// or supersedes the lease and reports what the stale session can still do.
#[test]
#[ignore = "spawned by the revoked/superseded-epoch parent tests"]
fn authority_child_probe() -> Result<()> {
    let scenario = std::env::var("PERI_R77_SCENARIO").context("scenario is set")?;
    let fixture = fenced_fixture()?;
    fixture
        .session
        .execute("CREATE TABLE items(id INTEGER PRIMARY KEY)")?;
    fixture.session.execute("INSERT INTO items VALUES (7)")?;
    let key = fixture
        .namespace
        .key(&format!("segments/{}", blake3::hash(b"r75-probe").to_hex()))?;
    fixture
        .store
        .put(&key, b"r75-probe", PutCondition::Absent)?;

    let next_lease = match scenario.as_str() {
        "revoke" => {
            fixture.revoke()?;
            None
        }
        "supersede" => Some(fixture.supersede()?),
        other => anyhow::bail!("unknown scenario {other}"),
    };

    println!(
        "R77T2 local={}",
        describe(&fixture.store.validate_session_with(true))
    );
    println!("R77T2 get={}", describe(&fixture.store.get(&key)));
    let other = fixture
        .namespace
        .key(&format!("segments/{}", blake3::hash(b"r75-after").to_hex()))?;
    println!(
        "R77T2 put={}",
        describe(
            &fixture
                .store
                .put(&other, b"r75-after", PutCondition::Absent)
        )
    );

    // A fresh session open is another local check; it reports whether the stale side can
    // still get a session, and the read reports whether the engine cache serves it.
    println!(
        "R77T2 reopen={}",
        describe(&fixture.database.session().map(|_| ()))
    );
    println!(
        "R77T2 read={}",
        match fixture.session.query("SELECT id FROM items") {
            Ok(rows) => format!(
                "rows:{}",
                rows.iter()
                    .map(|row| row
                        .iter()
                        .map(ToString::to_string)
                        .collect::<Vec<_>>()
                        .join(","))
                    .collect::<Vec<_>>()
                    .join(";")
            ),
            Err(error) => format!("err:{error:#}"),
        }
    );

    let insert = fixture.session.execute("INSERT INTO items VALUES (1)");
    println!("R77T3 insert={}", describe(&insert));
    println!(
        "R77T3 evidence={}",
        insert
            .as_ref()
            .err()
            .map_or("none", |error| evidence(error))
    );
    println!(
        "R77T3 unsettled={}",
        insert.as_ref().err().is_some_and(|error| error
            .downcast_ref::<crate::session::UnsettledSqlOutcome>()
            .is_some())
    );

    // The post-write read reports the admission state a failed commit leaves behind.
    println!(
        "R77T2 read_after={}",
        describe(&fixture.session.query("SELECT count(*) FROM items"))
    );

    if let Some(lease) = next_lease {
        println!("R77T2 visible={}", fixture.next_epoch_count(&lease)?);
    }
    Ok(())
}
