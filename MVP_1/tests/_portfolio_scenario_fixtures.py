"""Helpers for replaying variants of committed portfolio scenarios."""

import pytest

from agentic_assessment.clause05_portfolio_scenarios import run_scenario
from agentic_assessment.generic_workflow.canonicalization import WorkflowError, canonical_bytes, parse_json
from agentic_assessment.generic_workflow.records import projection_bytes, projection_digest, raw_digest
from agentic_assessment.generic_workflow.workflow import FinalWorkflow


def _pack_paths(root, scenario_id):
    return root / f"{scenario_id}.json", root / f"{scenario_id}.authority.json"


def _read_pack(root, scenario_id):
    return tuple(parse_json(path.read_bytes()) for path in _pack_paths(root, scenario_id))


def _write_pack(root, scenario_id, request, authority):
    for path, row in zip(_pack_paths(root, scenario_id), (request, authority), strict=True):
        path.write_bytes(canonical_bytes(row))


def _omit_intent(request, authority, collection, **identity):
    """Remove one authored intent and the two records used to authorize it."""
    matches = [
        row for row in request[collection] if all(row[key] == value for key, value in identity.items())
    ]
    assert len(matches) == 1
    row, = matches
    request[collection].remove(row)
    del request["authorizations"][row["authorization_id"]]
    del authority["approvals"][row["authorization_id"]]


def _observe_variant(monkeypatch, root, scenario_id, output_root, expected_error, *, runner=run_scenario):
    """Observe the raw outcome while the public runner still enforces pack expectations."""
    results = []
    run_workflow = FinalWorkflow.run

    def observe(workflow, request, *, now):
        result = run_workflow(workflow, request, now=now)
        results.append(result)
        return result

    monkeypatch.setattr(FinalWorkflow, "run", observe)
    with pytest.raises(WorkflowError) as error:
        runner(scenario_id, scenario_root=root, output_root=output_root)
    assert error.value.code == expected_error
    assert not (output_root / scenario_id).exists()
    result, = results
    return result


def _atomic(result, question_id):
    record, = [row for row in result.report["atomic"] if row["question_id"] == question_id]
    return record


def _assert_draft(result, failed_gates):
    assert result.state == "BLOCKED" and result.reason == "finalization_ineligible"
    assert result.report["report_state"]["status"] == "DRAFT"
    assert result.finalization["eligibility"] == "NOT_ELIGIBLE"
    assert {row["gate_id"]: row["reason_code"] for row in result.gate_results if row["status"] == "FAIL"} == failed_gates
    assert result.receipt is None and result.publication_status is None


def _assert_stopped(result, *, state, reason, stage):
    assert (result.state, result.reason) == (state, reason)
    assert result.report is None and result.finalization is None
    assert result.receipt is None and result.publication_status is None
    assert result.trace["entries"][-1]["stage_id"] == stage
    assert result.trace["entries"][-1]["reason_code"] == reason


def _accepted_artifacts(result, question_id):
    record = _atomic(result, question_id)
    credits = set(record["accepted_evidence_acceptance_ids"])
    return {row["evidence_id"] for row in result.report["acceptances"] if row["acceptance_id"] in credits}


def _rebind_snapshot(
    request, authority, variant, *,
    acceptor_id="HUM-SYN-C05-EVIDENCE-ACCEPTOR", snapshot_id=None,
):
    """Rebind existing WC02 records to one dedicated fixture snapshot."""
    projection = parse_json(projection_bytes("DP04", authority["snapshot"]))
    snapshot = projection["payload"]
    snapshot["authority_snapshot_id"] = snapshot_id or f"SYN-WC06-C05-S3-H-{variant}"
    if variant == "AUTOMATED":
        principal, = [row for row in snapshot["principals"] if row["principal_id"] == acceptor_id]
        principal["principal_type"] = "AUTOMATED"
    else:
        assignment, = [row for row in snapshot["role_assignments"] if row["principal_id"] == acceptor_id]
        assignment["scope_id"] = "ASM-SYN-C05-OUTSIDE-SCOPE"
    # Hash the framed projection directly because AUTOMATED violates the WC06 enum.
    digest = raw_digest(canonical_bytes(projection))
    authority["snapshot"] = dict(snapshot, snapshot_digest=digest)
    authority["authority_pin"].update(snapshot_id=snapshot["authority_snapshot_id"], snapshot_digest=digest)
    for identifier, wc02 in request["authorizations"].items():
        wc02["authority_snapshot_id"] = snapshot["authority_snapshot_id"]
        authority["approvals"][identifier]["authorization_digest"] = projection_digest(
            "DP10", wc02, record_type="HUMAN_AUTHORIZATION_RECORD",
        )
