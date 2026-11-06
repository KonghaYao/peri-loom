use std::fs::{File, OpenOptions};
use std::io::{Read, Seek, SeekFrom, Write};
use std::path::{Path, PathBuf};

use anyhow::{ensure, Context, Result};

use super::recovery::{
    self, BackendKind, MarkerState, RecoveryAdmission, RecoveryEvidence, RecoveryPlan,
};

pub struct RecoveryRequest {
    pub backend: BackendKind,
    pub evidence: Option<RecoveryEvidence>,
    pub confirmed_quiescence: bool,
    /// Optional machine-checkable plan artifact. The pre-seal plan is written
    /// before the authority decides, and the final plan is rewritten after the
    /// seal takeover has been verified.
    pub plan_out: Option<PathBuf>,
}

/// The state-directory lock plus the startup marker as it was read.
///
/// Recovery must take this lock and re-derive the storage facts before it
/// writes the dirty marker. Splitting the lock from the decision is what lets
/// the caller verify the backend while it is the only state-directory owner,
/// and lets a failed verification emit a plan without touching the marker.
pub struct LockedStateDir {
    file: File,
    directory: PathBuf,
    marker: MarkerState,
    read_only: bool,
}

impl LockedStateDir {
    /// Normal startup: create the private directory and marker when absent.
    pub fn acquire(directory: impl AsRef<Path>) -> Result<Self> {
        Self::acquire_inner(directory.as_ref(), true)
    }

    /// Read-only inspection: the directory and marker must already exist, and
    /// the marker is opened for reading only. The exclusive lock is still
    /// taken, so a live authority makes this fail instead of racing it.
    pub fn acquire_existing(directory: impl AsRef<Path>) -> Result<Self> {
        Self::acquire_inner(directory.as_ref(), false)
    }

    fn acquire_inner(directory: &Path, create: bool) -> Result<Self> {
        let created = !directory.exists();
        if create {
            std::fs::create_dir_all(directory)?;
        }
        let metadata = std::fs::symlink_metadata(directory)?;
        ensure!(
            metadata.is_dir() && !metadata.file_type().is_symlink(),
            "authority state directory must be a real directory"
        );
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            if create && created {
                std::fs::set_permissions(directory, std::fs::Permissions::from_mode(0o700))?;
            }
            ensure!(
                std::fs::metadata(directory)?.permissions().mode() & 0o077 == 0,
                "authority state directory must be private (0700)"
            );
        }
        let path = directory.join("authority.lock");
        let mut options = OpenOptions::new();
        if create {
            options.read(true).write(true).create(true).truncate(false);
        } else {
            options.read(true);
        }
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            options.mode(0o600).custom_flags(libc::O_NOFOLLOW);
        }
        let mut file = options
            .open(&path)
            .with_context(|| format!("open authority startup marker {}", path.display()))?;
        file.try_lock()
            .context("authority state directory already exclusively locked")?;
        ensure!(
            file.metadata()?.len() <= 16,
            "invalid authority startup marker"
        );
        let mut marker = String::new();
        file.read_to_string(&mut marker)?;
        let marker = match marker.as_str() {
            "" | "clean\n" => MarkerState::Clean,
            "dirty\n" => MarkerState::Dirty,
            _ => anyhow::bail!("invalid authority startup marker; refusing reset"),
        };
        Ok(Self {
            file,
            directory: directory.to_owned(),
            marker,
            read_only: !create,
        })
    }

    pub fn marker(&self) -> MarkerState {
        self.marker
    }

    /// Evaluate the plan, write the pre-seal artifact, then write the dirty
    /// marker. The marker is written only after `may_start`, so a refusal
    /// leaves the previous marker byte-for-byte intact.
    pub fn into_startup(self, request: RecoveryRequest) -> Result<AuthorityStartup> {
        ensure!(
            !self.read_only,
            "a read-only state-directory lock cannot start an authority"
        );
        let plan = recovery::evaluate(
            self.marker,
            request.backend,
            request.evidence.as_ref(),
            request.confirmed_quiescence,
            true,
        );
        if let Some(path) = &request.plan_out {
            write_plan_file(path, &plan)?;
        }
        ensure!(plan.may_start(), "{}", plan.refusal_message());
        let mut startup = AuthorityStartup {
            file: self.file,
            plan,
            plan_out: request.plan_out,
        };
        startup.write_marker(b"dirty\n")?;
        File::open(&self.directory)?.sync_all()?;
        Ok(startup)
    }
}

pub struct AuthorityStartup {
    file: File,
    plan: RecoveryPlan,
    plan_out: Option<PathBuf>,
}

impl AuthorityStartup {
    pub fn acquire(directory: impl AsRef<Path>, confirmed_quiescence: bool) -> Result<Self> {
        Self::acquire_with_recovery(
            directory,
            RecoveryRequest {
                backend: BackendKind::Local,
                evidence: None,
                confirmed_quiescence,
                plan_out: None,
            },
        )
    }

    pub fn acquire_with_recovery(
        directory: impl AsRef<Path>,
        request: RecoveryRequest,
    ) -> Result<Self> {
        LockedStateDir::acquire(directory)?.into_startup(request)
    }

    pub(crate) fn plan(&self) -> &RecoveryPlan {
        &self.plan
    }

    pub(crate) fn admission(&self) -> RecoveryAdmission {
        self.plan.admission()
    }

    pub(crate) fn record_seal_verified(&mut self) {
        self.plan.record_seal_verified();
    }

    pub(crate) fn write_recovery_plan(&self) -> Result<()> {
        if let Some(path) = &self.plan_out {
            write_plan_file(path, &self.plan)?;
        }
        Ok(())
    }

    pub(crate) fn mark_clean(&mut self) -> Result<()> {
        self.write_marker(b"clean\n")
    }

    /// Revokes a clean marker that landed after the shutdown deadline. The marker
    /// is what authorizes reuse of the state directory, so an over-budget stop
    /// must not leave it behind.
    pub(crate) fn mark_dirty(&mut self) -> Result<()> {
        self.write_marker(b"dirty\n")
    }

    fn write_marker(&mut self, marker: &[u8]) -> Result<()> {
        self.file.seek(SeekFrom::Start(0))?;
        self.file.write_all(marker)?;
        self.file.set_len(marker.len() as u64)?;
        self.file.sync_all()?;
        Ok(())
    }
}

/// Write a plan as a private, durable artifact. A crash must leave either the
/// previous plan or the complete new one, never a partial JSON document.
pub(crate) fn write_plan_file(path: &Path, plan: &RecoveryPlan) -> Result<()> {
    let mut json = plan.to_json_pretty()?;
    json.push('\n');
    let directory = path
        .parent()
        .filter(|parent| !parent.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."));
    let name = path
        .file_name()
        .context("authority recovery plan path has no file name")?;
    let temporary = directory.join(format!(
        ".{}.{}.{}.tmp",
        name.to_string_lossy(),
        std::process::id(),
        unique_suffix()
    ));
    let result = (|| -> Result<()> {
        let mut options = OpenOptions::new();
        options.write(true).create_new(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            options.mode(0o600).custom_flags(libc::O_NOFOLLOW);
        }
        let mut file = options
            .open(&temporary)
            .with_context(|| format!("create authority recovery plan {}", temporary.display()))?;
        file.write_all(json.as_bytes())?;
        file.sync_all()?;
        std::fs::rename(&temporary, path)
            .with_context(|| format!("publish authority recovery plan {}", path.display()))?;
        File::open(directory)?.sync_all()?;
        Ok(())
    })();
    if result.is_err() {
        let _ = std::fs::remove_file(&temporary);
    }
    result
}

fn unique_suffix() -> u128 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|elapsed| elapsed.as_nanos())
        .unwrap_or(0)
}

impl Drop for AuthorityStartup {
    fn drop(&mut self) {
        let _ = self.file.unlock();
    }
}
