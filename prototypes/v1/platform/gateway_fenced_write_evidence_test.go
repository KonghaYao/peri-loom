package platform

import (
	"context"
	"encoding/json"
	"errors"
	"testing"

	controller "peri-loom/controller"
)

// fencedWorkerReply encodes the exact envelope the worker answers for a failed SQL
// command, so these tests exercise the real decoder instead of a hand-built
// SQLRPCError. `execution_completed` is the worker's own verdict; omitting it is
// how the worker says it has no proof, and the platform must not guess.
func fencedWorkerReply(test *testing.T, requestID, message string, completed *bool) []byte {
	test.Helper()
	fields := map[string]any{
		"version":    1,
		"request_id": requestID,
		"ok":         false,
		"result":     nil,
		"error":      message,
	}
	if completed != nil {
		fields["execution_completed"] = *completed
	}
	encoded, err := json.Marshal(fields)
	if err != nil {
		test.Fatal(err)
	}
	return encoded
}

func decodeFencedWorkerReply(test *testing.T, requestID, message string, completed *bool) *SQLRPCError {
	test.Helper()
	decoded := sqlDecode(context.Background(), fencedWorkerReply(test, requestID, message, completed), requestID, nil)
	if decoded == nil {
		test.Fatalf("the worker reply decoded without a failure: %s", message)
	}
	var failure *SQLRPCError
	if !errors.As(decoded, &failure) {
		test.Fatalf("the worker reply lost its SQL evidence: %v", decoded)
	}
	return failure
}

// A refusal the worker proved happened before execution ("SQL execution not
// entered") must not leave a commit doubt: the caller is told the statement never
// ran, and the database is not isolated. This is the shape the native execute
// pre-dispatch check produces after it attaches NotExecuted.
//
// The local revocation is a phrase the platform knows (503 sql_unavailable). The
// authority text is not in the phrase table, so it stays an upstream rejection
// (502); both are proven non-execution and neither may isolate the namespace.
func TestGatewayPredispatchRefusalReportsNotExecutedWithoutIsolation(test *testing.T) {
	for _, scenario := range []struct {
		name    string
		message string
		status  int
		code    string
	}{
		{"local_revocation", "SQL execution not entered: local ownership revoked or detached", 503, "sql_unavailable"},
		{"authority_rejection", "SQL execution not entered: authority operation rejected", 502, "upstream_rejected"},
	} {
		test.Run(scenario.name, func(test *testing.T) {
			completed := false
			fixture := newGatewayFixture(test)
			session := gatewayOpen(test, fixture, fixture.tokenA, fixture.first)
			requestID := "fenced_predispatch_" + scenario.name

			failure := decodeFencedWorkerReply(test, requestID, scenario.message, &completed)
			if failure.Ambiguous || !failure.evidence.Rejected() || failure.evidence.Executed() {
				test.Fatalf("the refusal reply was not read as proven non-execution: ambiguous=%t rejected=%t executed=%t",
					failure.Ambiguous, failure.evidence.Rejected(), failure.evidence.Executed())
			}
			fixture.upstream.setHook(func(context.Context, controller.Worker, map[string]any) (any, error) {
				return nil, failure
			})

			response := gatewayHTTP(test, fixture.gateway, fixture.tokenA, "/v1/sql/execute", map[string]any{
				"session": session, "sql": "INSERT INTO items VALUES (1)", "request_id": requestID,
			})
			if response.Code != scenario.status {
				test.Fatalf("pre-execution refusal status=%d body=%s", response.Code, response.Body.String())
			}
			var reply struct {
				RequestID string `json:"request_id"`
				OK        bool   `json:"ok"`
				Error     struct {
					Code               string `json:"code"`
					ExecutionCompleted *bool  `json:"execution_completed"`
					MayHaveCommitted   *bool  `json:"may_have_committed"`
				} `json:"error"`
			}
			if json.Unmarshal(response.Body.Bytes(), &reply) != nil || reply.RequestID != requestID || reply.OK ||
				reply.Error.Code != scenario.code || reply.Error.ExecutionCompleted == nil ||
				*reply.Error.ExecutionCompleted || reply.Error.MayHaveCommitted == nil || *reply.Error.MayHaveCommitted {
				test.Fatalf("pre-execution refusal lost its proof: %s", response.Body.String())
			}

			record := operationByRequestID(test, fixture.state, requestID)
			if record.State != "terminal" || record.BusinessOutcome != "not_executed" || !record.Rejected ||
				record.ExecutionCompleted || record.MayHaveCommitted || record.ExecutionProven {
				test.Fatalf("the refusal was recorded as something that may have committed: %+v", record)
			}

			// No isolation: the next request on the same database reaches a worker again.
			fixture.upstream.setHook(nil)
			after := gatewayHTTP(test, fixture.gateway, fixture.tokenA, "/v1/sql/execute", map[string]any{
				"session": session, "sql": "INSERT INTO items VALUES (2)", "request_id": requestID + "_after",
			})
			if after.Code == 409 && gatewayCode(test, after) == "database_isolated" {
				test.Fatalf("a proven pre-execution refusal isolated the database: %s", after.Body.String())
			}
			if after.Code != 200 {
				test.Fatalf("the database stopped serving after a pre-execution refusal: %d %s", after.Code, after.Body.String())
			}
		})
	}
}

// The mid-execution fence: the statement already stepped, the worker cannot prove
// whether the append landed, and it therefore omits `execution_completed`. The
// platform must answer an unknown outcome, record the commit doubt and isolate the
// namespace. Reclassifying this reply as `execution_completed=false` would tell a
// client that a write which may be durable is safe to replay.
func TestGatewayUnsettledFenceReplyStaysUnknownAndIsolates(test *testing.T) {
	const message = "current SQL operation outcome is unsettled: current SQL operation outcome is unsettled: " +
		"Internal error: remote IO: Fenced lease unavailable"
	fixture := newGatewayFixture(test)
	session := gatewayOpen(test, fixture, fixture.tokenA, fixture.first)
	requestID := "fenced_unsettled_write"

	failure := decodeFencedWorkerReply(test, requestID, message, nil)
	if !failure.Ambiguous || failure.evidence.Rejected() || failure.evidence.Executed() {
		test.Fatalf("an omitted verdict became a definite answer: ambiguous=%t rejected=%t executed=%t",
			failure.Ambiguous, failure.evidence.Rejected(), failure.evidence.Executed())
	}
	fixture.upstream.setHook(func(context.Context, controller.Worker, map[string]any) (any, error) {
		return nil, failure
	})

	response := gatewayHTTP(test, fixture.gateway, fixture.tokenA, "/v1/sql/execute", map[string]any{
		"session": session, "sql": "INSERT INTO items VALUES (1)", "request_id": requestID,
	})
	if response.Code != 502 {
		test.Fatalf("unsettled fence reply status=%d body=%s", response.Code, response.Body.String())
	}
	var reply struct {
		Error struct {
			Code               string `json:"code"`
			ExecutionCompleted *bool  `json:"execution_completed"`
			MayHaveCommitted   *bool  `json:"may_have_committed"`
		} `json:"error"`
	}
	if json.Unmarshal(response.Body.Bytes(), &reply) != nil || reply.Error.Code != "outcome_unknown" ||
		reply.Error.ExecutionCompleted != nil || reply.Error.MayHaveCommitted != nil {
		test.Fatalf("an unproven fence reply gained terminal proof: %s", response.Body.String())
	}

	record := operationByRequestID(test, fixture.state, requestID)
	if record.State != "quarantined" || record.BusinessOutcome != "unknown" || !record.Ambiguous || !record.MayHaveCommitted {
		test.Fatalf("the commit doubt was not recorded as a quarantine: %+v", record)
	}

	// The namespace stays isolated until an operator resolves the record.
	fixture.upstream.setHook(nil)
	after := gatewayHTTP(test, fixture.gateway, fixture.tokenA, "/v1/sql/open", map[string]any{"database": fixture.first})
	if after.Code != 409 || gatewayCode(test, after) != "database_isolated" {
		test.Fatalf("the unresolved write did not isolate its namespace: %d %s", after.Code, after.Body.String())
	}
}
