"""ADR-0006 applicability, lineage and mandatory coverage objectives."""

from dataclasses import replace

import pytest

from agentic_assessment.generic_workflow.applicability import aggregate_outcomes, resolve_applicability
from agentic_assessment.generic_workflow.canonicalization import WorkflowError
from agentic_assessment.generic_workflow.provider import Question
from agentic_assessment.generic_workflow.records import projection_digest, subject_revision
from test_generic_workflow_revision import complete_records


def revision(record, **changes):
    values = record | changes
    result = {key: value for key, value in values.items()
              if key not in ("decision_revision_id", "authorization_record_id")}
    result["decision_revision_id"] = subject_revision("DP03", result)
    result["authorization_record_id"] = values["authorization_record_id"]
    return result


@pytest.fixture
def conditional():
    known = complete_records()
    row = known["APPLICABILITY_DECISION_RECORD"]
    plan = known["PLAN_APPROVAL_BINDING"]
    plan["plan_revision_id"] = row["approved_plan_revision_id"]
    question = Question(row["question_id"], row["requirement_ref"], ("EVD-01",),
                        row["condition_id"], row["condition_digest"])
    return question, plan, row


def apply(case, *, records=None, head=True, verifier=None):
    question, plan, row = case

    def authorize(identifier, subject, **expected):
        assert identifier == row["authorization_record_id"]
        assert subject.revision_id == row["decision_revision_id"]
        assert subject.digest == projection_digest("DP03", row)
        assert expected == dict(actor=row["human_decision_maker_id"], at=row["decided_at"],
                                rationale=row["rationale"], basis_refs=row["basis_refs"])

    return resolve_applicability(
        question=question, plan=plan, records=[row] if records is None else records,
        expected_head=row["decision_revision_id"] if head is True else head, authorize=verifier or authorize,
    )


@pytest.mark.parametrize("value,active,outcome", [
    ("APPLICABLE", True, None), ("NOT_APPLICABLE", False, "NOT_APPLICABLE"),
    ("UNDETERMINED", False, "UNRESOLVED"),
])
def test_conditional_decision_authority_and_basis(conditional, value, active, outcome):
    question, plan, row = conditional
    row = revision(row, decision=value)
    result = apply((question, plan, row))
    assert (result.active, result.outcome, result.decision) == (active, outcome, row)


def test_absent_or_unverified_head_never_activates(conditional):
    assert apply(conditional, records=[]).outcome == "UNRESOLVED"
    assert apply(conditional, head=None).reason == "applicability_stale"
    assert apply(conditional, head="OTHER").reason == "applicability_stale"


def test_unconditional_question_cannot_be_excluded(conditional):
    question, plan, row = conditional
    question = replace(question, condition_id=None, condition_digest=None)
    assert apply((question, plan, row), head=None, records=[]).active
    with pytest.raises(WorkflowError, match="unconditional"):
        apply((question, plan, row))


@pytest.mark.parametrize("field,value", [
    ("approved_plan_revision_id", "OLD"), ("context_revision_id", "OLD"),
    ("question_bank_digest", "b" * 64), ("configuration_digest", "b" * 64),
    ("context_digest", "b" * 64), ("condition_id", "OLD"), ("condition_digest", "b" * 64),
])
def test_scope_and_condition_staleness(conditional, field, value):
    question, plan, row = conditional
    assert apply((question, plan, revision(row, **{field: value}))).outcome == "UNRESOLVED"


@pytest.mark.parametrize("field,value", [
    ("assessment_id", "ASM-OTHER"), ("requirement_ref", "5.3"), ("question_id", "Q-OTHER"),
])
def test_cross_scope_rejected(conditional, field, value):
    question, plan, row = conditional
    with pytest.raises(WorkflowError, match="applicability_identity_mismatch"):
        apply((question, plan, revision(row, **{field: value})))


def test_linear_supersession_without_favorable_fallback(conditional):
    question, plan, first = conditional
    second = revision(first, revision=2, supersedes_revision_id=first["decision_revision_id"],
                      decision="UNDETERMINED")
    assert apply((question, plan, second), records=[second, first]).outcome == "UNRESOLVED"
    called = []
    newest = revision(second, revision=3, supersedes_revision_id=second["decision_revision_id"],
                      decision="APPLICABLE", context_revision_id="WRONG")
    assert apply((question, plan, newest), records=[first, newest, second],
                 verifier=lambda *a, **kw: called.append(a)).reason == "applicability_stale"
    assert called == []
    fork = revision(second, decision="APPLICABLE")
    for invalid in ([first, second, fork], [first, first], [second], [first, newest]):
        with pytest.raises(WorkflowError, match="nonlinear"):
            apply((question, plan, second), records=invalid)


def test_unauthorized_and_altered_revisions_fail_closed(conditional):
    question, plan, row = conditional

    def denied(*args, **kwargs):
        raise WorkflowError("human_denied")

    with pytest.raises(WorkflowError, match="human_denied"):
        apply(conditional, verifier=denied)
    with pytest.raises(WorkflowError, match="revision_mismatch"):
        apply((question, plan, dict(row, rationale="Unbound change")))
    with pytest.raises(WorkflowError):
        apply((question, plan, dict(row, basis_refs=[])))


@pytest.mark.parametrize("outcomes,wanted", [
    (["NOT_APPLICABLE", "NOT_APPLICABLE"], "NOT_APPLICABLE"),
    (["SUPPORTED", "NOT_APPLICABLE"], "SUPPORTED"),
    (["UNSUPPORTED", "UNRESOLVED"], "UNSUPPORTED"), (["UNSUPPORTED"], "UNSUPPORTED"),
    (["NOT_APPLICABLE", "UNRESOLVED"], "UNRESOLVED"), (["SUPPORTED"], "UNRESOLVED"), ([], "UNRESOLVED"),
])
def test_exact_coverage_precedence_and_order(outcomes, wanted):
    records = [dict(question_id=qid, outcome=outcome) for qid, outcome in zip(("A", "B"), outcomes)]
    assert aggregate_outcomes(("A", "B"), list(reversed(records))) == wanted
    with pytest.raises(WorkflowError, match="atomic_coverage"):
        aggregate_outcomes(("A", "B"), [dict(question_id="C", outcome="SUPPORTED")])
