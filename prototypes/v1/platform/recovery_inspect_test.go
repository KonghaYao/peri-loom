package platform

import (
	"encoding/json"
	"os"
	"path/filepath"
	"sort"
	"strings"
	"testing"

	controller "peri-loom/controller"
)

func inspectionDirectory(t *testing.T) string {
	t.Helper()
	directory := t.TempDir()
	if err := os.Chmod(directory, 0o700); err != nil {
		t.Fatal(err)
	}
	return directory
}

func inspectionDatabase() controller.DatabaseID {
	return controller.DatabaseID{
		Namespace: controller.Namespace{Tenant: "tenant", Database: "database"},
		Branch:    "main",
	}
}

func inspectionState(revision uint64) State {
	database := inspectionDatabase()
	return State{
		Version:  1,
		Revision: revision,
		Organizations: map[string]Organization{
			"org": {ID: "org", Name: "org"},
		},
		Projects: map[string]Project{
			"project": {ID: "project", Organization: "org", Tenant: "tenant", Region: "local"},
		},
		Databases: map[string]Database{
			database.Key(): {ID: database, Project: "project", State: "active"},
		},
		APIKeys: map[string]APIKey{},
		Keys:    map[string]KeyDescriptor{},
	}
}

func inspectionRecord(database controller.DatabaseID) (string, OperationRecord) {
	record := OperationRecord{
		OperationStatus: OperationStatus{
			OperationID:     "operation-1",
			RequestID:       "request-1",
			Database:        database,
			Project:         "project",
			Worker:          "worker-a",
			Source:          "gateway",
			Action:          "execute",
			Stage:           "tool_rpc",
			State:           "terminal",
			BusinessOutcome: "completed",
			CleanupOutcome:  "not_applicable",
			ExecutionProven: true,
		},
		Digest:               "logical_command_v1:" + strings.Repeat("a", 64),
		RegistrationSequence: 1,
	}
	return operationKey(database, record.OperationID), record
}

func prepareInspectionPlatform(t *testing.T) string {
	t.Helper()
	directory := inspectionDirectory(t)
	database := inspectionDatabase()
	base := inspectionState(0)
	disk, err := openDurable(filepath.Join(directory, "state.json"), base)
	if err != nil {
		t.Fatal(err)
	}
	committed := inspectionState(1)
	key, record := inspectionRecord(database)
	committed.Operations = map[string]OperationRecord{key: record}
	committed.OperationSequence = 1
	committed.OperationsCheckpoint = 1
	committed.OwnedRunGeneration = strings.Repeat("b", 64)
	committed.OwnedRunBinding = strings.Repeat("c", 64)
	if err := disk.commit(1, committed); err != nil {
		disk.close()
		t.Fatal(err)
	}
	if err := disk.close(); err != nil {
		t.Fatal(err)
	}

	operations := filepath.Join(directory, "operations")
	if err := os.Mkdir(operations, 0o700); err != nil {
		t.Fatal(err)
	}
	journal, err := openOperationJournal(operations)
	if err != nil {
		t.Fatal(err)
	}
	if err := journal.appendOperations(committed, operationDelta{
		Set: map[string]OperationRecord{key: record},
	}); err != nil {
		journal.close()
		t.Fatal(err)
	}
	if err := journal.close(); err != nil {
		t.Fatal(err)
	}

	auditDirectory := filepath.Join(directory, "audit")
	if err := os.Mkdir(auditDirectory, 0o700); err != nil {
		t.Fatal(err)
	}
	audit, err := OpenAudit(filepath.Join(auditDirectory, "events.json"))
	if err != nil {
		t.Fatal(err)
	}
	for index := 0; index < 2; index++ {
		if err := audit.Record(AuditEvent{
			RequestID:   "request-1",
			Subject:     "subject",
			Project:     "project",
			Database:    database.Key(),
			Action:      "/sql/execute",
			Outcome:     "ok",
			TimestampMS: int64(1000 + index),
		}); err != nil {
			audit.Close()
			t.Fatal(err)
		}
	}
	if err := audit.Close(); err != nil {
		t.Fatal(err)
	}
	return directory
}

func treeSnapshot(t *testing.T, root string) map[string]string {
	t.Helper()
	snapshot := map[string]string{}
	err := filepath.Walk(root, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return err
		}
		if !info.Mode().IsRegular() {
			return nil
		}
		relative, err := filepath.Rel(root, path)
		if err != nil {
			return err
		}
		bytes, err := os.ReadFile(path)
		if err != nil {
			return err
		}
		snapshot[relative] = digestHex(bytes) + "/" + info.ModTime().UTC().Format("2006-01-02T15:04:05.000000000Z")
		return nil
	})
	if err != nil {
		t.Fatal(err)
	}
	return snapshot
}

func TestCanonicalJSONIsDeterministicAndStrict(t *testing.T) {
	value, err := decodeJSONValue([]byte(`{"z":1,"a":[true,false,"text"],"m":{"b":2,"a":1}}`))
	if err != nil {
		t.Fatal(err)
	}
	first, err := canonicalJSON(value)
	if err != nil {
		t.Fatal(err)
	}
	second, err := canonicalJSON(value)
	if err != nil {
		t.Fatal(err)
	}
	if string(first) != string(second) {
		t.Fatalf("canonical JSON is not deterministic: %s vs %s", first, second)
	}
	want := `{"a":["true","false","text"],"m":{"a":1,"b":2},"z":1}`
	if string(first) != want {
		t.Fatalf("canonical JSON = %s, want %s", first, want)
	}
	for _, invalid := range []string{`null`, `1.5`, `{"a":null}`} {
		decoded, err := decodeJSONValue([]byte(invalid))
		if err != nil {
			continue
		}
		if _, err := canonicalJSON(decoded); err == nil {
			t.Fatalf("canonical JSON accepted %s", invalid)
		}
	}
}

func TestInspectPlatformIsReadOnlyAndStable(t *testing.T) {
	directory := prepareInspectionPlatform(t)
	before := treeSnapshot(t, directory)
	first := inspectPlatform(directory)
	if first.Failure != nil {
		t.Fatalf("inspection failed: %s: %s", first.Failure.Step, first.Failure.Message)
	}
	second := inspectPlatform(directory)
	if second.Failure != nil {
		t.Fatalf("second inspection failed: %s: %s", second.Failure.Step, second.Failure.Message)
	}
	after := treeSnapshot(t, directory)
	if len(before) != len(after) {
		t.Fatalf("file set changed: %d -> %d", len(before), len(after))
	}
	keys := make([]string, 0, len(before))
	for key := range before {
		keys = append(keys, key)
	}
	sort.Strings(keys)
	for _, key := range keys {
		if before[key] != after[key] {
			t.Fatalf("read-only inspection changed %s: %s -> %s", key, before[key], after[key])
		}
	}
	if first.PlatformDigest == "" || first.PlatformDigest != second.PlatformDigest {
		t.Fatalf("platform digest is not deterministic: %q vs %q", first.PlatformDigest, second.PlatformDigest)
	}
	if first.State == nil || first.State.Revision != 1 || first.State.FloorRevision != 1 {
		t.Fatalf("unexpected state facts: %+v", first.State)
	}
	if first.Journal == nil || first.Journal.Records != 1 || !first.Journal.Verified {
		t.Fatalf("unexpected journal facts: %+v", first.Journal)
	}
	if first.Operations == nil || first.Operations.Total != 1 || first.Operations.Terminal != 1 || first.Operations.Pending != 0 {
		t.Fatalf("unexpected operations facts: %+v", first.Operations)
	}
	if len(first.Operations.Known) != 1 || len(first.Operations.Unknown) != 0 {
		t.Fatalf("unexpected operation classification: %+v", first.Operations)
	}
	if first.Audit == nil || first.Audit.Records != 2 || !first.Audit.Verified || first.Audit.RotationPending {
		t.Fatalf("unexpected audit facts: %+v", first.Audit)
	}
}

func TestInspectPlatformDetectsAuditTampering(t *testing.T) {
	directory := prepareInspectionPlatform(t)
	path := filepath.Join(directory, "audit", "events.json")
	bytes, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	tampered := strings.Replace(string(bytes), `"request-1"`, `"request-2"`, 1)
	if tampered == string(bytes) {
		t.Fatal("fixture did not contain the audited request id")
	}
	if err := os.WriteFile(path, []byte(tampered), 0o600); err != nil {
		t.Fatal(err)
	}
	inspection := inspectPlatform(directory)
	if inspection.Failure == nil || inspection.Failure.Step != "audit" {
		t.Fatalf("audit tampering was not detected: %+v", inspection.Failure)
	}
	if inspection.PlatformDigest != "" {
		t.Fatal("failed inspection still published a digest")
	}
}

func TestInspectPlatformDetectsJournalTampering(t *testing.T) {
	directory := prepareInspectionPlatform(t)
	path := filepath.Join(directory, "operations", "journal")
	bytes, err := os.ReadFile(path)
	if err != nil {
		t.Fatal(err)
	}
	tampered := strings.Replace(string(bytes), `"request-1"`, `"request-2"`, 1)
	if tampered == string(bytes) {
		t.Fatal("fixture did not contain the tamper target")
	}
	if err := os.WriteFile(path, []byte(tampered), 0o600); err != nil {
		t.Fatal(err)
	}
	inspection := inspectPlatform(directory)
	if inspection.Failure == nil || inspection.Failure.Step != "journal" {
		t.Fatalf("journal tampering was not detected: %+v", inspection.Failure)
	}
}

func TestInspectPlatformRefusesV2CompletionJournal(t *testing.T) {
	directory := prepareInspectionPlatform(t)
	if err := os.WriteFile(filepath.Join(directory, "operations", "completion.genesis"), []byte("{}"), 0o600); err != nil {
		t.Fatal(err)
	}
	inspection := inspectPlatform(directory)
	if inspection.Failure == nil || inspection.Failure.Step != "journal" {
		t.Fatalf("v2 completion journal was not refused: %+v", inspection.Failure)
	}
}

func TestInspectionJSONShapeMatchesFrozenContract(t *testing.T) {
	directory := prepareInspectionPlatform(t)
	inspection := inspectPlatform(directory)
	if inspection.Failure != nil {
		t.Fatal(inspection.Failure)
	}
	encoded, err := json.Marshal(inspection)
	if err != nil {
		t.Fatal(err)
	}
	var decoded map[string]any
	if err := json.Unmarshal(encoded, &decoded); err != nil {
		t.Fatal(err)
	}
	for _, key := range []string{"version", "kind", "state", "journal", "operations", "audit", "platform_digest", "failure"} {
		if _, ok := decoded[key]; !ok {
			t.Fatalf("platform.json is missing %s: %s", key, encoded)
		}
	}
	for _, forbidden := range []string{"storage_digest", "wal", "manifest"} {
		if _, ok := decoded[forbidden]; ok {
			t.Fatalf("platform.json contains unexpected field %s", forbidden)
		}
	}
}
