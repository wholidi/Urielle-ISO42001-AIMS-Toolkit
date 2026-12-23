"""NCS-02 literal identities and verified Session C gate tests."""

from copy import deepcopy
from dataclasses import replace
from importlib.resources import files
from pathlib import Path

import pytest
import yaml

from agentic_assessment.generic_workflow import workflow
from agentic_assessment.generic_workflow.authorization_gateway import AuthorizationGateway
from agentic_assessment.generic_workflow.canonicalization import WorkflowError, canonical_bytes, parse_json
from agentic_assessment.generic_workflow.finalization import (
    evaluate_finalization, framed_digest, frozen_content, frozen_revision, prefix_digest,
    record_set_digest, validate_candidate_trace, validate_records,
)
from agentic_assessment.generic_workflow.publication import Destination
from agentic_assessment.generic_workflow.records import projection_digest, raw_digest, subject_revision, verify_identities
from agentic_assessment.generic_workflow.validation import FINAL, TRACE
from test_generic_workflow_execution import ASSESSMENT, Clause05Provider, Demonstration, NOW, START, ToyProvider

D = "a" * 64
PIN = "c2bd9022c23087d3406e4b0aa01a433cce370fb97e997e5b11458ff092fed954"
SCOPE = dict(assessment_id="ASM-001", execution_revision_id="EXEC-1", approved_plan_revision_id="PLAN-1")


def test_literal_dp06_preimage():
    entries = [
        dict(entry_id=f"ENTRY-{i}", sequence=i, stage_id=f"S{i:02}", component_id="generic_workflow.engine",
             event_type="STAGE_EXECUTION", status="SUCCEEDED", occurred_at=START, subject_revision_id=None,
             authorization_record_id=None, v2_event_id=None, reason_code="FINALIZATION_INPUT_FROZEN" if i==12 else None,
             result_digest=D if i==12 else None)
        for i in range(1, 13)
    ]
    prefix = dict(schema_version="1.0.0", trace_id="TRACE-1", run_id="RUN-1", **SCOPE,
                  provider_snapshot_digest=D, governance_snapshot_digest=D, authority_snapshot_id="SNAP-1",
                  assurance_classification="CONTROLLED_DEMONSTRATION", entries=entries, record_revisions=[],
                  requirement_summaries=[], execution_state="RUNNING",
                  trace_digest="597f0c3a30415819b058ac1ad5785cb28962974a66cc8090312fa72a3f735ed5")
    assert prefix_digest(prefix) == "c0a87910b86086f428292e5f9edcf5644ffaf7d0eddd0359fb32711debb22a8c"
    prefix["entries"][-1]["reason_code"] = None
    prefix["trace_digest"] = projection_digest("DP05", prefix)
    with pytest.raises(WorkflowError, match="invalid_prefix_boundary"):
        prefix_digest(prefix)


def test_literal_frozen_companion_and_dp07():
    record = dict(schema_version="2.0.0", mapping_id="MAP-001", assessment_id="ASM-001", question_id="Q-001",
                  requirement_ref="5.2", evidence_id="EVD-001", mapping_status="IN_SCOPE", created_at=START)
    deps = ["PLAN-1"]
    content = frozen_content("EVIDENCE_MAPPING", record)
    revision = frozen_revision("EVIDENCE_MAPPING", record, deps)
    assert content == "288728951fcffd345435fa9be6c96d821ee1443c623a6d223cc9b0f4a271e9ab"
    assert revision == "REV-4c874be853b277c87c64a330af2f87e8a3cbdc6b11a242b484b3ec4772e6bc1a"
    identity = dict(record_type="EVIDENCE_MAPPING", logical_record_id="MAP-001", record_revision_id=revision,
                    content_digest=content, dependency_revision_ids=deps, supersedes_record_revision_id=None)
    assert record_set_digest(dict(**SCOPE, records=[identity])) == (
        "0cabc9a69e753cd6194ae8491a2976a41d02ee6c786f701d5141e3091126b8b1"
    )
    assert frozen_content("EVIDENCE_MAPPING", dict(record, mapping_status="PROPOSED")) != content
    with pytest.raises(WorkflowError, match="duplicate_current_record"):
        record_set_digest(dict(**SCOPE, records=[identity, identity]))
    with pytest.raises(WorkflowError, match="duplicate_revision_reference"):
        frozen_revision("EVIDENCE_MAPPING", record, deps * 2)


def final_demo(tmp_path, provider=None, *, output="revision-one", policy=None):
    tmp_path.mkdir(parents=True, exist_ok=True)
    demo = Demonstration(provider or ToyProvider(), tmp_path)
    raw = files("governance").joinpath("generic_workflow_policy_s56.yaml").read_bytes()
    data = raw if policy is None else yaml.safe_dump(policy).encode()
    gateway = AuthorizationGateway(policy_profile="S56", expected_policy_digest=(
        PIN if policy is None else raw_digest(data)
    ), policy_bytes=data, trust_context=lambda: None)
    destination_payload = dict(schema_version="1.0.0", destination_id="DESTINATION-DEMO", assessment_id=ASSESSMENT,
        approved_plan_revision_id=demo.scope.plan_revision_id, run_id=demo.req.run_id,
        resolved_root=str(tmp_path.resolve()), relative_directory=output)
    destination = Destination(canonical_bytes(destination_payload),
                              "REV-" + framed_digest("OUTPUT_DESTINATION_BINDING", destination_payload))

    def locate(identifier):
        selected = demo.trusted.get(identifier)
        return None if selected is None else workflow.FinalApproval(selected.gateway._trust_context(), selected.operation)

    def engine():
        return workflow.FinalWorkflow(gateway=gateway, registry=demo.registry, scope=demo.scope, resolve_approval=locate,
                                      evidence_root=tmp_path, destination=destination, policy_bytes=data,
                                      finalization_record_id=f"FIN-{output}")

    return demo, engine, destination


def read_bundle(destination):
    root, name = (parse_json(destination.binding_bytes)[key] for key in ("resolved_root", "relative_directory"))
    directory = Path(root) / name
    return {file.name: parse_json(file.read_bytes()) for file in directory.glob("*.json")}


def test_complete_clause05_final_and_retained_prefix(tmp_path):
    demo, engine, destination = final_demo(tmp_path, Clause05Provider())
    demo.applicability("NOT_APPLICABLE")
    demo.evidence([q for q in demo.provider.spec.questions if q.condition_id is None])
    instance = engine()
    result = instance.run(demo.req, now=NOW)
    assert result.state == "COMPLETED", (result.reason, result.gate_results)
    assert result.publication_status == "VERIFIED_COMMITTED"
    assert result.report["report_state"]["status"] == "FINAL"
    assert len(result.report["atomic"]) == 21
    assert result.report["requirements"] == {"5.1":"SUPPORTED","5.2":"SUPPORTED","5.3":"SUPPORTED"}
    assert [row["gate_id"] for row in result.gate_results] == [f"FG{i:02}" for i in range(1,15)]
    assert all(row["status"] == "PASS" and row["basis_revision_ids"] for row in result.gate_results)
    verify_identities(FINAL, result.finalization)
    verify_identities(TRACE, result.trace)
    sealed = read_bundle(destination)
    prefix, candidate = sealed["trace-prefix.json"], sealed["workflow-trace.json"]
    validate_candidate_trace(prefix, candidate)
    assert result.trace["entries"][-1]["event_type"] == "OUTPUT_COMMITTED"
    assert result.trace["entries"][-1]["result_digest"] == result.receipt["receipt_digest"]
    assert result.trace["execution_revision_id"] == prefix["execution_revision_id"] == candidate["execution_revision_id"]
    assert not any(entry["event_type"] == "OUTPUT_COMMITTED" for entry in candidate["entries"])
    assert instance.run(demo.req, now=NOW) == result


def test_unresolved_and_all_na_cannot_finish(tmp_path):
    demo, engine, _ = final_demo(tmp_path / "unresolved", Clause05Provider())
    result = engine().run(demo.req, now=NOW)
    assert result.state == "BLOCKED" and result.report["report_state"]["status"] == "DRAFT"
    assert result.finalization["eligibility"] == "NOT_ELIGIBLE"
    assert {row["gate_id"] for row in result.gate_results if row["status"] == "FAIL"} >= {"FG05", "FG08"}
    assert not (tmp_path / "unresolved/revision-one").exists()

    provider = ToyProvider()
    provider.spec = replace(provider.spec, questions=tuple(replace(q, condition_id="COND-"+q.question_id,
                                                  condition_digest=D) for q in provider.spec.questions))
    demo, engine, _ = final_demo(tmp_path / "all-na", provider)
    demo.applicability("NOT_APPLICABLE")
    first = demo.req.applicability[0]
    other = provider.spec.questions[1]
    second = {key: value for key,value in first.items() if key not in ("decision_revision_id", "authorization_record_id")}
    second.update(decision_id="DEC-OTHER", question_id=other.question_id, condition_id=other.condition_id)
    second.update(decision_revision_id=subject_revision("DP03", second), authorization_record_id="AUTH-OTHER")
    demo.authorize("AUTH-OTHER", "CONFIRM_NOT_APPLICABLE", "DEC-OTHER", second["decision_revision_id"],
                   projection_digest("DP03", second), "HUM-OWNER")
    demo.req.applicability = first, second
    demo.scope = replace(demo.scope, applicability_heads=tuple(
        (row["question_id"], row["decision_revision_id"]) for row in demo.req.applicability
    ))
    result = engine().run(demo.req, now=NOW)
    assert result.state == "BLOCKED" and result.finalization["not_applicable_question_count"] == 2
    assert result.finalization["applicable_question_count"] == 0
    assert result.gate_results[8]["status"] == "FAIL"


def test_mandatory_stale_and_forged_head_fail_closed(tmp_path):
    demo, engine, _ = final_demo(tmp_path, Clause05Provider())
    demo.applicability("NOT_APPLICABLE")
    demo.scope = replace(demo.scope, applicability_heads=((demo.req.applicability[0]["question_id"], "STALE"),))
    stale = engine().run(demo.req, now=NOW)
    assert stale.state == "BLOCKED" and stale.gate_results[4]["status"] == "FAIL"
    demo.scope = replace(demo.scope, applicability_heads=((demo.req.applicability[0]["question_id"],
                                                           demo.req.applicability[0]["decision_revision_id"]),))
    forged = parse_json(demo.req.authorizations["AUTH-APP"])
    forged["subject_digest"] = D
    demo.req.authorizations["AUTH-APP"] = canonical_bytes(forged)
    result = engine().run(demo.req, now=NOW)
    assert result.state in {"BLOCKED", "VALIDATION_FAILED"} and result.report is None


def test_gate_adverse_cases_recompute_from_actual_inputs(tmp_path, monkeypatch):
    demo, engine, destination = final_demo(tmp_path)
    demo.evidence(demo.provider.spec.questions)
    captured = []

    def retain(*inputs):
        captured.append(inputs)
        return evaluate_finalization(*inputs)

    monkeypatch.setattr(workflow, "evaluate_finalization", retain)
    assert engine().run(demo.req, now=NOW).state == "COMPLETED"
    run, prefix, inventory, events, binding, ready = captured[0]

    def fail(number, *, other_prefix=prefix, other_inventory=inventory, destination_ready=ready):
        _, gates = evaluate_finalization(run, other_prefix, other_inventory, events, binding, destination_ready)
        assert gates[number-1]["status"] == "FAIL", gates[number-1]

    changed = deepcopy(prefix)
    changed["governance_snapshot_digest"] = D
    changed["trace_digest"] = projection_digest("DP05", changed)
    fail(1, other_prefix=changed)
    with monkeypatch.context() as patch:
        patch.setitem(run.req.plan, "plan_digest", D)
        fail(2)
    with monkeypatch.context() as patch:
        patch.setitem(run.req.plan, "mandatory_coverage_digest", D)
        fail(3)
    qid = min(run.atomic)
    with monkeypatch.context() as patch:
        patch.delitem(run.atomic, qid)
        fail(4)
        fail(8)
    mid = min(run.mappings)
    with monkeypatch.context() as patch:
        patch.setitem(run.mappings[mid], "mapping_status", "PROPOSED")
        fail(6)
    with monkeypatch.context() as patch:
        patch.setitem(run.lifecycle[mid], "state", "UNABLE_TO_ESTABLISH")
        fail(7)
    with monkeypatch.context() as patch:
        patch.setitem(run.atomic[qid], "outcome", "UNRESOLVED")
        patch.setitem(run.atomic[qid], "accepted_evidence_acceptance_ids", [])
        fail(10)
        fail(11)
    corrupt = deepcopy(inventory)
    corrupt["records"][0]["identity"]["dependency_revision_ids"] = ["STALE"]
    fail(12, other_inventory=corrupt)
    with pytest.raises(WorkflowError):
        validate_records(corrupt, prefix, events)
    changed = deepcopy(prefix)
    changed["entries"][-1]["reason_code"] = None
    changed["trace_digest"] = projection_digest("DP05", changed)
    fail(13, other_prefix=changed)
    fail(14, destination_ready=False)


def test_disposition_required_for_unsupported_and_checkpoint_replay(tmp_path):
    demo, engine, destination = final_demo(tmp_path)
    demo.evidence(demo.provider.spec.questions, reject="Q-TST-001")
    runner = engine()
    blocked = runner.run(demo.req, now=NOW)
    assert blocked.state == "BLOCKED", blocked.reason
    assert blocked.gate_results[10]["status"] == "FAIL"
    finding, = blocked.report["findings"]
    target = finding["finding_id"]
    intent,_ = demo.operation("AUTH-FINDING", "ACCEPT_ASSESSMENT_FINDING", target, "ACCEPTED", "HUM-FINDING", dict(
        requirement_assessment_id=finding["requirement_assessment_id"], question_id=finding["question_id"],
        condition=finding["condition"], criteria=finding["criteria"], created_at=finding["created_at"],
        outcome="UNSUPPORTED",
    ))
    demo.req.dispositions[target] = intent
    checkpoint = runner.run(replace(demo.req, pause_after=3), now=NOW)
    assert not (tmp_path / "revision-one").exists()
    completed = runner.resume(demo.req, now=NOW, checkpoint=checkpoint.trace,
                              expected_checkpoint_digest=checkpoint.trace["trace_digest"])
    assert completed.state == "COMPLETED", (completed.reason, completed.gate_results)
    assert completed.report["report_state"]["status"] == "FINAL"
    assert completed.finalization["unsupported_question_count"] == completed.finalization["disposed_finding_count"] == 1
    with pytest.raises(WorkflowError, match="terminal_checkpoint"):
        runner.resume(demo.req, now=NOW, checkpoint=completed.trace, expected_checkpoint_digest=completed.trace["trace_digest"])
    assert read_bundle(destination)["report.json"]["requirements"]["9.1"] == "UNSUPPORTED"
