//! Offline storage verification for the local post-ready recovery path.
//!
//! This module is deliberately read-only. It opens the local store through
//! [`crate::object_store::LocalObjectStore::open_read_only`], resolves every
//! reference from the authority root, and never migrates the root, publishes a
//! reader pin, writes a marker or rewrites the seal. The authority repeats the
//! same derivation before a seal takeover and compares the digest; the launcher
//! copy in `storage.json` is audit input, not authority.

use std::collections::BTreeMap;
use std::path::Path;
use std::sync::Arc;

use anyhow::{bail, ensure, Context, Result};
use serde::Serialize;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};

use crate::authority::{Authority, CatalogRoot, ReadOnlyAuthority};
use crate::authority_rpc::recovery::MarkerState;
use crate::authority_rpc::seal;
use crate::manifest::{verify_segment, Head, Manifest};
use crate::namespace::Namespace;
use crate::object_store::{scan_objects_read_only, LocalObjectStore, ObjectStore, StoredObject};

pub(crate) const STORAGE_VERIFY_VERSION: u32 = 1;

#[derive(Clone, Debug, Serialize)]
pub(crate) struct RootFacts {
    pub revision: u64,
    pub incarnation: String,
    pub checksum: String,
}

#[derive(Clone, Debug, Serialize)]
pub(crate) struct SealFacts {
    pub present: bool,
    pub clean: bool,
    pub owner: String,
    pub etag: String,
    pub sha256: String,
}

#[derive(Clone, Debug, Serialize)]
pub(crate) struct ManifestFacts {
    pub generation: u64,
    pub checksum: String,
    pub logical_db_size: u64,
    pub page_count: u64,
    pub segments: BTreeMap<String, String>,
}

#[derive(Clone, Debug, Serialize)]
pub(crate) struct WalFacts {
    pub index_checksum: String,
    pub commit_lsn: u64,
    pub frame_count: u64,
    pub chunks: u64,
    pub receipts_verified: bool,
}

#[derive(Clone, Debug, Serialize)]
pub(crate) struct CountFacts {
    pub objects_verified: u64,
    pub blobs_verified: u64,
}

#[derive(Clone, Debug, PartialEq, Eq, Serialize)]
pub(crate) struct FailureFacts {
    pub step: String,
    pub message: String,
}

/// The `storage.json` document. Optional fields are omitted on failure: a
/// partial fact set is reported, but it can never be mistaken for a complete,
/// takeover-authorizing report because `storage_digest` is omitted too.
#[derive(Clone, Debug, Serialize)]
pub(crate) struct StorageVerification {
    pub version: u32,
    pub kind: &'static str,
    pub backend: &'static str,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub root: Option<RootFacts>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub seal: Option<SealFacts>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub manifest: Option<ManifestFacts>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub wal: Option<WalFacts>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub counts: Option<CountFacts>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub storage_digest: Option<String>,
    pub failure: Option<FailureFacts>,
}

impl StorageVerification {
    fn empty() -> Self {
        Self {
            version: STORAGE_VERIFY_VERSION,
            kind: "storage_verification",
            backend: "local",
            root: None,
            seal: None,
            manifest: None,
            wal: None,
            counts: None,
            storage_digest: None,
            failure: None,
        }
    }

    pub(crate) fn failed(step: impl Into<String>, message: impl Into<String>) -> Self {
        let mut verification = Self::empty();
        verification.failure = Some(FailureFacts {
            step: step.into(),
            message: message.into(),
        });
        verification
    }

    pub(crate) fn failure_message(&self) -> Option<String> {
        self.failure
            .as_ref()
            .map(|failure| format!("{}: {}", failure.step, failure.message))
    }
}

/// Verify a closed local store. `store` may be a metrics wrapper; `store_root`
/// is the physical local directory used for the read-only object walk.
pub(crate) fn verify_local(
    store: Arc<dyn ObjectStore>,
    store_root: &Path,
    _marker: MarkerState,
) -> StorageVerification {
    let mut verification = StorageVerification::empty();
    match verify_inner(&mut verification, store, store_root) {
        Ok(()) => match digest_of(&verification) {
            Ok(digest) => verification.storage_digest = Some(digest),
            Err(error) => {
                verification.failure = Some(FailureFacts {
                    step: "storage_digest".into(),
                    message: format!("{error:#}"),
                });
            }
        },
        Err((step, message)) => {
            verification.failure = Some(FailureFacts { step, message });
            verification.storage_digest = None;
        }
    }
    verification
}

fn verify_inner(
    output: &mut StorageVerification,
    store: Arc<dyn ObjectStore>,
    store_root: &Path,
) -> std::result::Result<(), (String, String)> {
    let objects = stage("scan_objects", scan_objects_read_only(store_root))?;
    output.counts = Some(CountFacts {
        objects_verified: objects.len() as u64,
        blobs_verified: 0,
    });

    let mut roots = objects
        .iter()
        .filter(|object| object.key.ends_with("/authority/root"))
        .collect::<Vec<_>>();
    ensure_stage(
        "discover_root",
        roots.len() == 1,
        format!("expected exactly one authority root, found {}", roots.len()),
    )?;
    let root_object = roots.pop().expect("checked one root");
    let namespace = stage("discover_root", namespace_of(&root_object.key))?;

    // The offline verifier never migrates a root. A version 6 local root is a
    // live-store shape outside the frozen P0 scope and must stay refused.
    let loaded = stage(
        "read_root",
        Authority::from_loaded_read_only(
            store.clone(),
            namespace.clone(),
            StoredObject {
                bytes: root_object.bytes.clone(),
                etag: root_object.etag.clone(),
            },
        ),
    )?;

    let ReadOnlyAuthority {
        authority,
        checksum,
    } = loaded;
    let snapshot = stage("read_root", authority.snapshot())?;
    let root = Arc::new(snapshot.root.clone());
    output.root = Some(RootFacts {
        revision: root.revision,
        incarnation: root.incarnation.clone(),
        checksum,
    });

    let seal = stage("read_seal", read_seal(store.as_ref()))?;
    output.seal = Some(seal);

    let branch = stage(
        "read_branch",
        root.branches
            .get("main")
            .cloned()
            .context("authority branch main is missing"),
    )?;
    let head = stage(
        "read_manifest",
        branch
            .head
            .clone()
            .context("authority branch main has no manifest head"),
    )?;
    let head_bytes = stage("read_manifest", authority.read_blob(&head))?;
    let head_doc: Head = stage(
        "read_manifest",
        serde_json::from_slice(&head_bytes).map_err(anyhow::Error::from),
    )?;
    let manifest_key = format!("manifests/{}", head_doc.manifest);
    let manifest_entry = stage(
        "read_manifest",
        (|| -> Result<_> {
            root.objects
                .get(&manifest_key)?
                .with_context(|| format!("manifest {manifest_key} is not registered"))
        })(),
    )?;
    ensure_stage(
        "read_manifest",
        manifest_key == format!("manifests/{}", manifest_entry.hash),
        "manifest key does not name its content",
    )?;
    let manifest_bytes = stage("read_manifest", authority.read_blob(&manifest_entry))?;
    let manifest: Manifest = stage(
        "read_manifest",
        serde_json::from_slice(&manifest_bytes).map_err(anyhow::Error::from),
    )?;
    stage("read_manifest", manifest.validate())?;
    let mut segments = BTreeMap::new();
    for (index, hash) in &manifest.segments {
        let key = format!("segments/{hash}");
        let entry = stage(
            "read_segment",
            (|| -> Result<_> {
                root.objects
                    .get(&key)?
                    .with_context(|| format!("segment {key} is not registered"))
            })(),
        )?;
        let bytes = stage("read_segment", authority.read_blob(&entry))?;
        stage("read_segment", verify_segment(hash, &bytes))?;
        segments.insert(index.to_string(), hash.clone());
    }
    output.manifest = Some(ManifestFacts {
        generation: manifest.generation,
        checksum: manifest_entry.hash.clone(),
        logical_db_size: manifest.logical_db_size,
        page_count: manifest.logical_db_size.div_ceil(manifest.page_size as u64),
        segments,
    });

    let wal = stage(
        "read_wal",
        branch
            .wal
            .clone()
            .context("authority branch main has no WAL index"),
    )?;
    let wal_bytes = stage("read_wal", authority.read_blob(&wal))?;
    let validated = stage(
        "read_wal",
        wal_facts(&authority, &root, &namespace, &wal, &wal_bytes),
    )?;
    output.wal = Some(validated);
    Ok(())
}

fn read_seal(store: &dyn ObjectStore) -> Result<SealFacts> {
    let raw = store
        .get(seal::KEY)?
        .context("authority seal is missing; post-ready recovery needs a previous term")?;
    let observation = seal::Seal::observe(store)?
        .context("authority seal disappeared during read-only verification")?;
    Ok(SealFacts {
        present: true,
        clean: observation.clean,
        owner: observation.owner,
        etag: observation.etag,
        sha256: sha256_hex(&raw.bytes),
    })
}

fn wal_facts(
    authority: &Arc<Authority>,
    root: &Arc<CatalogRoot>,
    namespace: &Namespace,
    wal_entry: &crate::authority::ObjectEntry,
    wal_bytes: &[u8],
) -> Result<WalFacts> {
    let authority = authority.clone();
    let root = root.clone();
    let ns = namespace.clone();
    let page_authority = authority.clone();
    let page_root = root.clone();
    let validated = crate::recovery::validate_index_state(
        wal_bytes,
        namespace,
        |hash| {
            let key = format!("wal/index-segments/{hash}");
            read_entry(&authority, &root, &key)
        },
        |key| {
            let relative = key.strip_prefix(&ns.prefix()).unwrap_or(key);
            read_entry(&authority, &root, relative)
        },
        move |hash| {
            let key = format!("wal/receipt-pages/{hash}");
            read_entry(&page_authority, &page_root, &key)
        },
    )?;
    let commit = validated.commit();
    Ok(WalFacts {
        index_checksum: wal_entry.hash.clone(),
        commit_lsn: commit.map(|commit| commit.lsn).unwrap_or(0),
        frame_count: commit
            .map(|commit| commit.position.frame_count)
            .unwrap_or(0),
        chunks: validated_entry_count(wal_bytes)?,
        receipts_verified: true,
    })
}

fn validated_entry_count(wal_bytes: &[u8]) -> Result<u64> {
    let index: crate::wal::WalMetadata = serde_json::from_slice(wal_bytes)?;
    Ok(index.entry_count.unwrap_or(index.entries.len() as u64))
}

fn read_entry(authority: &Authority, root: &CatalogRoot, key: &str) -> Result<Vec<u8>> {
    let entry = root
        .objects
        .get(key)?
        .with_context(|| format!("referenced object {key} is missing"))?;
    authority.read_blob(&entry)
}

fn namespace_of(root_key: &str) -> Result<Namespace> {
    let prefix = root_key
        .strip_suffix("/authority/root")
        .context("authority root key has an unexpected suffix")?;
    let mut parts = prefix.split('/');
    let tenant = parts.next().context("authority root key has no tenant")?;
    let database = parts.next().context("authority root key has no database")?;
    ensure!(
        parts.next().is_none(),
        "authority root key names more than one namespace component"
    );
    Namespace::new(tenant, database)
}

fn stage<T>(name: &str, result: Result<T>) -> std::result::Result<T, (String, String)> {
    result.map_err(|error| (name.to_owned(), format!("{error:#}")))
}

fn ensure_stage(
    step: &str,
    condition: bool,
    message: impl Into<String>,
) -> std::result::Result<(), (String, String)> {
    if condition {
        Ok(())
    } else {
        Err((step.to_owned(), message.into()))
    }
}

/// The digest input is the success document without `storage_digest` and
/// without a null `failure`. Keys sort by their UTF-8 bytes, booleans become
/// the strings `"true"`/`"false"`, and nulls are rejected.
fn digest_of(verification: &StorageVerification) -> Result<String> {
    let value = fact_value(verification)?;
    let encoded = canonical_json(&value)?;
    Ok(sha256_hex(encoded.as_bytes()))
}

fn fact_value(verification: &StorageVerification) -> Result<Value> {
    let mut object = serde_json::Map::new();
    object.insert("version".into(), json!(verification.version));
    object.insert("kind".into(), json!(verification.kind));
    object.insert("backend".into(), json!(verification.backend));
    if let Some(root) = &verification.root {
        object.insert("root".into(), serde_json::to_value(root)?);
    }
    if let Some(seal) = &verification.seal {
        object.insert("seal".into(), serde_json::to_value(seal)?);
    }
    if let Some(manifest) = &verification.manifest {
        object.insert("manifest".into(), serde_json::to_value(manifest)?);
    }
    if let Some(wal) = &verification.wal {
        object.insert("wal".into(), serde_json::to_value(wal)?);
    }
    if let Some(counts) = &verification.counts {
        object.insert("counts".into(), serde_json::to_value(counts)?);
    }
    Ok(Value::Object(object))
}

pub(crate) fn canonical_json(value: &Value) -> Result<String> {
    let mut encoded = String::new();
    write_canonical(value, &mut encoded)?;
    Ok(encoded)
}

fn write_canonical(value: &Value, output: &mut String) -> Result<()> {
    match value {
        Value::Null => bail!("canonical JSON cannot encode null"),
        Value::Bool(flag) => {
            output.push('"');
            output.push_str(if *flag { "true" } else { "false" });
            output.push('"');
        }
        Value::Number(number) => {
            let rendered = if let Some(signed) = number.as_i64() {
                signed.to_string()
            } else if let Some(unsigned) = number.as_u64() {
                unsigned.to_string()
            } else {
                bail!("canonical JSON accepts integers only");
            };
            output.push_str(&rendered);
        }
        Value::String(text) => output.push_str(&serde_json::to_string(text)?),
        Value::Array(items) => {
            output.push('[');
            for (index, item) in items.iter().enumerate() {
                if index > 0 {
                    output.push(',');
                }
                write_canonical(item, output)?;
            }
            output.push(']');
        }
        Value::Object(object) => {
            let mut keys = object.keys().collect::<Vec<_>>();
            keys.sort_by(|left, right| left.as_bytes().cmp(right.as_bytes()));
            output.push('{');
            for (index, key) in keys.into_iter().enumerate() {
                if index > 0 {
                    output.push(',');
                }
                output.push_str(&serde_json::to_string(key)?);
                output.push(':');
                write_canonical(&object[key], output)?;
            }
            output.push('}');
        }
    }
    Ok(())
}

pub(crate) fn sha256_hex(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

/// Write a report without creating its parent and without exposing it to other
/// users. The caller owns the directory layout.
pub(crate) fn write_report(path: &Path, verification: &StorageVerification) -> Result<()> {
    let mut json = serde_json::to_string_pretty(verification)?;
    json.push('\n');
    let directory = path
        .parent()
        .filter(|parent| !parent.as_os_str().is_empty())
        .unwrap_or_else(|| Path::new("."));
    ensure!(
        directory.is_dir(),
        "authority verification output directory {} is missing",
        directory.display()
    );
    let name = path
        .file_name()
        .context("authority verification output has no file name")?;
    let temporary = directory.join(format!(
        ".{}.{}.{}.tmp",
        name.to_string_lossy(),
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .map(|elapsed| elapsed.as_nanos())
            .unwrap_or(0)
    ));
    use std::io::Write;
    let result = (|| -> Result<()> {
        let mut options = std::fs::OpenOptions::new();
        options.write(true).create_new(true);
        #[cfg(unix)]
        {
            use std::os::unix::fs::OpenOptionsExt;
            options.mode(0o600).custom_flags(libc::O_NOFOLLOW);
        }
        let mut file = options.open(&temporary)?;
        file.write_all(json.as_bytes())?;
        file.sync_all()?;
        std::fs::rename(&temporary, path)?;
        std::fs::File::open(directory)?.sync_all()?;
        Ok(())
    })();
    if result.is_err() {
        let _ = std::fs::remove_file(&temporary);
    }
    result
}

/// Build the in-process store used by the verify subcommand.
pub(crate) fn open_read_only_store(path: &Path) -> Result<Arc<LocalObjectStore>> {
    Ok(Arc::new(LocalObjectStore::open_read_only(path)?))
}

#[cfg(test)]
#[path = "storage_verify_tests.rs"]
mod tests;
