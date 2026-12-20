"""NCS-01 digest projections and revision identity for workflow records."""

from hashlib import sha256
import re

from .canonicalization import PROFILE, WorkflowError, canonical_bytes
from .validation import (
    APPLICABILITY, AUTH, FINAL, PLAN, SNAPSHOT, TRACE, _normalized_record,
    validate_dependencies, validate_local,
)

_TYPES = {contract.split(".")[1].upper(): contract for contract in (PLAN, AUTH, APPLICABILITY, SNAPSHOT, TRACE, FINAL)}
_SUBJECTS = {
    "DP02": ("ASSESSMENT_PLAN", "assessment_id",
             ("provider_revision", "context_revision_id", "supersedes_plan_revision_id")),
    "DP03": ("APPLICABILITY_DECISION", "decision_id",
             ("approved_plan_revision_id", "context_revision_id", "supersedes_revision_id")),
}
_PROJECTIONS = {
    "DP02": (PLAN, "PLAN_APPROVAL_SUBJECT", ("plan_revision_id", "plan_digest", "authorization_record_id", "approved_at")),
    "DP03": (APPLICABILITY, "APPLICABILITY_SUBJECT", ("decision_revision_id", "authorization_record_id")),
    "DP04": (SNAPSHOT, "AUTHORITY_SNAPSHOT", ("snapshot_digest",)),
    "DP05": (TRACE, "WORKFLOW_TRACE", ("trace_digest",)),
}
_CONTENT_EXCLUSIONS = {
    PLAN: ("plan_revision_id",), APPLICABILITY: ("decision_revision_id",),
    SNAPSHOT: ("snapshot_digest",), TRACE: ("trace_digest",),
}
_COMPANIONS = {
    PLAN: ("assessment_id", ("plan_revision_id", "authorization_record_id")),
    AUTH: ("authorization_record_id", ("subject_revision_id", "authority_snapshot_id", "supersedes_authorization_id")),
    APPLICABILITY: ("decision_id", ("decision_revision_id", "authorization_record_id")),
    SNAPSHOT: ("authority_registry_id", ("supersedes_snapshot_id",)),
    TRACE: ("trace_id", ("execution_revision_id", "approved_plan_revision_id", "authority_snapshot_id")),
    FINAL: ("finalization_record_id", ("execution_revision_id", "approved_plan_revision_id")),
}
_REVISION_DOMAIN = "WORKFLOW_RECORD_REVISION"
_ID = re.compile(r"[A-Za-z0-9_.:-]{1,160}")
_DIGEST = re.compile(r"[a-f0-9]{64}")


def _record_type(record_type):
    if type(record_type) is not str or record_type not in _TYPES:
        raise WorkflowError("unknown_record_type")
    return _TYPES[record_type]


def _project(contract, record, exclusions):
    if type(record) is dict and any(key in record for key in exclusions):
        validate_local(contract, record)
        record = {key: value for key, value in record.items() if key not in exclusions}
    return _normalized_record(contract, record, excluded=exclusions)


def projection_bytes(projection, record, *, record_type=None):
    """Encode exact framed bytes from a complete record or its exact projection."""
    if projection == "DP10":
        contract = _record_type(record_type)
        domain = "WORKFLOW_RECORD_CONTENT"
        payload = {
            "record_type": record_type,
            "record": _project(contract, record, _CONTENT_EXCLUSIONS.get(contract, ())),
        }
    elif projection in _PROJECTIONS and record_type is None:
        contract, domain, exclusions = _PROJECTIONS[projection]
        payload = _project(contract, record, exclusions)
    else:
        raise WorkflowError("unknown_projection")
    return canonical_bytes({"profile": PROFILE, "domain": domain, "payload": payload})


def projection_digest(projection, record, *, record_type=None):
    return sha256(projection_bytes(projection, record, record_type=record_type)).hexdigest()


def raw_digest(data):
    """DP08 hashes the supplied original bytes."""
    if type(data) is not bytes:
        raise WorkflowError("raw_bytes_required")
    return sha256(data).hexdigest()


def _token(value, pattern, path):
    if type(value) is not str or pattern.fullmatch(value) is None:
        raise WorkflowError("invalid_token", path)


def _dependencies(values):
    if type(values) is not list:
        raise WorkflowError("dependency_list_required")
    for index, value in enumerate(values):
        _token(value, _ID, ("dependencies", index))
    if len(set(values)) != len(values):
        raise WorkflowError("duplicate_dependency")
    return sorted(values)


def revision_bytes(record_type, logical_id, content_digest, dependencies):
    if record_type not in ("ASSESSMENT_PLAN", "APPLICABILITY_DECISION"):
        _record_type(record_type)
    _token(logical_id, _ID, ("logical_id",))
    _token(content_digest, _DIGEST, ("content_digest",))
    return canonical_bytes({
        "profile": PROFILE, "domain": _REVISION_DOMAIN, "record_type": record_type,
        "logical_id": logical_id, "content_digest": content_digest,
        "dependencies": _dependencies(dependencies),
    })


def revision_id(record_type, logical_id, content_digest, dependencies, *,
                expected_id=None, graph=None):
    """Compute an ID and check supplied metadata for self-links or cycles."""
    result = "REV-" + sha256(revision_bytes(record_type, logical_id, content_digest, dependencies)).hexdigest()
    if result in dependencies or (expected_id is not None and expected_id in dependencies):
        raise WorkflowError("self_dependency")
    if expected_id is not None and result != expected_id:
        raise WorkflowError("revision_mismatch")
    if graph is not None:
        supplied = {}
        for key, values in graph.items():
            _token(key, _ID, ("graph",))
            supplied[key] = _dependencies(values)
        if result in supplied and supplied[result] != sorted(dependencies):
            raise WorkflowError("dependency_membership")
        supplied[result] = dependencies
        validate_dependencies(supplied)
    return result


def _derived_revision(record_type, logical_id, digest, references, dependencies, graph):
    derived = sorted(set(references) - {None})
    if dependencies is not None and _dependencies(dependencies) != derived:
        raise WorkflowError("dependency_membership")
    return revision_id(record_type, logical_id, digest, derived, graph=graph)


def subject_revision(projection, record, *, dependencies=None, graph=None):
    if projection not in _SUBJECTS:
        raise WorkflowError("unknown_subject_projection")
    record_type, logical_key, keys = _SUBJECTS[projection]
    digest = projection_digest(projection, record)
    return _derived_revision(record_type, record[logical_key], digest,
                             (record[key] for key in keys), dependencies, graph)


def companion_revision(record_type, record, *, dependencies=None, graph=None):
    contract = _record_type(record_type)
    validate_local(contract, record)
    logical_key, keys = _COMPANIONS[contract]
    references = [record[key] for key in keys]
    if contract == TRACE:
        references.extend(row["record_revision_id"] for row in record["record_revisions"])
        for row in record["entries"]:
            references.extend((row["subject_revision_id"], row["authorization_record_id"]))
        for row in record["requirement_summaries"]:
            references.extend(row["assessment_revision_ids"])
        trace_graph = {
            row["record_revision_id"]: row["dependency_revision_ids"] for row in record["record_revisions"]
        }
        if graph is not None:
            for node, values in graph.items():
                if node in trace_graph and _dependencies(values) != sorted(trace_graph[node]):
                    raise WorkflowError("dependency_membership")
                trace_graph[node] = values
        graph = trace_graph
    elif contract == FINAL:
        for row in record["gate_results"]:
            references.extend(row["basis_revision_ids"])
    digest = projection_digest("DP10", record, record_type=record_type)
    return _derived_revision(record_type, record[logical_key], digest, references, dependencies, graph)


def verify_identities(contract, record, *, subject_digest=None):
    """Compare stored identities with derived values, using supplied DP03 evidence."""
    validate_local(contract, record)
    if contract == PLAN:
        if record["plan_digest"] != projection_digest("DP02", record):
            raise WorkflowError("digest_mismatch", ("plan_digest",))
        if record["plan_revision_id"] != subject_revision("DP02", record):
            raise WorkflowError("revision_mismatch", ("plan_revision_id",))
    elif contract == APPLICABILITY:
        if record["decision_revision_id"] != subject_revision("DP03", record):
            raise WorkflowError("revision_mismatch", ("decision_revision_id",))
        if subject_digest is not None and subject_digest != projection_digest("DP03", record):
            raise WorkflowError("digest_mismatch", ("subject_digest",))
    elif contract in (SNAPSHOT, TRACE):
        projection, field = ("DP04", "snapshot_digest") if contract == SNAPSHOT else ("DP05", "trace_digest")
        if record[field] != projection_digest(projection, record):
            raise WorkflowError("digest_mismatch", (field,))
    if subject_digest is not None and contract != APPLICABILITY:
        raise WorkflowError("unexpected_subject_digest")
