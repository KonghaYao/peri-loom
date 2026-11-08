use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{mpsc, Arc, Mutex};
use std::time::Duration;

use anyhow::Result;

use crate::authority::ownership::OwnershipAuthority;
use crate::authority::Authority;
use crate::database::RemoteDatabase;
use crate::namespace::Namespace;
use crate::object_store::{LocalObjectStore, ObjectStore, PutCondition, StoredObject};
use crate::ownership::types::{GrantIntent, GrantRequest, LeaseIntent, RevokeRequest};
use crate::runtime::DatabaseId;

use super::context::{LeaseContext, LeaseState};
use super::provider::{session_validation_local_for, ContextStore};
use super::types::{AccessRole, LeaseBinding, LeaseClock, OwnershipMode};

#[derive(Default)]
struct FakeClock(AtomicU64);

impl LeaseClock for FakeClock {
    fn now_ms(&self) -> Result<u64> {
        let now = self.0.load(Ordering::SeqCst);
        anyhow::ensure!(now != u64::MAX, "injected clock failure");
        Ok(now)
    }
}

fn context(clock: Arc<FakeClock>) -> Result<Arc<LeaseContext>> {
    Ok(Arc::new(LeaseContext {
        clock,
        state: Mutex::new(LeaseState {
            binding: LeaseBinding {
                database: DatabaseId::new(Namespace::new("lease", "tests")?, "main")?,
                root_incarnation: "root".into(),
                authority_term: 1,
                branch_incarnation: 1,
                epoch: 1,
                worker_id: "worker".into(),
                lease_id: "lease".into(),
                grant_id: "grant".into(),
                renewal_sequence: 0,
                role: AccessRole::Writer,
            },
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
    }))
}

#[test]
fn clock_error_permanently_revokes_check_and_description_until_fresh_acquire() -> Result<()> {
    for status in [false, true] {
        let clock = Arc::new(FakeClock::default());
        let context = context(clock.clone())?;
        context.check(None)?;
        clock.0.store(u64::MAX, Ordering::SeqCst);
        if status {
            assert!(context.description().is_err());
        } else {
            assert!(context.check(None).is_err());
        }
        clock.0.store(1, Ordering::SeqCst);
        assert_eq!(context.description()?.mode, OwnershipMode::Revoked);
        assert_eq!(context.lock()?.deadline_ms, 0);
        assert!(context.check(Some(true)).is_err());
    }
    Ok(())
}

#[test]
fn local_deadline_expires_without_controller_or_remote_io() -> Result<()> {
    let clock = Arc::new(FakeClock::default());
    let context = context(clock.clone())?;
    clock.0.store(99, Ordering::SeqCst);
    context.check(Some(false))?;
    clock.0.store(100, Ordering::SeqCst);
    assert!(context.check(Some(true)).is_err());
    assert_eq!(context.description()?.mode, OwnershipMode::Revoked);
    context.lock()?.deadline_ms = 200;
    assert!(context.check(None).is_err());
    Ok(())
}

#[test]
fn backwards_lease_clock_revokes_instead_of_extending_deadline() -> Result<()> {
    let clock = Arc::new(FakeClock::default());
    let context = context(clock.clone())?;
    clock.0.store(50, Ordering::SeqCst);
    context.check(None)?;
    clock.0.store(49, Ordering::SeqCst);
    assert!(context.check(None).is_err());
    assert_eq!(context.lock()?.mode, OwnershipMode::Revoked);
    Ok(())
}

#[test]
fn draining_admits_only_the_retirement_maintenance_scope() -> Result<()> {
    let context = context(Arc::new(FakeClock::default()))?;
    context.lock()?.mode = OwnershipMode::Draining;
    assert!(
        context.check(Some(false)).is_err(),
        "a normal write after drain must be refused"
    );
    {
        let _retiring = crate::maintenance::RetiringMaintenanceAuthorization::enter();
        context.check(Some(false))?;
        // Continuing a transaction was already permitted while draining; the scope's only
        // effect is to admit the retirement unit's non-transactional validation. It must not
        // change that existing boundary.
        context.check(Some(true))?;
        // The authorization is narrow: an expired lease still revokes.
        context.lock()?.deadline_ms = 0;
        assert!(context.check(Some(false)).is_err());
    }
    Ok(())
}

#[test]
fn acquiring_status_does_not_expire_uninitialized_deadline() -> Result<()> {
    let clock = Arc::new(FakeClock::default());
    let context = context(clock)?;
    {
        let mut state = context.lock()?;
        state.mode = OwnershipMode::Acquiring;
        state.deadline_ms = 0;
        state.opening = true;
    }
    assert_eq!(context.description()?.mode, OwnershipMode::Acquiring);
    Ok(())
}

#[test]
fn retired_generation_cannot_reuse_a_new_live_context() -> Result<()> {
    let objects = tempfile::tempdir()?;
    let context = context(Arc::new(FakeClock::default()))?;
    let store = ContextStore {
        inner: Arc::new(LocalObjectStore::open(objects.path())?),
        context: context.clone(),
        role: AccessRole::Writer,
        generation: 1,
        binding: context.lock()?.binding.clone(),
    };
    store.validate_session()?;
    store.validate_local()?;
    {
        let mut state = context.lock()?;
        state.generation = 2;
        state.binding.epoch = 2;
    }
    assert!(store.validate_session().is_err());
    assert!(store.validate_local().is_err());
    let key = context.lock()?.binding.database.namespace.key("HEAD")?;
    assert!(store.get(&key).is_err());
    Ok(())
}

#[test]
fn expired_native_writer_aborts_without_flushing_and_cold_recovers_acknowledged_tail() -> Result<()>
{
    let objects = tempfile::tempdir()?;
    let cache = tempfile::tempdir()?;
    let clock = Arc::new(FakeClock::default());
    let context = context(clock.clone())?;
    let namespace = context.lock()?.binding.database.namespace.clone();
    let backing = Arc::new(LocalObjectStore::open(objects.path())?);
    let binding = context.lock()?.binding.clone();
    let store = Arc::new(ContextStore {
        inner: backing.clone(),
        binding,
        context,
        role: AccessRole::Writer,
        generation: 1,
    });
    let database = Arc::new(RemoteDatabase::open(
        store,
        namespace.clone(),
        cache.path(),
        1,
    )?);
    database.execute("CREATE TABLE items(id INTEGER PRIMARY KEY); INSERT INTO items VALUES(1)")?;
    let session = database.session()?;
    session.execute("BEGIN; INSERT INTO items VALUES(2)")?;
    clock.0.store(100, Ordering::SeqCst);
    assert!(session.query("SELECT id FROM items").is_err());
    assert!(session.execute("COMMIT").is_err());
    drop(session);
    drop(database);
    let cold = tempfile::tempdir()?;
    let restored = RemoteDatabase::open(backing, namespace, cold.path(), 1)?;
    assert_eq!(
        restored.query("SELECT count(*) FROM items")?[0][0].to_string(),
        "1"
    );
    restored.execute("INSERT INTO items VALUES(3)")?;
    Ok(())
}

/// An instant past any lease deadline this test can grant.
const EXPIRED_MS: u64 = 1_000_000;

struct ExpiringAppendBackend {
    local: LocalObjectStore,
    clock: Arc<FakeClock>,
    blob_puts: AtomicU64,
    root_puts: AtomicU64,
    root_gets: AtomicU64,
    /// Zero disables the hook. A nonzero value expires the lease on that catalog read,
    /// counted from the start of the append.
    expire_on_root_get: AtomicU64,
}

impl ObjectStore for ExpiringAppendBackend {
    fn supports_strict_fencing(&self) -> bool {
        true
    }
    fn get(&self, key: &str) -> Result<Option<crate::object_store::StoredObject>> {
        let result = self.local.get(key)?;
        if key.ends_with("/authority/root") {
            let seen = self.root_gets.fetch_add(1, Ordering::SeqCst) + 1;
            let target = self.expire_on_root_get.load(Ordering::SeqCst);
            if target != 0 && seen >= target {
                // Any deadline the lease could hold is behind this instant, so the jump
                // expires it whatever the grant clock was when the counter was armed.
                self.clock.0.store(EXPIRED_MS, Ordering::SeqCst);
            }
        }
        Ok(result)
    }
    fn put(
        &self,
        key: &str,
        bytes: &[u8],
        condition: crate::object_store::PutCondition,
    ) -> Result<String> {
        let result = self.local.put(key, bytes, condition)?;
        if key.contains("/authority/blobs/") {
            self.blob_puts.fetch_add(1, Ordering::SeqCst);
        }
        if key.ends_with("/authority/root") {
            self.root_puts.fetch_add(1, Ordering::SeqCst);
        }
        Ok(result)
    }
    fn delete(&self, key: &str, expected: Option<&str>) -> Result<()> {
        self.local.delete(key, expected)
    }
    fn list(&self, prefix: &str) -> Result<Vec<String>> {
        self.local.list(prefix)
    }
}

#[test]
fn append_expiry_on_final_fresh_catalog_read_publishes_zero_wal_prefix() -> Result<()> {
    use crate::authority::ownership::OwnershipAuthority;
    use crate::ownership::types::{GrantIntent, GrantRequest, LeaseIntent};
    let directory = tempfile::tempdir()?;
    let clock = Arc::new(FakeClock::default());
    let backend = Arc::new(ExpiringAppendBackend {
        local: LocalObjectStore::open(directory.path())?,
        clock: clock.clone(),
        blob_puts: AtomicU64::new(0),
        root_puts: AtomicU64::new(0),
        root_gets: AtomicU64::new(0),
        // Armed by the test for the append alone: the hook must not fire while the
        // bootstrap grants the lease, or the lease would be granted against the expired
        // clock and stay live for its whole term.
        expire_on_root_get: AtomicU64::new(0),
    });
    let authority = OwnershipAuthority::new(backend.clone(), clock);
    let database = DatabaseId::new(Namespace::new("append", "expiry")?, "main")?;
    let intent = GrantIntent {
        database: database.clone(),
        worker_id: "worker".into(),
        epoch: 1,
        expected_epoch: 0,
        lease_id: "lease".into(),
        ttl_ms: 1000,
        role: AccessRole::Writer,
    };
    let nonce = authority
        .challenge(LeaseIntent::Grant(intent.clone()))?
        .nonce;
    let lease = authority.grant(GrantRequest {
        request_id: "grant-expiry".into(),
        nonce,
        intent,
    })?;
    let store = authority.open_session(&lease.binding, AccessRole::Writer)?;
    let before = backend.root_puts.load(Ordering::SeqCst);
    // Arm for the append alone, and count its catalog reads from zero: the append
    // resolves the WAL index on one read and decides on the head with the next, so the
    // expiry lands on the read the publication is decided on.
    backend.root_gets.store(0, Ordering::SeqCst);
    backend.expire_on_root_get.store(2, Ordering::SeqCst);
    let request = crate::wal::WalAppendRequest {
        namespace: database.namespace.clone(),
        epoch: 1,
        batch: crate::wal::WalBatch::default(),
        position: None,
        append_id: "expiry-hook".into(),
        timestamp_millis: 1,
    };
    let error = store.append_wal(&request).unwrap_err();
    assert!(format!("{error:#}").contains("LeaseExpired"));
    // One group carries the instances, the registrations and the head CAS, so a
    // publication that never reaches the store leaves nothing behind: no physical
    // instance, no head revision and no upload intent.
    assert_eq!(backend.blob_puts.load(Ordering::SeqCst), 0);
    assert_eq!(backend.root_puts.load(Ordering::SeqCst), before);
    let object = backend
        .local
        .get(&database.namespace.key("authority/root")?)?
        .unwrap();
    let envelope: serde_json::Value = serde_json::from_slice(&object.bytes)?;
    let root: crate::authority::CatalogRoot = serde_json::from_value(envelope["root"].clone())?;
    assert!(root.branches["main"].wal.is_none());
    assert_eq!(root.uploads.len(), 0);
    assert!(root.objects.is_empty());
    eprintln!("APPEND_FINAL_EXPIRY physical_instances=0 publications=0 uploads_retained=0 wal_prefix_published=false");
    drop(store);
    Ok(())
}

fn invalidate_append(context: &LeaseContext, clock: &FakeClock, field: &str) -> Result<()> {
    let mut state = context.lock()?;
    match field {
        "generation" => state.generation += 1,
        "revoked" => state.mode = OwnershipMode::Revoked,
        "detached" => state.mode = OwnershipMode::Detached,
        "expired" => clock.0.store(100, Ordering::SeqCst),
        "readonly" => {
            state.mode = OwnershipMode::ReadOnly;
            state.role = AccessRole::ReadOnly;
            state.binding.role = AccessRole::ReadOnly;
        }
        "root_incarnation" => state.binding.root_incarnation = "different".into(),
        "authority_term" => state.binding.authority_term += 1,
        "branch_incarnation" => state.binding.branch_incarnation += 1,
        "epoch" => state.binding.epoch += 1,
        "worker_id" => state.binding.worker_id = "different".into(),
        "lease_id" => state.binding.lease_id = "different".into(),
        "grant_id" => state.binding.grant_id = "different".into(),
        "renewal_sequence" => state.binding.renewal_sequence = 0,
        "branch" => state.binding.database.branch = "different".into(),
        "namespace" => state.binding.database.namespace = Namespace::new("different", "db")?,
        _ => anyhow::bail!("unknown append invalidation"),
    }
    Ok(())
}

struct AppendCallbackHold {
    entered: mpsc::Sender<()>,
    release: Mutex<mpsc::Receiver<()>>,
}

struct AppendBackend {
    local: LocalObjectStore,
    context: Arc<LeaseContext>,
    clock: Arc<FakeClock>,
    after: Option<&'static str>,
    held: Option<AppendCallbackHold>,
    calls: AtomicU64,
}

impl ObjectStore for AppendBackend {
    fn append_wal(&self, request: &crate::wal::WalAppendRequest) -> Result<Option<u64>> {
        self.calls.fetch_add(1, Ordering::SeqCst);
        self.local.put(
            &request.namespace.key("append-observed")?,
            request.append_id.as_bytes(),
            crate::object_store::PutCondition::Absent,
        )?;
        if let Some(held) = &self.held {
            held.entered.send(())?;
            held.release
                .lock()
                .unwrap()
                .recv_timeout(Duration::from_secs(5))?;
        } else if let Some(field) = self.after {
            invalidate_append(&self.context, &self.clock, field)?;
        }
        Ok(Some(1))
    }

    fn get(&self, key: &str) -> Result<Option<crate::object_store::StoredObject>> {
        self.local.get(key)
    }
    fn put(
        &self,
        key: &str,
        bytes: &[u8],
        condition: crate::object_store::PutCondition,
    ) -> Result<String> {
        self.local.put(key, bytes, condition)
    }
    fn delete(&self, key: &str, expected: Option<&str>) -> Result<()> {
        self.local.delete(key, expected)
    }
    fn list(&self, prefix: &str) -> Result<Vec<String>> {
        self.local.list(prefix)
    }
}

#[test]
fn append_capability_preconditions_dispatch_zero_and_postconditions_never_report_success(
) -> Result<()> {
    for field in [
        "generation",
        "revoked",
        "detached",
        "expired",
        "readonly",
        "root_incarnation",
        "authority_term",
        "branch_incarnation",
        "epoch",
        "worker_id",
        "lease_id",
        "grant_id",
        "renewal_sequence",
        "branch",
        "namespace",
    ] {
        for after in [false, true] {
            let directory = tempfile::tempdir()?;
            let clock = Arc::new(FakeClock::default());
            let context = context(clock.clone())?;
            context.lock()?.binding.renewal_sequence = 1;
            let binding = context.lock()?.binding.clone();
            let interleaved = after && matches!(field, "generation" | "expired");
            let (entered, observed) = mpsc::channel();
            let (release, released) = mpsc::channel();
            let backend = Arc::new(AppendBackend {
                local: LocalObjectStore::open(directory.path())?,
                context: context.clone(),
                clock: clock.clone(),
                after: after.then_some(field),
                held: interleaved.then_some(AppendCallbackHold {
                    entered,
                    release: Mutex::new(released),
                }),
                calls: AtomicU64::new(0),
            });
            let store = ContextStore {
                inner: backend.clone(),
                context: context.clone(),
                role: AccessRole::Writer,
                generation: 1,
                binding: binding.clone(),
            };
            let request = crate::wal::WalAppendRequest {
                namespace: binding.database.namespace.clone(),
                epoch: binding.epoch,
                batch: crate::wal::WalBatch::default(),
                position: None,
                append_id: "counterexample".into(),
                timestamp_millis: 1,
            };
            if !after {
                invalidate_append(&context, &clock, field)?;
            }
            let result = if interleaved {
                std::thread::scope(|tasks| -> Result<_> {
                    let dispatched = tasks.spawn(|| store.append_wal(&request));
                    observed.recv_timeout(Duration::from_secs(5))?;
                    assert!(backend
                        .local
                        .get(&request.namespace.key("append-observed")?)?
                        .is_some());
                    assert_eq!(backend.calls.load(Ordering::SeqCst), 1);
                    invalidate_append(&context, &clock, field)?;
                    release.send(())?;
                    Ok(dispatched.join().unwrap())
                })?
            } else {
                store.append_wal(&request)
            };
            assert!(result.is_err(), "accepted {field} after={after}");
            assert_eq!(backend.calls.load(Ordering::SeqCst), u64::from(after));
            assert_eq!(
                backend
                    .local
                    .get(&request.namespace.key("append-observed")?)?
                    .is_some(),
                after
            );
            eprintln!("APPEND_LOCAL_IDENTITY field={field} after={after} callback_hold_triggered={interleaved} physical_mutations={} reported_success=false", u64::from(after));
        }
    }
    Ok(())
}

/// R75: a live scoped context passes the local session and transaction checks without an
/// authority round trip. Continuing an existing transaction stays allowed, as it was on the
/// authority path.
#[test]
fn local_session_validation_accepts_a_live_scoped_context() -> Result<()> {
    let objects = tempfile::tempdir()?;
    let context = context(Arc::new(FakeClock::default()))?;
    let binding = context.lock()?.binding.clone();
    let store = ContextStore {
        inner: Arc::new(LocalObjectStore::open(objects.path())?),
        binding,
        context,
        role: AccessRole::Writer,
        generation: 1,
    };
    store.validate_session_with(true)?;
    store.validate_transaction_with(false, true)?;
    store.validate_transaction_with(true, true)?;
    Ok(())
}

/// R75: an expired local lease is refused by the local half exactly where the full path
/// refuses it (the local deadline check runs before the authority call). The authority
/// reports the same condition as `LeaseExpired`; both messages are `sqlFailureRefused`
/// phrases, so the platform answer (503 `sql_unavailable`) does not change with the switch.
#[test]
fn local_session_validation_refuses_an_expired_lease() -> Result<()> {
    let objects = tempfile::tempdir()?;
    let clock = Arc::new(FakeClock::default());
    let context = context(clock.clone())?;
    let store = ContextStore {
        inner: Arc::new(LocalObjectStore::open(objects.path())?),
        binding: context.lock()?.binding.clone(),
        context: context.clone(),
        role: AccessRole::Writer,
        generation: 1,
    };
    clock.0.store(100, Ordering::SeqCst);
    let local = store
        .validate_session_with(true)
        .expect_err("an expired lease passed the local checks");
    let full = store
        .validate_session_with(false)
        .expect_err("an expired lease passed the full path");
    assert!(
        format!("{local:#}").contains("local ownership revoked or detached"),
        "unexpected local refusal: {local:#}"
    );
    assert_eq!(
        format!("{local:#}"),
        format!("{full:#}"),
        "the expiry variant changed with the validation switch"
    );
    assert_eq!(context.description()?.mode, OwnershipMode::Revoked);
    Ok(())
}

/// R75: a context whose generation moved on is refused locally, matching the scoped-store
/// generation check the full path runs first.
#[test]
fn local_session_validation_refuses_a_revoked_generation() -> Result<()> {
    let objects = tempfile::tempdir()?;
    let context = context(Arc::new(FakeClock::default()))?;
    let store = ContextStore {
        inner: Arc::new(LocalObjectStore::open(objects.path())?),
        binding: context.lock()?.binding.clone(),
        context: context.clone(),
        role: AccessRole::Writer,
        generation: 1,
    };
    store.validate_session_with(true)?;
    {
        let mut state = context.lock()?;
        state.generation = 2;
        state.binding.epoch = 2;
    }
    let local = store
        .validate_session_with(true)
        .expect_err("a revoked generation passed the local checks");
    assert!(
        format!("{local:#}").contains("scoped store generation revoked"),
        "unexpected local refusal: {local:#}"
    );
    assert!(store.validate_session_with(false).is_err());
    let head = context.lock()?.binding.database.namespace.key("HEAD")?;
    assert!(
        store.get(&head).is_err(),
        "the data path skipped its local generation check"
    );
    Ok(())
}

/// R75: the local transaction check keeps the draining rule — a draining database still
/// refuses to start a new transaction, while continuing one stays allowed (unchanged
/// behaviour) and the retirement maintenance scope is unaffected because it goes through
/// `LeaseContext::check` itself.
#[test]
fn local_transaction_validation_keeps_the_draining_rule() -> Result<()> {
    let objects = tempfile::tempdir()?;
    let context = context(Arc::new(FakeClock::default()))?;
    let store = ContextStore {
        inner: Arc::new(LocalObjectStore::open(objects.path())?),
        binding: context.lock()?.binding.clone(),
        context: context.clone(),
        role: AccessRole::Writer,
        generation: 1,
    };
    context.lock()?.mode = OwnershipMode::Draining;
    let refused = store
        .validate_transaction_with(false, true)
        .expect_err("a draining database admitted a new transaction");
    assert!(
        format!("{refused:#}").contains("draining rejects new transactions"),
        "unexpected local refusal: {refused:#}"
    );
    assert!(
        store.validate_transaction_with(false, false).is_err(),
        "the full path admitted a new transaction while draining"
    );
    store.validate_transaction_with(true, true)?;
    Ok(())
}

/// The switch only recognises an explicit `0`; everything else (unset, `1`, or an
/// unrecognised value) keeps the local checks.
#[test]
fn the_session_validation_switch_only_accepts_an_explicit_zero() {
    assert!(session_validation_local_for(None));
    assert!(session_validation_local_for(Some("1")));
    assert!(!session_validation_local_for(Some("0")));
    assert!(session_validation_local_for(Some("")));
    assert!(session_validation_local_for(Some("false")));
}

#[derive(Default)]
struct CountingStore {
    session_validations: AtomicU64,
    transaction_validations: AtomicU64,
}

impl ObjectStore for CountingStore {
    fn validate_session(&self) -> Result<()> {
        self.session_validations.fetch_add(1, Ordering::SeqCst);
        Ok(())
    }

    fn validate_transaction(&self, _in_transaction: bool) -> Result<()> {
        self.transaction_validations.fetch_add(1, Ordering::SeqCst);
        Ok(())
    }

    fn get(&self, _key: &str) -> Result<Option<StoredObject>> {
        Ok(None)
    }

    fn put(&self, _key: &str, _bytes: &[u8], _condition: PutCondition) -> Result<String> {
        Ok("etag".into())
    }

    fn delete(&self, _key: &str, _expected: Option<&str>) -> Result<()> {
        Ok(())
    }

    fn list(&self, _prefix: &str) -> Result<Vec<String>> {
        Ok(Vec::new())
    }
}

/// R75 kill switch: `local=false` must reach the wrapped store's full validation, and
/// `local=true` must not. The trait default for stores without a local implementation
/// keeps forwarding to the full validation.
#[test]
fn session_validation_kill_switch_restores_the_authority_round_trip() -> Result<()> {
    let counting = Arc::new(CountingStore::default());
    counting.validate_session_local()?;
    assert_eq!(
        counting.session_validations.load(Ordering::SeqCst),
        1,
        "the default local validation stopped forwarding to the full path"
    );

    let context = context(Arc::new(FakeClock::default()))?;
    let binding = context.lock()?.binding.clone();
    let store = ContextStore {
        inner: counting.clone(),
        binding,
        context,
        role: AccessRole::Writer,
        generation: 1,
    };
    store.validate_session_with(true)?;
    store.validate_transaction_with(false, true)?;
    store.validate_transaction_with(true, true)?;
    assert_eq!(
        counting.session_validations.load(Ordering::SeqCst),
        1,
        "a local session validation reached the wrapped store"
    );
    assert_eq!(
        counting.transaction_validations.load(Ordering::SeqCst),
        0,
        "a local transaction validation reached the wrapped store"
    );

    store.validate_session_with(false)?;
    store.validate_transaction_with(false, false)?;
    assert_eq!(
        counting.session_validations.load(Ordering::SeqCst),
        2,
        "the switch-off session validation skipped the wrapped store"
    );
    assert_eq!(
        counting.transaction_validations.load(Ordering::SeqCst),
        1,
        "the switch-off transaction validation skipped the wrapped store"
    );
    Ok(())
}
/// R75 security evidence: the local checks are advisory, so a lease the authority has
/// already revoked must still refuse the first real read and write. The worker-side
/// context cannot see the revocation and keeps passing, but every data operation goes
/// through the authority's fenced store, which re-checks the binding (`FencedStore`'s
/// `check_binding`/`live`) and rejects the stale identity. The refused insert must not
/// become visible to the next lease either.
#[test]
fn local_validation_passing_does_not_bypass_the_storage_fence() -> Result<()> {
    let objects = tempfile::tempdir()?;
    let cache = tempfile::tempdir()?;
    let next_cache = tempfile::tempdir()?;
    let backend = Arc::new(LocalObjectStore::open(objects.path())?);
    let namespace = Namespace::new("lease", "fence")?;
    let control = OwnershipAuthority::new(backend.clone(), Arc::new(FakeClock::default()));
    let _root = Authority::open(backend.clone(), namespace.clone())?;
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
    session.execute("CREATE TABLE items(id INTEGER PRIMARY KEY)")?;

    // The same store reads and writes through the fence while the lease lives.
    let body = b"r75-fenced-body".to_vec();
    let key = namespace.key(&format!("segments/{}", blake3::hash(&body).to_hex()))?;
    store.put(&key, &body, PutCondition::Absent)?;
    assert_eq!(
        store.get(&key)?.map(|object| object.bytes),
        Some(body),
        "the live lease could not write through the fence"
    );

    // Local validation cannot see the authority's view: it keeps passing after the revoke.
    store.validate_session_with(true)?;
    control.revoke(RevokeRequest {
        request_id: "revoke".into(),
        database: identifier.clone(),
        expected_epoch: 1,
    })?;
    store.validate_session_with(true)?;

    // The first real read and write after that are refused by the storage fence.
    let read = store
        .get(&key)
        .expect_err("a stale binding read past the storage fence");
    assert!(
        format!("{read:#}").contains("Fenced"),
        "the read was not refused by the storage fence: {read:#}"
    );
    let other = b"r75-other-body".to_vec();
    let other_key = namespace.key(&format!("segments/{}", blake3::hash(&other).to_hex()))?;
    let write = store
        .put(&other_key, &other, PutCondition::Absent)
        .expect_err("a stale binding wrote past the storage fence");
    assert!(
        format!("{write:#}").contains("Fenced"),
        "the write was not refused by the storage fence: {write:#}"
    );
    let insert = session
        .execute("INSERT INTO items VALUES (1)")
        .expect_err("a stale binding inserted through the engine");
    assert!(
        format!("{insert:#}").contains("Fenced"),
        "the insert was not refused by the storage fence: {insert:#}"
    );
    drop(session);
    drop(database);

    // A new lease reads the published state: the refused insert never landed.
    let intent = GrantIntent {
        database: identifier,
        worker_id: "next-worker".into(),
        epoch: 2,
        expected_epoch: 1,
        lease_id: "next-lease".into(),
        ttl_ms: 10_000,
        role: AccessRole::Writer,
    };
    let nonce = control.challenge(LeaseIntent::Grant(intent.clone()))?.nonce;
    let lease = control.grant(GrantRequest {
        intent,
        nonce,
        request_id: "next-grant".into(),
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
    let next = Arc::new(ContextStore {
        inner: fenced,
        binding: lease.binding.clone(),
        context,
        role: AccessRole::Writer,
        generation: 1,
    });
    let database = RemoteDatabase::open(next, namespace, next_cache.path(), 2)?;
    assert_eq!(
        database.query("SELECT count(*) FROM items")?[0][0].to_string(),
        "0",
        "the fence-refused insert became visible"
    );
    Ok(())
}

mod session_validation_adversarial;
