use std::collections::BTreeMap;
use std::io::{self, Read, Write};
use std::net::SocketAddr;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use anyhow::{ensure, Context, Result};
use serde_json::json;

use crate::authority::ownership::OwnershipAuthority;
use crate::authority_rpc::{
    auth::AuthConfig,
    client::AuthorityClient,
    provider::RemoteAuthorityProvider,
    recovery::{self, BackendKind, RecoveryEvidence},
    server::Server,
    startup::{LockedStateDir, RecoveryRequest},
    storage_verify,
};
use crate::ownership::{OwnershipRuntime, SystemLeaseClock};
use crate::runtime::WorkerLimits;
use crate::worker_rpc::server::WorkerServer;

pub fn handles(command: &str) -> bool {
    matches!(
        command,
        "authority"
            | "authority-verify"
            | "owned-worker"
            | "stage-image"
            | "publish-image"
            | "import-control"
    )
}

pub fn run(arguments: &[String]) -> Result<()> {
    match arguments.first().map(String::as_str) {
        Some("authority") => authority(arguments),
        Some("authority-verify") => authority_verify(arguments),
        Some("owned-worker") => worker(arguments),
        Some("stage-image" | "publish-image") => crate::import_cli::run(arguments),
        Some("import-control") => crate::import_control_cli::run(arguments),
        _ => anyhow::bail!("unknown service command"),
    }
}

const AUTHORITY_VERIFY_USAGE: &str =
    "usage: peri-loom-v1 authority-verify --store STORE --state-dir DIR --out FILE";

fn flag_value(arguments: &[String], index: &mut usize, flag: &str) -> Result<String> {
    *index += 1;
    Ok(arguments
        .get(*index)
        .with_context(|| format!("{flag} requires a value"))?
        .clone())
}

fn authority_verify(arguments: &[String]) -> Result<()> {
    let mut store: Option<String> = None;
    let mut state_dir: Option<PathBuf> = None;
    let mut out: Option<PathBuf> = None;
    let mut index = 1;
    while index < arguments.len() {
        match arguments[index].as_str() {
            "--store" => {
                ensure!(store.is_none(), "--store specified more than once");
                store = Some(flag_value(arguments, &mut index, "--store")?);
            }
            "--state-dir" => {
                ensure!(state_dir.is_none(), "--state-dir specified more than once");
                state_dir = Some(flag_value(arguments, &mut index, "--state-dir")?.into());
            }
            "--out" => {
                ensure!(out.is_none(), "--out specified more than once");
                out = Some(flag_value(arguments, &mut index, "--out")?.into());
            }
            other => anyhow::bail!("{AUTHORITY_VERIFY_USAGE}; unknown argument {other}"),
        }
        index += 1;
    }
    let store = store.context(AUTHORITY_VERIFY_USAGE)?;
    let state_dir = state_dir.context(AUTHORITY_VERIFY_USAGE)?;
    let out = out.context(AUTHORITY_VERIFY_USAGE)?;
    let _lock = match LockedStateDir::acquire_existing(&state_dir) {
        Ok(lock) => lock,
        Err(error) => {
            let report =
                storage_verify::StorageVerification::failed("state_dir", format!("{error:#}"));
            storage_verify::write_report(&out, &report)?;
            anyhow::bail!("{}", report.failure_message().unwrap_or_default());
        }
    };
    if store == "s3" {
        let report = storage_verify::StorageVerification::failed(
            "backend",
            "S3 storage verification is outside the P0 read-only recovery scope",
        );
        storage_verify::write_report(&out, &report)?;
        anyhow::bail!("{}", report.failure_message().unwrap_or_default());
    }
    let store_path = PathBuf::from(store.as_str());
    let store = match storage_verify::open_read_only_store(&store_path) {
        Ok(store) => store,
        Err(error) => {
            let report =
                storage_verify::StorageVerification::failed("open_store", format!("{error:#}"));
            storage_verify::write_report(&out, &report)?;
            anyhow::bail!("{}", report.failure_message().unwrap_or_default());
        }
    };
    let report = storage_verify::verify_local(store, &store_path, recovery::MarkerState::Dirty);
    storage_verify::write_report(&out, &report)?;
    if let Some(message) = report.failure_message() {
        anyhow::bail!("{message}");
    }
    Ok(())
}

fn authority(arguments: &[String]) -> Result<()> {
    ensure!(
        arguments.len() >= 4,
        "usage: peri-loom-v1 authority STORE LISTEN STATE_DIR [--reconciled] [--recovery-evidence PATH] [--recovery-plan-out PATH]"
    );
    let mut reconciled = false;
    let mut evidence_path: Option<PathBuf> = None;
    let mut plan_out: Option<PathBuf> = None;
    let mut index = 4;
    while index < arguments.len() {
        match arguments[index].as_str() {
            "--reconciled" => {
                ensure!(!reconciled, "--reconciled specified more than once");
                reconciled = true;
                index += 1;
            }
            "--recovery-evidence" => {
                ensure!(evidence_path.is_none(), "--recovery-evidence specified more than once");
                evidence_path = Some(
                    arguments
                        .get(index + 1)
                        .context("--recovery-evidence requires a path")?
                        .into(),
                );
                index += 2;
            }
            "--recovery-plan-out" => {
                ensure!(plan_out.is_none(), "--recovery-plan-out specified more than once");
                plan_out = Some(
                    arguments
                        .get(index + 1)
                        .context("--recovery-plan-out requires a path")?
                        .into(),
                );
                index += 2;
            }
            other => anyhow::bail!(
                "usage: peri-loom-v1 authority STORE LISTEN STATE_DIR [--reconciled] [--recovery-evidence PATH] [--recovery-plan-out PATH]; unknown argument {other}"
            ),
        }
    }
    ensure!(
        !(reconciled && evidence_path.is_some()),
        "--reconciled confirms quiescence without proof and cannot be combined with --recovery-evidence"
    );
    let address: SocketAddr = arguments[2].parse()?;
    ensure!(
        address.ip().is_loopback(),
        "P4 authority listener must be loopback-only"
    );
    let control = credential("PERI_AUTHORITY_CONTROL_TOKEN")?;
    let workers_path = std::env::var("PERI_AUTHORITY_WORKERS_FILE")
        .context("PERI_AUTHORITY_WORKERS_FILE is required")?;
    let workers = worker_credentials(Path::new(&workers_path))?;
    let auth = AuthConfig::new(control, workers)?;
    let backend = if arguments[1] == "s3" {
        BackendKind::S3
    } else {
        BackendKind::Local
    };
    let evidence = match &evidence_path {
        Some(path) => Some(read_recovery_evidence(path)?),
        None => None,
    };
    // Take the state-directory fence before touching the backend: opening a
    // local store creates its lock and flushes directories, which must not
    // happen while a live authority still owns this state directory.
    let locked = LockedStateDir::acquire(&arguments[3])?;
    if backend == BackendKind::Local {
        if let Some(evidence) = evidence.as_ref() {
            // Re-derive the facts through a read-only handle. A failed
            // comparison must leave the backend exactly as it was, including
            // its lock file and directory timestamps.
            let read_only = storage_verify::open_read_only_store(Path::new(&arguments[1]))?;
            let verification =
                storage_verify::verify_local(read_only, Path::new(&arguments[1]), locked.marker());
            let mismatch = match verification.storage_digest.as_deref() {
                Some(digest) => recovery::storage_matches_evidence(evidence, digest).err(),
                None => Some(anyhow::anyhow!(
                    "{}",
                    verification
                        .failure_message()
                        .unwrap_or_else(|| "storage verification failed".into())
                )),
            };
            if let Some(error) = mismatch {
                let mut plan =
                    recovery::evaluate(locked.marker(), backend, Some(evidence), reconciled, true);
                plan.reject_storage(format!("{error:#}"));
                if let Some(path) = &plan_out {
                    crate::authority_rpc::startup::write_plan_file(path, &plan)?;
                }
                anyhow::bail!("{}", plan.refusal_message());
            }
        }
    }
    let store = crate::config::authority_backend(&arguments[1])?;
    let startup = locked.into_startup(RecoveryRequest {
        backend,
        evidence,
        confirmed_quiescence: reconciled,
        plan_out,
    })?;
    let store = Arc::new(
        crate::object_store::metrics::MetricsObjectStore::new(
            store,
            crate::metrics::Metrics::global(),
        )
        .with_backend(if arguments[1] == "s3" { "s3" } else { "local" }),
    );
    let authority = OwnershipAuthority::new(store, Arc::new(SystemLeaseClock));
    let server = Server::bind(address, authority, auth, startup)?;
    server.write_recovery_plan()?;
    ready("authority", server.local_addr())?;
    server.run()
}

fn read_recovery_evidence(path: &Path) -> Result<RecoveryEvidence> {
    let mut options = std::fs::OpenOptions::new();
    options.read(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        options.custom_flags(libc::O_NOFOLLOW);
    }
    let file = options
        .open(path)
        .with_context(|| format!("recovery evidence {} is unavailable", path.display()))?;
    let metadata = file.metadata()?;
    ensure!(
        metadata.is_file(),
        "recovery evidence must be a regular file"
    );
    ensure!(
        metadata.len() <= 1024 * 1024,
        "recovery evidence exceeds 1 MiB"
    );
    let mut bytes = Vec::with_capacity(metadata.len() as usize);
    file.take(1024 * 1024 + 1).read_to_end(&mut bytes)?;
    ensure!(
        bytes.len() <= 1024 * 1024,
        "recovery evidence exceeds 1 MiB"
    );
    serde_json::from_slice(&bytes)
        .with_context(|| format!("parse recovery evidence {}", path.display()))
}

fn worker(arguments: &[String]) -> Result<()> {
    ensure!(
        arguments.len() == 5,
        "usage: peri-loom-v1 owned-worker AUTHORITY CACHE WORKER_ID LISTEN"
    );
    let client = AuthorityClient::new(&arguments[1], credential("PERI_WORKER_AUTHORITY_TOKEN")?)?;
    let provider = RemoteAuthorityProvider::new(client, arguments[3].clone())?;
    let clock = Arc::new(SystemLeaseClock);
    let limits = WorkerLimits {
        max_open_databases: setting("PERI_WORKER_MAX_DATABASES", 32)?,
        max_total_sessions: setting("PERI_WORKER_MAX_SESSIONS", 128)?,
        max_sessions_per_database: setting("PERI_WORKER_MAX_DB_SESSIONS", 16)?,
        segment_ram_bytes: setting("PERI_WORKER_SEGMENT_RAM_BYTES", 8 * 1024 * 1024)?,
        segment_disk_bytes: setting("PERI_WORKER_SEGMENT_DISK_BYTES", 64 * 1024 * 1024)?,
    };
    let runtime = match std::env::var("PERI_KMS_ENDPOINT") {
        Ok(endpoint) => {
            let keys = crate::encryption::BrokerDatabaseKeyProvider::new(
                provider.clone(),
                &endpoint,
                credential("PERI_WORKER_KEY_TOKEN")?,
                clock.clone(),
            )?;
            OwnershipRuntime::new_with_key_provider(
                arguments[3].clone(),
                provider,
                Path::new(&arguments[2]),
                limits,
                clock,
                keys,
            )?
        }
        Err(std::env::VarError::NotPresent) => {
            ensure!(
                std::env::var_os("PERI_WORKER_KEY_TOKEN").is_none(),
                "key token without broker endpoint"
            );
            OwnershipRuntime::new(
                arguments[3].clone(),
                provider,
                Path::new(&arguments[2]),
                limits,
                clock,
            )?
        }
        Err(_) => anyhow::bail!("invalid PERI_KMS_ENDPOINT"),
    };
    let budget = crate::session::Budget {
        max_sql_bytes: setting("PERI_SQL_MAX_BYTES", 64 * 1024)?,
        max_rows: setting("PERI_SQL_MAX_ROWS", 10_000)?,
        max_result_bytes: setting("PERI_SQL_MAX_RESULT_BYTES", 4 * 1024 * 1024)?,
        max_value_bytes: setting("PERI_SQL_MAX_VALUE_BYTES", 8 * 1024 * 1024)?,
        max_vm_steps: setting("PERI_SQL_MAX_VM_STEPS", 10_000_000)?,
        max_query_duration: std::time::Duration::from_millis(setting(
            "PERI_SQL_MAX_DURATION_MS",
            5_000,
        )?),
    };
    let writer_profile = writer_profile_setting()?;
    let server = WorkerServer::bind_with_limits_and_writer_profile(
        arguments[4].parse()?,
        runtime,
        credential("PERI_WORKER_CONTROL_TOKEN")?,
        credential("PERI_WORKER_SQL_TOKEN")?,
        crate::worker_rpc::server::WorkerLimits {
            max_inflight: setting("PERI_WORKER_MAX_INFLIGHT", 128)?,
            control_reserve: setting("PERI_WORKER_CONTROL_RESERVE", 16)?,
            max_sessions: setting("PERI_WORKER_MAX_SESSIONS", 128)?,
            max_request_bytes: setting("PERI_WORKER_MAX_REQUEST_BYTES", 512 * 1024)?,
        },
        writer_profile,
    )?;
    crate::session::Budget::set_default(budget)?;
    ready("owned-worker", server.local_addr()?)?;
    server.run()
}

fn writer_profile_setting() -> Result<bool> {
    match std::env::var("PERI_WORKER_WRITER_PROFILE") {
        Ok(value) if value == "1" => Ok(true),
        Ok(value) if value == "0" => Ok(false),
        Err(std::env::VarError::NotPresent) => Ok(false),
        _ => anyhow::bail!("invalid PERI_WORKER_WRITER_PROFILE"),
    }
}

fn setting<Value: std::str::FromStr>(name: &str, default: Value) -> Result<Value> {
    match std::env::var(name) {
        Ok(value) => value.parse().map_err(|_| anyhow::anyhow!("invalid {name}")),
        Err(std::env::VarError::NotPresent) => Ok(default),
        Err(_) => anyhow::bail!("invalid {name}"),
    }
}

fn credential(name: &str) -> Result<String> {
    let token = std::env::var(name).with_context(|| format!("{name} is required"))?;
    ensure!(
        token.len() >= 32
            && token.len() <= 256
            && token.bytes().all(|byte| byte.is_ascii_graphic()),
        "{name} must contain 32..256 non-whitespace ASCII bytes"
    );
    Ok(token)
}

fn worker_credentials(path: &Path) -> Result<BTreeMap<String, String>> {
    let metadata = std::fs::symlink_metadata(path)?;
    ensure!(
        metadata.is_file() && !metadata.file_type().is_symlink(),
        "worker credential file must be regular, not a symlink"
    );
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        ensure!(
            metadata.permissions().mode() & 0o077 == 0,
            "worker credential file must not be accessible by group or others"
        );
    }
    ensure!(
        metadata.len() <= 1024 * 1024,
        "worker credential file too large"
    );
    Ok(serde_json::from_slice(&std::fs::read(path)?)?)
}

fn ready(service: &str, address: SocketAddr) -> Result<()> {
    let mut output = io::stdout().lock();
    serde_json::to_writer(
        &mut output,
        &json!({"ready":true,"service":service,"address":address.to_string()}),
    )?;
    writeln!(output)?;
    output.flush()?;
    Ok(())
}
