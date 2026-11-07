use std::collections::BTreeMap;
use std::sync::{Arc, Mutex, OnceLock};

use anyhow::{anyhow, ensure, Context, Result};

use crate::authority_rpc::provider::RemoteAuthorityProvider;
use crate::object_store::{ObjectStore, PutCondition, StoredObject};
use crate::runtime::{DatabaseId, DatabaseProvider};

use super::context::LeaseContext;
use super::types::AccessRole;

pub(super) type Contexts = Arc<Mutex<BTreeMap<DatabaseId, Arc<LeaseContext>>>>;

/// Kill switch for authority-backed session validation.
///
/// `PERI_SESSION_VALIDATION_LOCAL=0` restores the authority round trip exactly as it was
/// before this switch existed. Unset, `1`, or any unrecognised value keeps the local
/// checks, which is the default because the checks below are advisory: the authority
/// re-checks the binding on every operation it serves and the head CAS is the final
/// fence, so a stale binding is still refused on its first real read or write. Read once;
/// the worker never flips it at runtime.
fn session_validation_local_enabled() -> bool {
    static ENABLED: OnceLock<bool> = OnceLock::new();
    *ENABLED.get_or_init(|| {
        session_validation_local_for(
            std::env::var("PERI_SESSION_VALIDATION_LOCAL")
                .ok()
                .as_deref(),
        )
    })
}

pub(super) fn session_validation_local_for(value: Option<&str>) -> bool {
    !matches!(value, Some("0"))
}

pub(super) struct ContextProvider {
    pub remote: Arc<RemoteAuthorityProvider>,
    pub contexts: Contexts,
}

impl DatabaseProvider for ContextProvider {
    fn open_store(&self, identifier: &DatabaseId, epoch: u64) -> Result<Arc<dyn ObjectStore>> {
        let context = self
            .contexts
            .lock()
            .map_err(|_| anyhow!("ownership registry poisoned"))?
            .get(identifier)
            .cloned()
            .context("database ownership not acquired")?;
        context.check(Some(false))?;
        let (role, generation, binding) = {
            let state = context.lock()?;
            ensure!(
                state.binding.epoch == epoch,
                "local ownership epoch mismatch"
            );
            (state.role, state.generation, state.binding.clone())
        };
        let inner = self.remote.open_store(identifier, epoch)?;
        context.check(Some(false))?;
        ensure!(inner.access_role() == role, "remote scope role mismatch");
        Ok(Arc::new(ContextStore {
            inner,
            context,
            role,
            generation,
            binding,
        }))
    }
}

pub(super) struct ContextStore {
    pub inner: Arc<dyn ObjectStore>,
    pub context: Arc<LeaseContext>,
    pub role: AccessRole,
    pub generation: u64,
    pub binding: super::types::LeaseBinding,
}

impl ContextStore {
    fn generation(&self) -> Result<()> {
        let state = self.context.lock()?;
        ensure!(
            state.generation == self.generation
                && crate::authority_rpc::provider::same_identity(&self.binding, &state.binding)
                && state.binding.renewal_sequence >= self.binding.renewal_sequence,
            "scoped store generation revoked"
        );
        Ok(())
    }

    fn mutation(&self) -> Result<()> {
        ensure!(
            self.role == AccessRole::Writer,
            "read-only ownership capability"
        );
        self.validate_local()
    }

    /// The session checks that need no authority round trip: the scoped generation, the
    /// local lease (deadline, mode, and the draining rule for a new transaction), and the
    /// generation again afterwards. The order matches the full path around the authority
    /// call, so a revoked context reports the same local refusal either way.
    fn check_session_local(&self, transaction: Option<bool>) -> Result<()> {
        self.generation()?;
        self.context.check(transaction)?;
        self.generation()
    }

    /// Testable form of [`ObjectStore::validate_session`]: `local` selects the local half
    /// instead of the process-wide switch, so a test can exercise both branches without
    /// mutating the environment.
    pub(crate) fn validate_session_with(&self, local: bool) -> Result<()> {
        if local {
            return self.check_session_local(None);
        }
        self.generation()?;
        self.context.check(None)?;
        self.inner.validate_session()?;
        self.context.check(None)?;
        self.generation()
    }

    /// Testable form of [`ObjectStore::validate_transaction`]; see
    /// [`Self::validate_session_with`].
    pub(crate) fn validate_transaction_with(
        &self,
        in_transaction: bool,
        local: bool,
    ) -> Result<()> {
        if local {
            return self.check_session_local(Some(in_transaction));
        }
        self.generation()?;
        self.context.check(Some(in_transaction))?;
        self.inner.validate_transaction(in_transaction)?;
        self.context.check(Some(in_transaction))?;
        self.generation()
    }
}

impl ObjectStore for ContextStore {
    fn append_wal(&self, request: &crate::wal::WalAppendRequest) -> Result<Option<u64>> {
        self.mutation()?;
        request.validate()?;
        {
            let state = self.context.lock()?;
            ensure!(
                request.namespace == state.binding.database.namespace
                    && request.epoch == state.binding.epoch,
                "Fenced WAL append identity"
            );
        }
        let result = self.inner.append_wal(request)?;
        self.validate_local()?;
        Ok(result)
    }

    fn retire_scope(&self, deadline: std::time::Instant) -> Result<()> {
        self.inner.retire_scope(deadline)
    }

    fn access_role(&self) -> AccessRole {
        self.role
    }

    fn validate_local(&self) -> Result<()> {
        self.check_session_local(None)
    }

    fn validate_session(&self) -> Result<()> {
        self.validate_session_with(session_validation_local_enabled())
    }

    fn validate_session_local(&self) -> Result<()> {
        self.check_session_local(None)
    }

    fn validate_transaction(&self, in_transaction: bool) -> Result<()> {
        self.validate_transaction_with(in_transaction, session_validation_local_enabled())
    }

    fn validate_transaction_local(&self, in_transaction: bool) -> Result<()> {
        self.check_session_local(Some(in_transaction))
    }

    fn get(&self, key: &str) -> Result<Option<StoredObject>> {
        self.validate_local()?;
        let object = self.inner.checked_get(key)?;
        self.validate_local()?;
        Ok(object)
    }

    fn put(&self, key: &str, bytes: &[u8], condition: PutCondition) -> Result<String> {
        self.mutation()?;
        let etag = self.inner.checked_put(key, bytes, condition)?;
        self.validate_local()?;
        Ok(etag)
    }

    fn delete(&self, key: &str, expected: Option<&str>) -> Result<()> {
        self.mutation()?;
        self.inner.checked_delete(key, expected)?;
        self.validate_local()
    }

    fn list(&self, prefix: &str) -> Result<Vec<String>> {
        self.validate_local()?;
        let keys = self.inner.checked_list(prefix)?;
        self.validate_local()?;
        Ok(keys)
    }
}
