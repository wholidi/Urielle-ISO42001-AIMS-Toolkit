"""Apply externally authorized conditional applicability over an exact head."""

from dataclasses import dataclass

from .authorization_gateway import SubjectBinding
from .canonicalization import WorkflowError
from .records import projection_digest, verify_identities
from .validation import APPLICABILITY

_ACTIONS = {
    "APPLICABLE": "CONFIRM_APPLICABLE",
    "NOT_APPLICABLE": "CONFIRM_NOT_APPLICABLE",
    "UNDETERMINED": "RECORD_UNDETERMINED_APPLICABILITY",
}


@dataclass(frozen=True)
class Applicability:
    active: bool
    outcome: str | None = None
    reason: str | None = None
    decision: dict | None = None


def _linear_history(records):
    ordered = sorted(records, key=lambda row: row["revision"])
    logical = ordered[0]["decision_id"]
    predecessor = None
    revisions = set()
    for number, row in enumerate(ordered, 1):
        revision = row["decision_revision_id"]
        if (row["decision_id"] != logical or row["revision"] != number
                or row["supersedes_revision_id"] != predecessor or revision in revisions):
            raise WorkflowError("nonlinear_applicability_history")
        revisions.add(revision)
        predecessor = revision
    return ordered


def resolve_applicability(*, question, plan, records, expected_head, authorize):
    """Verify ordered lineage and the current human decision; retain stale history."""
    if question.condition_id is None:
        if records or expected_head is not None:
            raise WorkflowError("unconditional_applicability_decision")
        return Applicability(True)
    if not records:
        return Applicability(False, "UNRESOLVED", "applicability_missing")

    for row in records:
        verify_identities(APPLICABILITY, row)
        if (row["assessment_id"], row["requirement_ref"], row["question_id"]) != (
            plan["assessment_id"], question.requirement_ref, question.question_id,
        ):
            raise WorkflowError("applicability_identity_mismatch")
    head = _linear_history(records)[-1]
    bound_fields = (
        "question_bank_digest", "configuration_digest", "context_revision_id", "context_digest",
    )
    if (head["decision_revision_id"] != expected_head
            or head["approved_plan_revision_id"] != plan["plan_revision_id"]
            or any(head[key] != plan[key] for key in bound_fields)
            or (head["condition_id"], head["condition_digest"]) != (question.condition_id, question.condition_digest)):
        return Applicability(False, "UNRESOLVED", "applicability_stale")
    if head["decided_at"] < plan["approved_at"]:
        raise WorkflowError("applicability_before_plan_approval")
    value = head["decision"]
    authorize(
        head["authorization_record_id"],
        SubjectBinding(_ACTIONS[value], head["assessment_id"], "APPLICABILITY_DECISION",
                       head["decision_id"], head["decision_revision_id"], projection_digest("DP03", head)),
        actor=head["human_decision_maker_id"], at=head["decided_at"], rationale=head["rationale"],
        basis_refs=head["basis_refs"],
    )
    if value == "UNDETERMINED":
        return Applicability(False, "UNRESOLVED", "applicability_undetermined", head)
    if value == "NOT_APPLICABLE":
        return Applicability(False, "NOT_APPLICABLE", "applicability_not_applicable", head)
    return Applicability(True, decision=head)


def aggregate_outcomes(expected, atomic):
    """Check exact configured coverage and apply the approved precedence."""
    if not expected or len(expected) != len(set(expected)):
        raise WorkflowError("invalid_mandatory_coverage")
    index = {}
    for record in atomic:
        question = record["question_id"]
        if question in index or question not in expected:
            raise WorkflowError("atomic_coverage_mismatch")
        outcome = record["outcome"]
        if outcome not in {"SUPPORTED", "UNSUPPORTED", "UNRESOLVED", "NOT_APPLICABLE"}:
            raise WorkflowError("invalid_atomic_outcome")
        index[question] = outcome
    values = set(index.values())
    if "UNSUPPORTED" in values:
        return "UNSUPPORTED"
    if len(index) != len(expected) or "UNRESOLVED" in values:
        return "UNRESOLVED"
    return "NOT_APPLICABLE" if values == {"NOT_APPLICABLE"} else "SUPPORTED"
