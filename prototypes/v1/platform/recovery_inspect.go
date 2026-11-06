package platform

import (
	"bytes"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

const platformInspectionVersion = 1

type InspectionState struct {
	Revision             uint64 `json:"revision"`
	Checksum             string `json:"checksum"`
	FloorRevision        uint64 `json:"floor_revision"`
	OperationsCheckpoint string `json:"operations_checkpoint"`
	OwnedRunGeneration   string `json:"owned_run_generation"`
}

type InspectionJournal struct {
	SHA256   string `json:"sha256"`
	Records  int    `json:"records"`
	Verified bool   `json:"verified"`
}

type InspectionOperations struct {
	Total          int      `json:"total"`
	Terminal       int      `json:"terminal"`
	Pending        int      `json:"pending"`
	Known          []string `json:"known"`
	Unknown        []string `json:"unknown"`
	TerminalSHA256 string   `json:"terminal_sha256"`
}

type InspectionAudit struct {
	Head            string `json:"head"`
	Records         uint64 `json:"records"`
	Verified        bool   `json:"verified"`
	RotationPending bool   `json:"rotation_pending"`
}

type InspectionFailure struct {
	Step    string `json:"step"`
	Message string `json:"message"`
}

type PlatformInspection struct {
	Version        int                   `json:"version"`
	Kind           string                `json:"kind"`
	State          *InspectionState      `json:"state,omitempty"`
	Journal        *InspectionJournal    `json:"journal,omitempty"`
	Operations     *InspectionOperations `json:"operations,omitempty"`
	Audit          *InspectionAudit      `json:"audit,omitempty"`
	PlatformDigest string                `json:"platform_digest,omitempty"`
	Failure        *InspectionFailure    `json:"failure"`
}

type inspectionError struct {
	step string
	err  error
}

func (failure *inspectionError) Error() string { return failure.err.Error() }
func (failure *inspectionError) Unwrap() error { return failure.err }

func inspectionFail(step string, err error) error {
	if err == nil {
		return nil
	}
	return &inspectionError{step: step, err: err}
}

// inspectPlatform is the read-only counterpart of OpenStateStore + OpenAudit +
// openOperationJournal. It decodes the durable bytes and verifies the chains;
// it never quarantines, truncates, rotates, fsyncs or creates anything.
func inspectPlatform(stateDirectory string) *PlatformInspection {
	inspection := &PlatformInspection{
		Version: platformInspectionVersion,
		Kind:    "platform_recovery_inspection",
	}
	if err := inspectPlatformInto(inspection, stateDirectory); err != nil {
		step := "inspect"
		var staged *inspectionError
		if errors.As(err, &staged) {
			step = staged.step
		}
		inspection.PlatformDigest = ""
		inspection.Failure = &InspectionFailure{Step: step, Message: err.Error()}
		return inspection
	}
	digest, err := platformDigest(inspection)
	if err != nil {
		inspection.PlatformDigest = ""
		inspection.Failure = &InspectionFailure{Step: "platform_digest", Message: err.Error()}
		return inspection
	}
	inspection.PlatformDigest = digest
	return inspection
}

func inspectPlatformInto(inspection *PlatformInspection, stateDirectory string) error {
	statePath := filepath.Join(stateDirectory, "state.json")
	var envelope diskEnvelope
	if err := readDurableEnvelope(statePath, &envelope); err != nil {
		return inspectionFail("state", err)
	}
	if !validDurableEnvelope(envelope) {
		return inspectionFail("state", errors.New("invalid private state envelope"))
	}
	var floor diskFloor
	if err := readPrivate(statePath+".floor", &floor); err != nil {
		return inspectionFail("state", err)
	}
	if floor.Version != 1 || floor.Revision > envelope.Revision || envelope.Revision-floor.Revision > 1 {
		return inspectionFail("state", errors.New("state checksum/rollback/incomplete persistence"))
	}
	if floor.Revision == envelope.Revision && floor.Checksum != digestHex(envelope.Payload) {
		return inspectionFail("state", errors.New("state checksum/rollback/incomplete persistence"))
	}
	var state State
	if err := strictDecode(envelope.Payload, &state); err != nil {
		return inspectionFail("state", err)
	}
	if state.Revision != envelope.Revision {
		return inspectionFail("state", errors.New("state revision mismatch"))
	}
	if state.OperationStorageVersion == completionJournalVersion {
		return inspectionFail("state", errors.New("v2 completion journal is outside the P0 read-only inspection scope"))
	}
	if err := validateState(state, nil); err != nil {
		return inspectionFail("state", err)
	}
	inspection.State = &InspectionState{
		Revision:             envelope.Revision,
		Checksum:             envelope.Checksum,
		FloorRevision:        floor.Revision,
		OperationsCheckpoint: fmt.Sprintf("%d", state.OperationsCheckpoint),
		OwnedRunGeneration:   state.OwnedRunGeneration,
	}

	journal, err := inspectOperationJournalReadOnly(filepath.Join(stateDirectory, "operations"), state)
	if err != nil {
		return inspectionFail("journal", err)
	}
	inspection.Journal = &InspectionJournal{
		SHA256:   journal.sha256,
		Records:  journal.records,
		Verified: journal.verified,
	}

	operations, err := inspectOperations(journal.view)
	if err != nil {
		return inspectionFail("operations", err)
	}
	inspection.Operations = operations

	auditPath, err := resolveAuditPath(stateDirectory)
	if err != nil {
		return inspectionFail("audit", err)
	}
	audit, err := inspectAuditReadOnly(auditPath)
	if err != nil {
		return inspectionFail("audit", err)
	}
	inspection.Audit = &InspectionAudit{
		Head:            audit.head,
		Records:         audit.records,
		Verified:        audit.verified,
		RotationPending: audit.rotationPending,
	}
	return nil
}

func inspectOperations(view State) (*InspectionOperations, error) {
	known := []string{}
	unknown := []string{}
	terminal := map[string]OperationRecord{}
	terminalCount := 0
	for key, record := range view.Operations {
		identifier := record.OperationID
		if identifier == "" {
			identifier = key
		}
		if record.State == "terminal" {
			terminalCount++
			terminal[key] = record
		}
		if operationKnownTerminal(record) {
			known = append(known, identifier)
		} else {
			unknown = append(unknown, identifier)
		}
	}
	sort.Strings(known)
	sort.Strings(unknown)
	terminalDigest, err := canonicalRecordDigest(terminal)
	if err != nil {
		return nil, err
	}
	return &InspectionOperations{
		Total:          len(view.Operations),
		Terminal:       terminalCount,
		Pending:        len(view.Operations) - terminalCount,
		Known:          known,
		Unknown:        unknown,
		TerminalSHA256: terminalDigest,
	}, nil
}

func canonicalRecordDigest(records map[string]OperationRecord) (string, error) {
	encoded, err := json.Marshal(records)
	if err != nil {
		return "", err
	}
	value, err := decodeJSONValue(encoded)
	if err != nil {
		return "", err
	}
	canonical, err := canonicalJSON(value)
	if err != nil {
		return "", err
	}
	return digestHex(canonical), nil
}

func platformDigest(inspection *PlatformInspection) (string, error) {
	encoded, err := json.Marshal(inspection)
	if err != nil {
		return "", err
	}
	value, err := decodeJSONValue(encoded)
	if err != nil {
		return "", err
	}
	object, ok := value.(map[string]any)
	if !ok {
		return "", errors.New("platform inspection is not an object")
	}
	delete(object, "platform_digest")
	delete(object, "failure")
	canonical, err := canonicalJSON(object)
	if err != nil {
		return "", err
	}
	return digestHex(canonical), nil
}

func decodeJSONValue(encoded []byte) (any, error) {
	decoder := json.NewDecoder(bytes.NewReader(encoded))
	decoder.UseNumber()
	var value any
	if err := decoder.Decode(&value); err != nil {
		return nil, err
	}
	var extra any
	if err := decoder.Decode(&extra); !errors.Is(err, io.EOF) {
		return nil, errors.New("trailing JSON content")
	}
	return value, nil
}

// canonicalJSON is the cross-language digest encoding: sorted object keys,
// integers only, booleans encoded as the strings "true"/"false", no nulls and
// no whitespace.
func canonicalJSON(value any) ([]byte, error) {
	var output bytes.Buffer
	if err := writeCanonical(&output, value); err != nil {
		return nil, err
	}
	return output.Bytes(), nil
}

func writeCanonical(output *bytes.Buffer, value any) error {
	switch typed := value.(type) {
	case map[string]any:
		keys := make([]string, 0, len(typed))
		for key := range typed {
			keys = append(keys, key)
		}
		sort.Strings(keys)
		output.WriteByte('{')
		for index, key := range keys {
			if index > 0 {
				output.WriteByte(',')
			}
			encoded, _ := canonicalString(key)
			output.Write(encoded)
			output.WriteByte(':')
			if err := writeCanonical(output, typed[key]); err != nil {
				return err
			}
		}
		output.WriteByte('}')
	case []any:
		output.WriteByte('[')
		for index, item := range typed {
			if index > 0 {
				output.WriteByte(',')
			}
			if err := writeCanonical(output, item); err != nil {
				return err
			}
		}
		output.WriteByte(']')
	case string:
		encoded, _ := canonicalString(typed)
		output.Write(encoded)
	case json.Number:
		literal := typed.String()
		if strings.ContainsAny(literal, ".eE") {
			return errors.New("canonical JSON accepts integers only")
		}
		output.WriteString(literal)
	case bool:
		if typed {
			output.WriteString(`"true"`)
		} else {
			output.WriteString(`"false"`)
		}
	case nil:
		return errors.New("canonical JSON cannot encode null")
	default:
		return fmt.Errorf("unsupported canonical JSON value %T", value)
	}
	return nil
}

func canonicalString(text string) ([]byte, error) {
	var encoded bytes.Buffer
	encoder := json.NewEncoder(&encoded)
	encoder.SetEscapeHTML(false)
	if err := encoder.Encode(text); err != nil {
		return nil, err
	}
	return bytes.TrimSuffix(encoded.Bytes(), []byte("\n")), nil
}

// RunRecoveryInspect implements `peri-platform recovery-inspect`.
func RunRecoveryInspect(arguments []string, _ io.Writer) error {
	flags := flag.NewFlagSet("recovery-inspect", flag.ContinueOnError)
	flags.SetOutput(io.Discard)
	stateDirectory := flags.String("state-dir", "", "private platform state directory")
	out := flags.String("out", "", "platform.json output path")
	if err := flags.Parse(arguments); err != nil {
		return err
	}
	if *stateDirectory == "" || *out == "" || flags.NArg() != 0 {
		return errors.New("usage: peri-platform recovery-inspect --state-dir DIR --out FILE")
	}
	inspection := inspectPlatform(*stateDirectory)
	if err := writePrivateJSON(*out, inspection); err != nil {
		return err
	}
	if inspection.Failure != nil {
		return fmt.Errorf("%s: %s", inspection.Failure.Step, inspection.Failure.Message)
	}
	return nil
}

func writePrivateJSON(path string, value any) error {
	encoded, err := json.MarshalIndent(value, "", "  ")
	if err != nil {
		return err
	}
	encoded = append(encoded, '\n')
	directory := filepath.Dir(path)
	file, err := os.CreateTemp(directory, ".private-*.tmp")
	if err != nil {
		return err
	}
	temporary := file.Name()
	defer os.Remove(temporary)
	if err := file.Chmod(0600); err != nil {
		file.Close()
		return err
	}
	if _, err := file.Write(encoded); err != nil {
		file.Close()
		return err
	}
	if err := file.Sync(); err != nil {
		file.Close()
		return err
	}
	if err := file.Close(); err != nil {
		return err
	}
	if err := os.Rename(temporary, path); err != nil {
		return err
	}
	return fsyncDirectory(directory)
}
