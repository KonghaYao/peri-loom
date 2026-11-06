package platform

import (
	"bytes"
	"errors"
	"os"
	"path/filepath"
)

// readOnlyJournal is the verified prefix of the operation sidecar. It is
// decoded without opening the writable journal: no witness is written, no
// lock is created, no legacy snapshot is re-sealed and no unverifiable tail is
// truncated.
type readOnlyJournal struct {
	sha256   string
	records  int
	verified bool
	view     State
}

func inspectOperationJournalReadOnly(directory string, state State) (readOnlyJournal, error) {
	result := readOnlyJournal{}
	if _, err := os.Lstat(filepath.Join(directory, "completion.genesis")); err == nil {
		return result, errors.New("v2 completion journal is outside the P0 read-only inspection scope")
	} else if !errors.Is(err, os.ErrNotExist) {
		return result, err
	}
	path := filepath.Join(directory, "journal")
	encoded, err := readOperationJournalBytes(path, operationJournalMaximumBytes)
	if err != nil {
		return result, err
	}
	witness, witnessed := readOperationJournalWitness(encoded[:operationJournalWitnessBytes-1])
	journal := &operationJournal{path: path}
	snapshotPath := operationJournalSnapshotPath(directory)
	if _, err := os.Lstat(snapshotPath); err == nil {
		var snapshot operationSnapshot
		if err := readDurableBounded(snapshotPath, operationJournalMaximumBytes, &snapshot); err != nil {
			return result, err
		}
		if err := verifySnapshotEnvelope(snapshot); err != nil {
			return result, err
		}
		if snapshot.EnvelopeVersion == 0 {
			return result, errors.New("legacy operation snapshot requires a reseal; read-only inspection refuses to rewrite it")
		}
		journal.snapshot = &snapshot
	} else if !errors.Is(err, os.ErrNotExist) {
		return result, err
	}
	entries, consumed := journal.parse(encoded[operationJournalWitnessBytes:])
	journal.size = operationJournalWitnessBytes + consumed
	if journal.size != int64(len(encoded)) {
		tail := encoded[journal.size:]
		if end := bytes.IndexByte(tail, '\n'); end >= 0 && journalRecordDecodable(tail[:end]) {
			return result, errors.New("corrupt complete operation record")
		}
		// An undecodable tail is a half-written append. Replay would drop it;
		// inspection accepts the verified prefix and never truncates the file.
	}
	if len(entries) > 0 {
		journal.records = entries
		journal.revision = entries[len(entries)-1].Payload.Revision
		journal.digest = entries[len(entries)-1].Hash
	}
	if journal.snapshot != nil && journal.snapshot.Revision > journal.revision {
		journal.revision = journal.snapshot.Revision
		journal.digest = journal.snapshot.Digest
	}
	if err := journal.verifySnapshot(entries); err != nil {
		return result, err
	}
	if err := journal.verifyWitness(witness, witnessed); err != nil {
		return result, err
	}
	view, err := cloneState(state)
	if err != nil {
		return result, err
	}
	if len(entries) > 0 || journal.snapshot != nil {
		journal.applyView(state.Revision, &view)
	}
	if err := validateState(view, nil); err != nil {
		return result, err
	}
	return readOnlyJournal{
		sha256:   digestHex(encoded),
		records:  len(entries),
		verified: true,
		view:     view,
	}, nil
}
