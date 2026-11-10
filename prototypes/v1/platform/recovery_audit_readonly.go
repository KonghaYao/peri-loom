package platform

import (
	"errors"
	"os"
	"path/filepath"
	"strings"
)

type readOnlyAudit struct {
	head            string
	records         uint64
	verified        bool
	rotationPending bool
}

// inspectAuditReadOnly walks the same chain OpenAudit walks, but it never
// opens the active segment for append, never fsyncs, never finishes or clears
// a rotation intent and never creates a missing segment.
func inspectAuditReadOnly(path string) (readOnlyAudit, error) {
	result := readOnlyAudit{}
	if path == "" {
		return result, errors.New("private audit path required")
	}
	var envelope diskEnvelope
	if err := readDurableEnvelope(path+".head", &envelope); err != nil {
		return result, err
	}
	if !validDurableEnvelope(envelope) {
		return result, errors.New("invalid audit head envelope")
	}
	var expected auditHead
	if strictDecode(envelope.Payload, &expected) != nil || expected.Version != 1 || expected.Sequence != envelope.Revision {
		return result, errors.New("invalid audit head")
	}
	var floor diskFloor
	if err := readPrivate(path+".head.floor", &floor); err != nil {
		return result, err
	}
	if floor.Version != 1 || floor.Revision > envelope.Revision || envelope.Revision-floor.Revision > auditBatchMaximum {
		return result, errors.New("audit head floor/rollback mismatch")
	}
	if floor.Revision == envelope.Revision && floor.Checksum != digestHex(envelope.Payload) {
		return result, errors.New("audit head checksum mismatch")
	}

	actual := auditHead{Version: 1, Hash: strings.Repeat("0", 64)}
	headWitness := newAuditWitness(expected.Sequence, expected.Hash)
	rotating := false
	rotationWitness := (*auditWitness)(nil)
	var rotation auditRotation
	if err := privatePath(path+".rotate", false); err == nil {
		rotating = true
		if err := readPrivate(path+".rotate", &rotation); err != nil || rotation.Version != 1 || rotation.Start == 0 {
			return result, errors.New("invalid audit rotation intent")
		}
		rotationWitness = newAuditWitness(rotation.Sequence, rotation.Hash)
	} else if !errors.Is(err, os.ErrNotExist) {
		return result, err
	}

	entries, err := os.ReadDir(filepath.Dir(path))
	if err != nil {
		return result, err
	}
	prefix := filepath.Base(path) + ".segment."
	for _, entry := range entries {
		if !strings.HasPrefix(entry.Name(), prefix) {
			continue
		}
		start := actual.Sequence + 1
		if actual.Sequence == ^uint64(0) || entry.Name() != filepath.Base(auditSegmentPath(path, start)) {
			return result, errors.New("audit archive gap or unexpected segment")
		}
		if _, err := readAuditSegment(filepath.Join(filepath.Dir(path), entry.Name()), &actual, false, headWitness, rotationWitness); err != nil {
			return result, err
		}
	}

	start := actual.Sequence + 1
	archived := rotating && start > rotation.Start
	if rotating && ((start != rotation.Start && !archived) || (archived && (actual.Sequence != rotation.Sequence || actual.Hash != rotation.Hash))) {
		return result, errors.New("audit rotation does not bind chain")
	}
	var size int64
	if _, err := os.Lstat(path); err == nil {
		size, err = readAuditSegment(path, &actual, true, headWitness, rotationWitness)
		if err != nil {
			return result, err
		}
	} else if !errors.Is(err, os.ErrNotExist) {
		return result, err
	} else if !archived {
		return result, errors.New("audit active segment missing")
	}
	if failure := headWitness.verify(); failure != nil {
		return result, failure
	}
	if rotationWitness != nil {
		if failure := rotationWitness.verify(); failure != nil {
			return result, failure
		}
	}
	if archived && size != 0 {
		return result, errors.New("audit rollback or interrupted append/rotation")
	}
	if rotating && !archived && (start != rotation.Start || actual.Sequence != rotation.Sequence || actual.Hash != rotation.Hash || size == 0) {
		return result, errors.New("audit rollback or interrupted append/rotation")
	}
	// A pending rotation is reported, never completed: finishing it is a write.
	return readOnlyAudit{
		head:            actual.Hash,
		records:         actual.Sequence,
		verified:        true,
		rotationPending: rotating,
	}, nil
}

// resolveAuditPath keeps the launcher layout (`run/platform` plus
// `run/audit/events.json`) and a self-contained state directory both
// addressable without adding a CLI flag the frozen contract does not have.
// A rotation can durably archive the active file before creating its successor.
// Discover the layout from all audit evidence, then let inspectAuditReadOnly
// verify that evidence; missing active files must not hide another layout.
func resolveAuditPath(stateDirectory string) (string, error) {
	candidates := []string{
		filepath.Join(stateDirectory, "audit", "events.json"),
		filepath.Join(filepath.Dir(stateDirectory), "audit", "events.json"),
	}
	found := ""
	for _, candidate := range candidates {
		entries, err := os.ReadDir(filepath.Dir(candidate))
		if errors.Is(err, os.ErrNotExist) {
			continue
		}
		if err != nil {
			return "", err
		}
		base := filepath.Base(candidate)
		for _, entry := range entries {
			name := entry.Name()
			if name != base && name != base+".head" && !strings.HasPrefix(name, base+".head.") &&
				name != base+".rotate" && !strings.HasPrefix(name, base+".segment.") {
				continue
			}
			if found != "" && found != candidate {
				return "", errors.New("ambiguous audit chain location")
			}
			found = candidate
			break
		}
	}
	if found == "" {
		return "", errors.New("audit chain is missing")
	}
	return found, nil
}
