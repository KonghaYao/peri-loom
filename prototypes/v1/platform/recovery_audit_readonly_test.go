package platform

import (
	"encoding/json"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
)

func inspectionAuditLayout(t *testing.T, layout string) (root, directory, path string) {
	t.Helper()
	root = inspectionDirectory(t)
	directory = filepath.Join(root, "platform")
	if err := os.Rename(prepareInspectionPlatform(t), directory); err != nil {
		t.Fatal(err)
	}
	path = filepath.Join(directory, "audit", "events.json")
	if layout == "sibling" {
		if err := os.Rename(filepath.Dir(path), filepath.Join(root, "audit")); err != nil {
			t.Fatal(err)
		}
		path = filepath.Join(root, "audit", "events.json")
	}
	return
}

func inspectionAuditRotation(t *testing.T, path, point string) readOnlyAudit {
	t.Helper()
	before, err := inspectAuditReadOnly(path)
	if err != nil {
		t.Fatal(err)
	}
	intent, err := json.Marshal(auditRotation{Version: 1, Start: 1, Sequence: before.records, Hash: before.head})
	if err != nil {
		t.Fatal(err)
	}
	if err := atomicPrivate(path+".rotate", intent); err != nil {
		t.Fatal(err)
	}
	if point != "intent" {
		if err := os.Rename(path, auditSegmentPath(path, 1)); err != nil {
			t.Fatal(err)
		}
		if point == "new-active" {
			if err := os.WriteFile(path, nil, 0600); err != nil {
				t.Fatal(err)
			}
		}
	}
	return before
}

func TestInspectPlatformAuditRotationCrashPrefixes(t *testing.T) {
	for _, layout := range []string{"self-contained", "sibling"} {
		for _, point := range []string{"intent", "renamed", "new-active"} {
			t.Run(layout+"/"+point, func(t *testing.T) {
				root, directory, path := inspectionAuditLayout(t, layout)
				original := inspectionAuditRotation(t, path, point)
				before := treeSnapshot(t, root)
				inspection := inspectPlatform(directory)
				if !reflect.DeepEqual(before, treeSnapshot(t, root)) {
					t.Fatal("read-only inspection changed the rotation crash prefix")
				}
				if inspection.Failure != nil {
					t.Fatalf("valid rotation prefix refused: %+v", inspection.Failure)
				}
				if inspection.Audit == nil || !inspection.Audit.Verified || !inspection.Audit.RotationPending ||
					inspection.Audit.Records != original.records || inspection.Audit.Head != original.head {
					t.Fatalf("inspection lost rotation evidence: %+v", inspection.Audit)
				}
				// The ordinary opener must still be able to finish exactly this prefix.
				reopened, err := OpenAudit(path)
				if err != nil {
					t.Fatal(err)
				}
				if err := reopened.Close(); err != nil {
					t.Fatal(err)
				}
			})
		}
	}
}

func TestInspectPlatformRefusesIncompleteAuditRotation(t *testing.T) {
	for _, fault := range []string{"missing-intent", "corrupt-head", "orphan-archive"} {
		t.Run(fault, func(t *testing.T) {
			root, directory, path := inspectionAuditLayout(t, "sibling")
			inspectionAuditRotation(t, path, "renamed")
			switch fault {
			case "missing-intent":
				if err := os.Remove(path + ".rotate"); err != nil {
					t.Fatal(err)
				}
			case "corrupt-head":
				if err := os.WriteFile(path+".head", []byte("{}"), 0600); err != nil {
					t.Fatal(err)
				}
			case "orphan-archive":
				entries, err := os.ReadDir(filepath.Dir(path))
				if err != nil {
					t.Fatal(err)
				}
				for _, entry := range entries {
					if entry.Name() != filepath.Base(auditSegmentPath(path, 1)) {
						if err := os.Remove(filepath.Join(filepath.Dir(path), entry.Name())); err != nil {
							t.Fatal(err)
						}
					}
				}
			}
			before := treeSnapshot(t, root)
			inspection := inspectPlatform(directory)
			if inspection.Failure == nil || inspection.Failure.Step != "audit" || inspection.PlatformDigest != "" {
				t.Fatalf("invalid rotation prefix accepted: %+v", inspection)
			}
			if !reflect.DeepEqual(before, treeSnapshot(t, root)) {
				t.Fatal("refused inspection changed the source")
			}
		})
	}
}

func TestInspectPlatformRefusesAmbiguousAuditRemnants(t *testing.T) {
	for _, layout := range []string{"self-contained", "sibling"} {
		for _, remnant := range []string{"head", "head.floor", "rotate", "segment.00000000000000000001"} {
			t.Run(layout+"/"+remnant, func(t *testing.T) {
				root, directory, _ := inspectionAuditLayout(t, layout)
				other := filepath.Join(root, "audit")
				if layout == "sibling" {
					other = filepath.Join(directory, "audit")
				}
				if err := os.Mkdir(other, 0700); err != nil {
					t.Fatal(err)
				}
				if err := os.WriteFile(filepath.Join(other, "events.json."+remnant), []byte("{}"), 0600); err != nil {
					t.Fatal(err)
				}
				before := treeSnapshot(t, root)
				inspection := inspectPlatform(directory)
				if inspection.Failure == nil || inspection.Failure.Step != "audit" ||
					!strings.Contains(inspection.Failure.Message, "ambiguous audit chain location") || inspection.PlatformDigest != "" {
					t.Fatalf("ambiguous audit evidence was ignored: %+v", inspection)
				}
				if !reflect.DeepEqual(before, treeSnapshot(t, root)) {
					t.Fatal("refused inspection changed the source")
				}
			})
		}
	}
}
