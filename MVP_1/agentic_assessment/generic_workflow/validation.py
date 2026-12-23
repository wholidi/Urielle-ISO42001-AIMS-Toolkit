"""Structural and local semantic validation of the six workflow contracts."""

from collections import defaultdict
from copy import deepcopy
from datetime import datetime
from functools import lru_cache
from graphlib import CycleError, TopologicalSorter
from importlib.resources import files

from jsonschema import Draft202012Validator, FormatChecker
from referencing import Registry

from .canonicalization import WorkflowError, check_json, parse_json

PLAN = "workflow.plan_approval_binding"
AUTH = "workflow.human_authorization_record"
APPLICABILITY = "workflow.applicability_decision_record"
TRACE = "workflow.workflow_trace"
FINAL = "workflow.finalization_record"
SNAPSHOT = "workflow.authority_snapshot"
CONTRACTS = (PLAN, AUTH, APPLICABILITY, TRACE, FINAL, SNAPSHOT)

_RULES = {
    "ACCEPT_ASSESSMENT_FINDING": ("HAR-001", "FINDING_DISPOSITION"),
    "MODIFY_ASSESSMENT_FINDING": ("HAR-002", "FINDING_DISPOSITION"),
    "REJECT_ASSESSMENT_FINDING": ("HAR-003", "FINDING_DISPOSITION"),
    "CONFIRM_NOT_APPLICABLE": ("HAR-004", "APPLICABILITY_DECISION"),
    "APPROVE_EVIDENCE_DECISION": ("HAR-005", "EVIDENCE_ACCEPTANCE"),
    "APPROVE_ASSESSMENT_PLAN": ("HAR-007", "ASSESSMENT_PLAN"),
    "CONFIRM_APPLICABLE": ("HAR-008", "APPLICABILITY_DECISION"),
    "RECORD_UNDETERMINED_APPLICABILITY": ("HAR-009", "APPLICABILITY_DECISION"),
    "RECORD_EVIDENCE_CONTENT_REVIEW": ("HAR-010", "EVIDENCE_CONTENT_REVIEW"),
}
_SETS = {
    AUTH: {"approvals": "principal_id", "approvals.basis_refs": None},
    APPLICABILITY: {"basis_refs": None},
    TRACE: {
        "record_revisions": "record_revision_id",
        "record_revisions.dependency_revision_ids": None,
        "requirement_summaries": "requirement_ref",
        "requirement_summaries.expected_question_ids": None,
        "requirement_summaries.assessment_revision_ids": None,
        "requirement_summaries.missing_question_ids": None,
        "requirement_summaries.unresolved_question_ids": None,
    },
    FINAL: {"gate_results": "gate_id", "gate_results.basis_revision_ids": None},
    SNAPSHOT: {
        "principals": "principal_id", "role_assignments": "assignment_id",
        "revocations": "revocation_id", "independence_rules": "rule_id",
    },
}
_TIMESTAMPS = FormatChecker(formats=[])


@_TIMESTAMPS.checks("date-time", raises=ValueError)
def _valid_timestamp(value):
    if isinstance(value, str):
        datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
    return True


def _contract(contract):
    if contract not in CONTRACTS:
        raise WorkflowError("unknown_contract")
    return contract


@lru_cache(maxsize=len(CONTRACTS))
def _schema(contract):
    name = _contract(contract).split(".")[1]
    resource = files("agentic_assessment").joinpath("schemas", "workflow", f"{name}.schema.json")
    schema = parse_json(resource.read_bytes())
    Draft202012Validator.check_schema(schema)
    return schema


def load_schema(contract):
    """Load an allowlisted schema from the package, returning a detached copy."""
    return deepcopy(_schema(_contract(contract)))


def _validate_shape(contract, record, excluded=()):
    schema = _schema(_contract(contract))
    check_json(record)
    if excluded:
        schema = {
            **schema,
            "properties": {key: value for key, value in schema["properties"].items() if key not in excluded},
            "required": [key for key in schema["required"] if key not in excluded],
        }
    validator = Draft202012Validator(schema, format_checker=_TIMESTAMPS, registry=Registry())
    errors = sorted(validator.iter_errors(record), key=lambda error: (tuple(error.path), error.validator))
    if errors:
        error = errors[0]
        raise WorkflowError(f"schema_{error.validator}", error.path)


def validate_structure(contract, record):
    """Validate structure independently of local semantics and identity."""
    _validate_shape(contract, record)


def _unique(values, path):
    seen = set()
    for index, value in enumerate(values):
        if value in seen:
            raise WorkflowError("duplicate_key", (*path, index))
        seen.add(value)


def _collection_rules(contract, record, *, normalize=False):
    result = deepcopy(record) if normalize else record
    for location, key in _SETS.get(contract, {}).items():
        field, _, child = location.partition(".")
        collections = (
            ((row[child], (field, index, child)) for index, row in enumerate(result[field]))
            if child else [(result[field], (field,))]
        )
        for rows, path in collections:
            if key is None:
                _unique(rows, path)
                if normalize:
                    rows.sort()
            else:
                _unique((row[key] for row in rows), path)
                if normalize:
                    rows.sort(key=lambda row: row[key])
    return result


def _normalized_record(contract, record, *, excluded=()):
    """Return a validated, detached record or exact projection with sorted sets."""
    _validate_shape(contract, record, excluded)
    result = _collection_rules(contract, record, normalize=True)
    _validate_semantics(contract, result)
    return result


def _require(condition, code, *path):
    if not condition:
        raise WorkflowError(code, path)


def _lineage(record, current, predecessor):
    prior = record[predecessor]
    _require((record["revision"] == 1) == (prior is None), "revision_predecessor", predecessor)
    _require(prior is None or prior != record.get(current), "self_predecessor", predecessor)


def _interval(start, end, path):
    _require(end is None or start < end, "invalid_interval", *path)


def _authorization(record):
    action = record["action"]
    _require(_RULES[action] == (record["approval_rule_id"], record["subject_type"]),
             "action_rule_subject", "action")
    approvals = record["approvals"]
    _unique((row["role_assignment_id"] for row in approvals), ("approvals",))
    _interval(record["issued_at"], record["valid_until"], ("valid_until",))
    _require(record["authorization_record_id"] != record["supersedes_authorization_id"],
             "self_predecessor", "supersedes_authorization_id")
    originator = record["originator_principal_id"]
    plan = record["subject_type"] == "ASSESSMENT_PLAN"
    _require(not plan or originator is not None, "missing_originator", "originator_principal_id")
    for index, row in enumerate(approvals):
        _require(row["approved_at"] <= record["issued_at"], "approval_after_issue", "approvals", index, "approved_at")
        _require(not plan or row["principal_id"] != originator, "plan_self_approval", "approvals", index, "principal_id")


def validate_dependencies(graph):
    """Reject cycles among supplied graph nodes. External IDs stay unresolved."""
    sorter = TopologicalSorter({
        node: [dependency for dependency in dependencies if dependency in graph]
        for node, dependencies in graph.items()
    })
    try:
        tuple(sorter.static_order())
    except CycleError as error:
        raise WorkflowError("dependency_cycle") from error


def _record_graph(rows):
    indexed = {row["record_revision_id"]: row for row in rows}
    successors = defaultdict(set)
    for index, row in enumerate(rows):
        identity = row["record_type"], row["logical_record_id"]
        rid = row["record_revision_id"]
        prior = row["supersedes_record_revision_id"]
        dependencies = row["dependency_revision_ids"]
        _require(rid not in dependencies, "self_dependency", "record_revisions", index)
        if prior is not None:
            _require(prior in dependencies, "predecessor_dependency", "record_revisions", index)
            _require(prior not in successors[identity], "revision_fork", "record_revisions", index)
            successors[identity].add(prior)
            if prior in indexed:
                parent = indexed[prior]
                _require(identity == (parent["record_type"], parent["logical_record_id"]),
                         "predecessor_identity", "record_revisions", index)
    validate_dependencies({rid: row["dependency_revision_ids"] for rid, row in indexed.items()})


def _trace(record):
    previous_time = ""
    entries = record["entries"]
    _unique((row["entry_id"] for row in entries), ("entries",))
    for index, entry in enumerate(entries):
        path = ("entries", index)
        _require(entry["sequence"] == index + 1, "entry_sequence", *path, "sequence")
        _require(entry["occurred_at"] >= previous_time, "entry_time", *path, "occurred_at")
        previous_time = entry["occurred_at"]
        if entry["status"] in {"BLOCKED", "FAILED"}:
            _require(entry["reason_code"] is not None, "missing_reason", *path, "reason_code")
    _record_graph(record["record_revisions"])
    for index, summary in enumerate(record["requirement_summaries"]):
        expected = set(summary["expected_question_ids"])
        missing = set(summary["missing_question_ids"])
        unresolved = set(summary["unresolved_question_ids"])
        _require(missing | unresolved <= expected and not missing & unresolved,
                 "question_sets", "requirement_summaries", index)
        if summary["outcome"] in {"SUPPORTED", "NOT_APPLICABLE"}:
            _require(not missing and not unresolved, "summary_outcome", "requirement_summaries", index)


def _finalization(record):
    mandatory, assessed, applicable, na, unresolved, unsupported = (
        record[f"{kind}_question_count"]
        for kind in ("mandatory", "assessed", "applicable", "not_applicable", "unresolved", "unsupported")
    )
    required, disposed = record["required_finding_count"], record["disposed_finding_count"]
    _require(assessed <= mandatory and applicable + na <= mandatory and na <= assessed
             and unsupported <= min(applicable, assessed) and unresolved <= mandatory
             and disposed <= required, "inconsistent_counts")
    for index, gate in enumerate(record["gate_results"]):
        passed = gate["status"] == "PASS"
        _require(passed == (gate["reason_code"] is None), "gate_reason", "gate_results", index)
        _require(not passed or gate["basis_revision_ids"], "gate_basis", "gate_results", index)
    passed = all(gate["status"] == "PASS" for gate in record["gate_results"])
    _require(passed == (record["eligibility"] == "ELIGIBLE"), "gate_eligibility", "eligibility")
    if passed:
        _require(applicable > 0 and assessed == mandatory == applicable + na
                 and unresolved == 0 and disposed == required, "eligible_counts", "eligibility")


def _snapshot(record):
    _lineage(record, "authority_snapshot_id", "supersedes_snapshot_id")
    start, end = record["effective_from"], record["effective_until"]
    _require(record["issued_at"] <= start, "snapshot_issue_time", "issued_at")
    _interval(start, end, ("effective_until",))
    principals = record["principals"]
    _unique((row["external_identity_ref"] for row in principals), ("principals",))
    principal_ids = {row["principal_id"] for row in principals}
    assignments = record["role_assignments"]
    _unique((tuple(row[key] for key in ("principal_id", "role", "scope_type", "scope_id", "effective_from"))
             for row in assignments), ("role_assignments",))
    for index, row in enumerate(assignments):
        path = ("role_assignments", index)
        _require(row["principal_id"] in principal_ids, "assignment_principal", *path, "principal_id")
        row_start, row_end = row["effective_from"], row["effective_until"]
        _interval(row_start, row_end, (*path, "effective_until"))
        _require(row_start >= start and (end is None or (row_end is not None and row_end <= end)),
                 "assignment_interval", *path)
    _unique((row["action"] for row in record["independence_rules"]), ("independence_rules",))


def _validate_semantics(contract, record):
    if contract == PLAN:
        _lineage(record, "plan_revision_id", "supersedes_plan_revision_id")
    elif contract == AUTH:
        _authorization(record)
    elif contract == APPLICABILITY:
        _lineage(record, "decision_revision_id", "supersedes_revision_id")
    elif contract == TRACE:
        _trace(record)
    elif contract == FINAL:
        _finalization(record)
    elif contract == SNAPSHOT:
        _snapshot(record)


def validate_local(contract, record):
    """Validate structure and local semantics. Verify derived identities explicitly."""
    validate_structure(contract, record)
    _collection_rules(contract, record)
    _validate_semantics(contract, record)
