use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use anyhow::Result;
use serde_json::json;

use super::*;
use crate::authority::Authority;
use crate::authority_rpc::recovery::MarkerState;
use crate::namespace::Namespace;
use crate::object_store::{LocalObjectStore, ObjectStore, PutCondition};

fn private_directory() -> tempfile::TempDir {
    let directory = tempfile::tempdir().unwrap();
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        std::fs::set_permissions(directory.path(), std::fs::Permissions::from_mode(0o700)).unwrap();
    }
    directory
}

fn tree_manifest(root: &Path) -> Result<BTreeMap<PathBuf, (u64, u128, String)>> {
    let mut manifest = BTreeMap::new();
    for entry in std::fs::read_dir(root)? {
        let entry = entry?;
        let path = entry.path();
        let metadata = std::fs::symlink_metadata(&path)?;
        if !metadata.is_file() {
            continue;
        }
        let modified = metadata
            .modified()?
            .duration_since(std::time::UNIX_EPOCH)
            .map(|elapsed| elapsed.as_nanos())
            .unwrap_or(0);
        manifest.insert(
            path.clone(),
            (metadata.len(), modified, sha256_hex(&std::fs::read(&path)?)),
        );
    }
    Ok(manifest)
}

#[test]
fn canonical_json_is_stable_and_orders_keys() -> Result<()> {
    let value = json!({
        "z": 1,
        "a": [true, false, "text"],
        "m": {"b": 2, "a": 1},
    });
    let first = canonical_json(&value)?;
    let second = canonical_json(&value)?;
    assert_eq!(first, second);
    assert_eq!(
        first,
        r#"{"a":["true","false","text"],"m":{"a":1,"b":2},"z":1}"#
    );
    Ok(())
}

#[test]
fn canonical_json_rejects_null_and_floats() {
    assert!(canonical_json(&json!(null)).is_err());
    assert!(canonical_json(&json!(1.5)).is_err());
    assert!(canonical_json(&json!({"a": null})).is_err());
}

#[test]
fn empty_store_reports_a_missing_root_without_a_digest() -> Result<()> {
    let directory = private_directory();
    let store = Arc::new(LocalObjectStore::open(directory.path())?);
    let verification = verify_local(store, directory.path(), MarkerState::Dirty);
    let failure = verification.failure.as_ref().expect("missing root");
    assert_eq!(failure.step.as_str(), "discover_root");
    assert!(failure.message.contains("found 0"), "{}", failure.message);
    assert!(verification.storage_digest.is_none());
    let encoded = serde_json::to_value(&verification)?;
    assert!(encoded.get("storage_digest").is_none());
    assert_eq!(encoded["failure"]["step"], "discover_root");
    Ok(())
}

#[test]
fn verify_does_not_modify_the_store() -> Result<()> {
    let directory = private_directory();
    let store = Arc::new(LocalObjectStore::open(directory.path())?);
    store.put(
        "tenant/database/authority/probe",
        b"read-only probe",
        PutCondition::Absent,
    )?;
    let before = tree_manifest(directory.path())?;
    let first = verify_local(store.clone(), directory.path(), MarkerState::Dirty);
    let second = verify_local(store, directory.path(), MarkerState::Dirty);
    let after = tree_manifest(directory.path())?;
    assert_eq!(before, after, "read-only verification wrote to the store");
    assert_eq!(first.failure, second.failure);
    assert_eq!(first.storage_digest, second.storage_digest);
    Ok(())
}

#[test]
fn packed_store_is_refused_read_only() -> Result<()> {
    let directory = private_directory();
    std::fs::write(
        directory.path().join(".peri-local-object-format"),
        b"pack-v1\n",
    )?;
    let error = LocalObjectStore::open_read_only(directory.path())
        .err()
        .expect("packed store");
    assert!(format!("{error:#}").contains("outside the P0 read-only verification scope"));
    Ok(())
}

#[test]
fn unsupported_root_version_fails_closed() -> Result<()> {
    let directory = private_directory();
    let store: Arc<dyn ObjectStore> = Arc::new(LocalObjectStore::open(directory.path())?);
    let namespace = Namespace::new("tenant", "database")?;
    let _local = Authority::open_local(store.clone(), namespace)?;
    let verification = verify_local(store, directory.path(), MarkerState::Dirty);
    let failure = verification.failure.as_ref().expect("version rejection");
    assert_eq!(failure.step.as_str(), "read_root");
    assert!(
        failure.message.contains("supports version 5 only"),
        "{}",
        failure.message
    );
    assert!(verification.storage_digest.is_none());
    Ok(())
}

fn fact_set() -> StorageVerification {
    let mut verification = StorageVerification::empty();
    verification.root = Some(RootFacts {
        revision: 19,
        incarnation: "a".repeat(64),
        checksum: "b".repeat(64),
    });
    verification.seal = Some(SealFacts {
        present: true,
        clean: false,
        owner: "c".repeat(64),
        etag: "d".repeat(64),
        sha256: "e".repeat(64),
    });
    verification.manifest = Some(ManifestFacts {
        generation: 1,
        checksum: "f".repeat(64),
        logical_db_size: 4096,
        page_count: 1,
        segments: BTreeMap::from([("0".into(), "1".repeat(64))]),
    });
    verification.wal = Some(WalFacts {
        index_checksum: "2".repeat(64),
        commit_lsn: 4,
        frame_count: 4,
        chunks: 4,
        receipts_verified: true,
    });
    verification.counts = Some(CountFacts {
        objects_verified: 18,
        blobs_verified: 0,
    });
    verification
}

#[test]
fn storage_digest_is_deterministic_and_covers_every_fact() -> Result<()> {
    let mut verification = fact_set();
    let first = digest_of(&verification)?;
    assert_eq!(first, digest_of(&verification)?);
    assert_eq!(first.len(), 64);

    verification.wal.as_mut().unwrap().commit_lsn += 1;
    assert_ne!(first, digest_of(&verification)?);
    Ok(())
}

#[test]
fn failure_is_not_part_of_the_success_digest_input() -> Result<()> {
    let mut verification = fact_set();
    let success = digest_of(&verification)?;
    verification.failure = Some(FailureFacts {
        step: "probe".into(),
        message: "not part of the digest".into(),
    });
    assert_eq!(success, digest_of(&verification)?);
    Ok(())
}

#[test]
fn failed_report_omits_the_digest_but_keeps_the_failure() -> Result<()> {
    let report = StorageVerification::failed("read_wal", "WAL checksum mismatch");
    let encoded = serde_json::to_value(&report)?;
    assert!(encoded.get("storage_digest").is_none());
    assert_eq!(encoded["version"], 1);
    assert_eq!(encoded["kind"], "storage_verification");
    assert_eq!(encoded["failure"]["step"], "read_wal");
    assert_eq!(
        report.failure_message().unwrap(),
        "read_wal: WAL checksum mismatch"
    );
    Ok(())
}

#[test]
fn report_writer_is_private_and_parses_back() -> Result<()> {
    let directory = private_directory();
    let path = directory.path().join("storage.json");
    let mut report = fact_set();
    report.storage_digest = Some(digest_of(&report)?);
    write_report(&path, &report)?;
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        assert_eq!(
            std::fs::metadata(&path)?.permissions().mode() & 0o777,
            0o600
        );
    }
    let decoded: serde_json::Value = serde_json::from_slice(&std::fs::read(&path)?)?;
    assert_eq!(
        decoded["storage_digest"],
        json!(report.storage_digest.clone().unwrap())
    );
    Ok(())
}
