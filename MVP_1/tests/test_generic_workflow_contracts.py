"""Workflow schema and pure semantics conformance tests."""

from copy import deepcopy

from jsonschema import Draft202012Validator
import pytest

from agentic_assessment.generic_workflow.canonicalization import WorkflowError
from agentic_assessment.generic_workflow.validation import (
    load_schema, validate_local, validate_structure,
)
from test_generic_workflow_revision import complete_records

AT = "2026-12-15T14:00:00.000000Z"
LATER = "2026-12-15T15:00:00.000000Z"


def populated_records():
    records = complete_records()
    approvals = records["HUMAN_AUTHORIZATION_RECORD"]["approvals"]
    approvals[0]["basis_refs"] = ["B", "A"]
    approvals.append(dict(approvals[0], principal_id="HUM-2", role_assignment_id="ASSIGN-2"))
    snapshot = records["AUTHORITY_SNAPSHOT"]
    trace = records["WORKFLOW_TRACE"]
    for index in (1, 2):
        snapshot["principals"].append(dict(
            principal_id=f"HUM-{index}", principal_type="HUMAN",
            external_identity_ref=f"Person {index}", status="ACTIVE",
        ))
        snapshot["role_assignments"].append(dict(
            assignment_id=f"ASG-{index}", principal_id=f"HUM-{index}", role="AIMS_OWNER",
            scope_type="ASSESSMENT", scope_id="ASM-001", effective_from=AT, effective_until=None,
        ))
        snapshot["revocations"].append(dict(
            revocation_id=f"REVOKE-{index}", target_type="AUTHORIZATION",
            target_id=f"HIST-{index}", effective_at=AT, reason="Superseded",
            source_reference="Recorded decision",
        ))
        snapshot["independence_rules"].append(dict(
            rule_id=f"RULE-{index}",
            action=("CONFIRM_APPLICABLE", "CONFIRM_NOT_APPLICABLE")[index - 1],
            distinct_from_originator=True, distinct_from_content_reviewer=False,
            distinct_from_evidence_acceptor=False, distinct_approvers_required=True,
        ))
        trace["entries"].append(dict(
            entry_id=f"ENTRY-{index}", sequence=index, stage_id="S01", component_id="COMP",
            event_type="STAGE_EXECUTION", status="SUCCEEDED", occurred_at=AT,
            subject_revision_id=None, authorization_record_id=None, v2_event_id=None,
            reason_code=None, result_digest=None,
        ))
        trace["record_revisions"].append(dict(
            record_type="ASSESSMENT_PLAN", logical_record_id="PLAN",
            record_revision_id=f"PLAN-{index}", content_digest="a" * 64,
            dependency_revision_ids=["EXT-1", "EXT-2"], supersedes_record_revision_id=None,
        ))
        trace["requirement_summaries"].append(dict(
            requirement_ref=f"5.{index}", outcome="UNSUPPORTED",
            expected_question_ids=["A", "B", "C", "D"],
            assessment_revision_ids=["RA-1", "RA-2"], missing_question_ids=["A", "B"],
            unresolved_question_ids=["C", "D"],
        ))
    records["FINALIZATION_RECORD"]["gate_results"][0]["basis_revision_ids"] = ["B", "A"]
    return records


def _get(record, path):
    for part in path:
        record = record[part]
    return record


def _shapes(schema, root, record, path=()):
    if "$ref" in schema:
        schema = root["$defs"][schema["$ref"].split("/")[-1]]
    if schema.get("type") == "object":
        yield path, schema
        for key, subschema in schema["properties"].items():
            yield from _shapes(subschema, root, record[key], (*path, key))
    elif schema.get("type") == "array" and record:
        yield from _shapes(schema["items"], root, record[0], (*path, 0))


def _field_cases():
    for kind, record in populated_records().items():
        contract = "workflow." + kind.lower()
        schema = load_schema(contract)
        for path, shape in _shapes(schema, schema, record):
            yield pytest.param(contract, kind, path, shape, id=f"{kind}-{path}")


@pytest.mark.parametrize("contract,kind,path,shape", list(_field_cases()))
def test_closed_object_field_matrix(contract, kind, path, shape):
    original = populated_records()[kind]
    validate_local(contract, original)
    assert shape["additionalProperties"] is False
    assert set(shape["required"]) == set(shape["properties"])
    changed = deepcopy(original)
    _get(changed, path)["extra"] = 1
    with pytest.raises(WorkflowError):
        validate_structure(contract, changed)
    root = load_schema(contract)
    for field, field_shape in shape["properties"].items():
        record = deepcopy(original)
        del _get(record, path)[field]
        with pytest.raises(WorkflowError, match="schema_required"):
            validate_structure(contract, record)
        _get(record, path)[field] = {}
        with pytest.raises(WorkflowError):
            validate_structure(contract, record)
        nullable = any(part.get("type") == "null" for part in field_shape.get("anyOf", []))
        _get(record, path)[field] = None
        if nullable:
            validate_structure(contract, record)
        else:
            with pytest.raises(WorkflowError):
                validate_structure(contract, record)
        enum_shape = field_shape.get("anyOf", [field_shape])[0]
        if "$ref" in enum_shape:
            enum_shape = root["$defs"][enum_shape["$ref"].split("/")[-1]]
        if "enum" in enum_shape:
            for value in enum_shape["enum"]:
                _get(record, path)[field] = value
                validate_structure(contract, record)
            _get(record, path)[field] = "UNKNOWN_ENUM_VALUE"
            with pytest.raises(WorkflowError):
                validate_structure(contract, record)


@pytest.mark.parametrize("kind", populated_records())
def test_schema_resource(kind):
    contract = "workflow." + kind.lower()
    schema = load_schema(contract)
    Draft202012Validator.check_schema(schema)
    assert schema["title"] == contract
    validate_structure(contract, populated_records()[kind])
    schema.clear()
    assert load_schema(contract)["title"] == contract


@pytest.mark.parametrize("field,value", [
    ("assessment_id", "x\n"), ("assessment_id", "é"), ("assessment_id", "x" * 161),
    ("plan_digest", "A" * 64), ("plan_digest", "a" * 63 + "\n"),
    ("approved_at", "2026-02-30T14:00:00.000000Z"),
    ("approved_at", "2026-12-15T24:00:00.000000Z"),
    ("approved_at", "2026-12-15T14:00:60.000000Z"),
    ("approved_at", "0000-12-15T14:00:00.000000Z"),
    ("approved_at", "2026-12-15T14:00:00.000000+00:00"),
    ("approved_at", "2026-12-15T14:00:00.000000Z\n"),
    ("revision", True), ("revision", 1.0), ("revision", 0), ("revision", 2147483648),
])
def test_plan_structural_boundaries(field, value):
    record = complete_records()["PLAN_APPROVAL_BINDING"]
    record[field] = value
    with pytest.raises(WorkflowError):
        validate_structure("workflow.plan_approval_binding", record)


def test_allowed_boundaries():
    record = complete_records()["PLAN_APPROVAL_BINDING"]
    record.update(assessment_id="x" * 160, revision=2147483647,
                  supersedes_plan_revision_id="OLD", approved_at="0001-01-01T00:00:00.000000Z")
    validate_local("workflow.plan_approval_binding", record)
    decision = complete_records()["APPLICABILITY_DECISION_RECORD"]
    decision["rationale"] = "\x1c"
    validate_local("workflow.applicability_decision_record", decision)
    for rationale in ("\u0085\u00a0\u3000", "\ud800", ""):
        decision["rationale"] = rationale
        with pytest.raises(WorkflowError):
            validate_structure("workflow.applicability_decision_record", decision)


@pytest.mark.parametrize("kind,path,value,code", [
    ("PLAN_APPROVAL_BINDING", ("supersedes_plan_revision_id",), "OLD", "revision_predecessor"),
    ("PLAN_APPROVAL_BINDING", ("revision",), 2, "revision_predecessor"),
    ("HUMAN_AUTHORIZATION_RECORD", ("approval_rule_id",), "HAR-001", "action_rule_subject"),
    ("HUMAN_AUTHORIZATION_RECORD", ("originator_principal_id",), "HUM-1", "plan_self_approval"),
    ("HUMAN_AUTHORIZATION_RECORD", ("originator_principal_id",), None, "missing_originator"),
    ("HUMAN_AUTHORIZATION_RECORD", ("valid_until",), AT, "invalid_interval"),
    ("HUMAN_AUTHORIZATION_RECORD", ("approvals", 0, "approved_at"), LATER, "approval_after_issue"),
    ("HUMAN_AUTHORIZATION_RECORD", ("approvals", 1, "principal_id"), "HUM-1", "duplicate_key"),
    ("HUMAN_AUTHORIZATION_RECORD", ("approvals", 1, "role_assignment_id"), "ASSIGN-1", "duplicate_key"),
    ("HUMAN_AUTHORIZATION_RECORD", ("supersedes_authorization_id",), "AUTH-1", "self_predecessor"),
    ("APPLICABILITY_DECISION_RECORD", ("revision",), 2, "revision_predecessor"),
    ("APPLICABILITY_DECISION_RECORD", ("basis_refs",), ["A", "A"], "duplicate_key"),
    ("WORKFLOW_TRACE", ("entries", 0, "status"), "BLOCKED", "missing_reason"),
    ("WORKFLOW_TRACE", ("entries", 1, "sequence"), 3, "entry_sequence"),
    ("WORKFLOW_TRACE", ("entries", 0, "occurred_at"), LATER, "entry_time"),
    ("WORKFLOW_TRACE", ("entries", 1, "entry_id"), "ENTRY-1", "duplicate_key"),
    ("WORKFLOW_TRACE", ("requirement_summaries", 0, "missing_question_ids"), ["Z"], "question_sets"),
    ("WORKFLOW_TRACE", ("requirement_summaries", 0, "unresolved_question_ids"), ["A"], "question_sets"),
    ("WORKFLOW_TRACE", ("requirement_summaries", 0, "outcome"), "SUPPORTED", "summary_outcome"),
    ("WORKFLOW_TRACE", ("record_revisions", 0, "dependency_revision_ids"), ["PLAN-1"], "self_dependency"),
    ("FINALIZATION_RECORD", ("gate_results", 0, "gate_id"), "FG02", "duplicate_key"),
    ("FINALIZATION_RECORD", ("gate_results", 0, "reason_code"), None, "gate_reason"),
    ("FINALIZATION_RECORD", ("eligibility",), "ELIGIBLE", "gate_eligibility"),
    ("FINALIZATION_RECORD", ("assessed_question_count",), 1, "inconsistent_counts"),
    ("AUTHORITY_SNAPSHOT", ("effective_until",), AT, "invalid_interval"),
    ("AUTHORITY_SNAPSHOT", ("issued_at",), LATER, "snapshot_issue_time"),
    ("AUTHORITY_SNAPSHOT", ("role_assignments", 0, "principal_id"), "OTHER", "assignment_principal"),
    ("AUTHORITY_SNAPSHOT", ("role_assignments", 0, "effective_until"), AT, "invalid_interval"),
    ("AUTHORITY_SNAPSHOT", ("role_assignments", 0, "effective_from"), "2026-12-15T13:00:00.000000Z", "assignment_interval"),
    ("AUTHORITY_SNAPSHOT", ("principals", 1, "external_identity_ref"), "Person 1", "duplicate_key"),
    ("AUTHORITY_SNAPSHOT", ("independence_rules", 1, "action"), "CONFIRM_APPLICABLE", "duplicate_key"),
])
def test_semantic_mutations(kind, path, value, code):
    record = populated_records()[kind]
    _get(record, path[:-1])[path[-1]] = value
    before = deepcopy(record)
    contract = "workflow." + kind.lower()
    validate_structure(contract, record)
    with pytest.raises(WorkflowError, match=code):
        validate_local(contract, record)
    assert record == before


def test_trace_cycle_and_linearity():
    trace = populated_records()["WORKFLOW_TRACE"]
    first, second = trace["record_revisions"]
    first["dependency_revision_ids"] = ["PLAN-2"]
    second["dependency_revision_ids"] = ["PLAN-1"]
    with pytest.raises(WorkflowError, match="dependency_cycle"):
        validate_local("workflow.workflow_trace", trace)
    first["dependency_revision_ids"] = ["OLD"]
    second["dependency_revision_ids"] = ["OLD"]
    first["supersedes_record_revision_id"] = "OLD"
    validate_local("workflow.workflow_trace", trace)
    second["supersedes_record_revision_id"] = "OLD"
    with pytest.raises(WorkflowError, match="revision_fork"):
        validate_local("workflow.workflow_trace", trace)


def test_finalization_counts_and_eligibility():
    record = complete_records()["FINALIZATION_RECORD"]
    record.update(mandatory_question_count=2, assessed_question_count=2, applicable_question_count=1,
                  not_applicable_question_count=1, unsupported_question_count=1,
                  required_finding_count=1, disposed_finding_count=1, eligibility="ELIGIBLE")
    for row in record["gate_results"]:
        row.update(status="PASS", reason_code=None, basis_revision_ids=["REV-1"])
    validate_local("workflow.finalization_record", record)
    record.update(applicable_question_count=0, not_applicable_question_count=2, unsupported_question_count=0)
    with pytest.raises(WorkflowError, match="eligible_counts"):
        validate_local("workflow.finalization_record", record)
    record["mandatory_question_count"] = 2**63
    with pytest.raises(WorkflowError):
        validate_structure("workflow.finalization_record", record)


def test_schema_allowlist_and_denial():
    for unknown in ("../requirement_assessment", "workflow.unknown", "human_authorization_record"):
        with pytest.raises(WorkflowError, match="unknown_contract"):
            load_schema(unknown)
    record = complete_records()["HUMAN_AUTHORIZATION_RECORD"]
    contract = "workflow.human_authorization_record"
    record["decision"] = "DENIED"
    validate_local(contract, record)
    for field, value in (("approvals", []), ("action", "OVERRIDE_POLICY_DECISION"), ("approval_rule_id", "HAR-006")):
        with pytest.raises(WorkflowError):
            validate_structure(contract, dict(record, **{field: value}))



@pytest.mark.parametrize("kind,current,previous", [
    ("PLAN_APPROVAL_BINDING", "plan_revision_id", "supersedes_plan_revision_id"),
    ("APPLICABILITY_DECISION_RECORD", "decision_revision_id", "supersedes_revision_id"),
    ("AUTHORITY_SNAPSHOT", "authority_snapshot_id", "supersedes_snapshot_id"),
])
def test_revision_predecessor_edges(kind, current, previous):
    record = complete_records()[kind]
    contract = "workflow." + kind.lower()
    record.update(revision=2, **{previous: "OPAQUE-PRIOR"})
    validate_local(contract, record)
    record[previous] = record[current]
    with pytest.raises(WorkflowError, match="self_predecessor"):
        validate_local(contract, record)


def test_finite_snapshot_intervals_and_nested_boolean():
    record = populated_records()["AUTHORITY_SNAPSHOT"]
    contract = "workflow.authority_snapshot"
    record["effective_until"] = LATER
    with pytest.raises(WorkflowError, match="assignment_interval"):
        validate_local(contract, record)
    for row in record["role_assignments"]:
        row["effective_until"] = LATER
    validate_local(contract, record)
    for invalid in (False, 1, "true"):
        record["independence_rules"][0]["distinct_approvers_required"] = invalid
        with pytest.raises(WorkflowError):
            validate_structure(contract, record)
