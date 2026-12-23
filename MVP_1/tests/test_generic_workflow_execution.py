"""End-to-end demonstration and adverse Session B workflow checks."""

from dataclasses import replace
from importlib.resources import files

import pytest
import yaml

from agentic_assessment.generic_workflow.authorization_gateway import AuthorizationGateway, SubjectBinding, TrustedAuthorization
from agentic_assessment.generic_workflow.canonicalization import WorkflowError, canonical_bytes
from agentic_assessment.generic_workflow.clause05_provider import Clause05Provider
from agentic_assessment.generic_workflow.provider import ProviderRegistry, ProviderSpec, Question, build_mappings
from agentic_assessment.generic_workflow.records import projection_digest, raw_digest, subject_revision, verify_identities
from agentic_assessment.generic_workflow.validation import TRACE
from agentic_assessment.generic_workflow.workflow import (
    DraftRequest, DraftWorkflow, HumanDecision, Scope, TrustedApproval,
)
from agentic_assessment.shared_kernel.requirements import evaluate_requirement
from test_generic_workflow_authority import NOW, START, pin_snapshot
from test_generic_workflow_revision import complete_records

ASSESSMENT = "ASM-S34"
RULES = {
    "APPROVE_ASSESSMENT_PLAN": ("HAR-007", "ASSESSMENT_PLAN"),
    "CONFIRM_APPLICABLE": ("HAR-008", "APPLICABILITY_DECISION"),
    "CONFIRM_NOT_APPLICABLE": ("HAR-004", "APPLICABILITY_DECISION"),
    "RECORD_UNDETERMINED_APPLICABILITY": ("HAR-009", "APPLICABILITY_DECISION"),
    "RECORD_EVIDENCE_CONTENT_REVIEW": ("HAR-010", "EVIDENCE_CONTENT_REVIEW"),
    "APPROVE_EVIDENCE_DECISION": ("HAR-005", "EVIDENCE_ACCEPTANCE"),
    "ACCEPT_ASSESSMENT_FINDING": ("HAR-001", "FINDING_DISPOSITION"),
}
D = "a" * 64
S34_PIN = "a0a0916827924000f1a5612bad1d1752f29b07fb75137a3a91ee5a5f52ff5c44"


class ToyProvider:
    spec = ProviderSpec("SYNTHETIC", "PACK-1", D, "b" * 64, (
        Question("Q-TST-001", "9.1", ("EVD-TST",)),
        Question("Q-TST-002", "9.1", ("EVD-TST",)),
    ))

    def evaluate(self, **inputs):
        return evaluate_requirement(requirement_ref="9.1", **inputs)


class Demonstration:
    def __init__(self, provider, evidence_root, policy=None):
        self.provider, self.root = provider, evidence_root
        self.trusted = {}
        original = files("governance").joinpath("generic_workflow_policy_s34.yaml").read_bytes()
        data = original if policy is None else yaml.safe_dump(policy).encode()
        self.settings = dict(policy_profile="S34", expected_policy_digest=S34_PIN if policy is None else raw_digest(data),
                             policy_bytes=data)
        self.gate = AuthorizationGateway(**self.settings, trust_context=lambda: None)
        spec = provider.spec
        self.registry = ProviderRegistry([(provider, spec.digest)])
        self.snapshot = complete_records()["AUTHORITY_SNAPSHOT"]
        people = (
            ("HUM-OWNER", "AIMS_OWNER"), ("HUM-REVIEW", "EVIDENCE_OWNER"),
            ("HUM-ACCEPT", "EVIDENCE_OWNER"), ("HUM-FINDING", "INDEPENDENT_REVIEWER"),
        )
        for actor, role in people:
            self.snapshot["principals"].append(dict(
                principal_id=actor, principal_type="HUMAN", external_identity_ref=f"DEMO-{actor}", status="ACTIVE",
            ))
            self.snapshot["role_assignments"].append(dict(
                assignment_id=f"ASSIGN-{actor}", principal_id=actor, role=role, scope_type="ASSESSMENT",
                scope_id=ASSESSMENT, effective_from=START, effective_until=None,
            ))
        for idx, action in enumerate(RULES):
            self.snapshot["independence_rules"].append(dict(
                rule_id=f"RULE-{idx}", action=action, distinct_from_originator=True,
                distinct_from_content_reviewer=action == "APPROVE_EVIDENCE_DECISION",
                distinct_from_evidence_acceptor=False, distinct_approvers_required=True,
            ))
        self.pin = pin_snapshot(self.snapshot)
        plan = dict(
            schema_version="1.0.0", assessment_id=ASSESSMENT, revision=1, provider_id=spec.provider_id,
            provider_revision=spec.revision, question_bank_digest=spec.question_bank_digest,
            configuration_digest=spec.configuration_digest, context_revision_id="CONTEXT-DEMO", context_digest=D,
            mandatory_coverage_digest=spec.coverage_digest, supersedes_plan_revision_id=None,
        )
        plan.update(plan_digest=projection_digest("DP02", plan), plan_revision_id=subject_revision("DP02", plan),
                    authorization_record_id="AUTH-PLAN", approved_at=START)
        self.scope = Scope(ASSESSMENT, spec.provider_id, spec.revision, plan["plan_revision_id"],
                           plan["context_revision_id"], plan["context_digest"])
        self.req = DraftRequest("RUN-DEMO", plan)
        self.authorize("AUTH-PLAN", "APPROVE_ASSESSMENT_PLAN", ASSESSMENT, plan["plan_revision_id"],
                       plan["plan_digest"], "HUM-OWNER")

    def workflow(self):
        return DraftWorkflow(gateway=self.gate, registry=self.registry, scope=self.scope,
                             resolve_approval=self.trusted.get, evidence_root=self.root)

    def authorize(self, identifier, action, target, revision, digest, actor, *, operation=None,
                  decision="APPROVED", reviewer=None):
        rule, kind = RULES[action]
        subject = SubjectBinding(action, ASSESSMENT, kind, target, revision, digest)
        record = dict(
            schema_version="1.0.0", authorization_record_id=identifier,
            authority_snapshot_id=self.snapshot["authority_snapshot_id"], assessment_id=ASSESSMENT, action=action,
            approval_rule_id=rule, subject_type=kind, subject_id=target, subject_revision_id=revision,
            subject_digest=digest, decision=decision, originator_principal_id="HUM-ORIGINATOR",
            approvals=[dict(principal_id=actor, role_assignment_id=f"ASSIGN-{actor}", approved_at=START,
                            rationale="Synthetic decision", basis_refs=["DEMO-BASIS"])],
            issued_at=START, valid_until=None, source_record_ref="synthetic", supersedes_authorization_id=None,
        )
        context = TrustedAuthorization(
            NOW, canonical_bytes(self.snapshot), self.pin, subject, identifier,
            projection_digest("DP10", record, record_type="HUMAN_AUTHORIZATION_RECORD"),
            "HUM-ORIGINATOR", content_reviewer_id=reviewer,
        )
        gate = AuthorizationGateway(**self.settings, trust_context=lambda: context)
        self.trusted[identifier] = TrustedApproval(gate, subject, operation)
        self.req.authorizations[identifier] = canonical_bytes(record)
        return subject

    def applicability(self, value):
        q = next(q for q in self.provider.spec.questions if q.condition_id)
        row = dict(
            schema_version="1.0.0", decision_id="DEC-EXTERNAL", revision=1, assessment_id=ASSESSMENT,
            approved_plan_revision_id=self.scope.plan_revision_id, requirement_ref=q.requirement_ref,
            question_id=q.question_id, question_bank_digest=self.provider.spec.question_bank_digest,
            configuration_digest=self.provider.spec.configuration_digest, context_revision_id=self.scope.context_revision_id,
            context_digest=self.scope.context_digest, condition_id=q.condition_id, condition_digest=q.condition_digest,
            decision=value, human_decision_maker_id="HUM-OWNER", decided_at=START,
            rationale="Synthetic decision", basis_refs=["DEMO-BASIS"], supersedes_revision_id=None,
        )
        row.update(decision_revision_id=subject_revision("DP03", row), authorization_record_id="AUTH-APP")
        action = {"NOT_APPLICABLE": "CONFIRM_NOT_APPLICABLE", "APPLICABLE": "CONFIRM_APPLICABLE",
                  "UNDETERMINED": "RECORD_UNDETERMINED_APPLICABILITY"}[value]
        self.authorize("AUTH-APP", action, row["decision_id"], row["decision_revision_id"],
                       projection_digest("DP03", row), "HUM-OWNER")
        self.req.applicability = (row,)
        self.scope = replace(self.scope, applicability_heads=((q.question_id, row["decision_revision_id"]),))

    def operation(self, identifier, action, target, outcome, actor, payload, *, reviewer=None):
        intent = HumanDecision(identifier, outcome, actor, START, "Synthetic decision", ("DEMO-BASIS",))
        operation = canonical_bytes(dict(
            action=action, assessment_id=ASSESSMENT, plan_revision_id=self.scope.plan_revision_id,
            target_id=target, outcome=outcome, actor=actor, at=START, rationale="Synthetic decision",
            basis_refs=["DEMO-BASIS"], payload=payload, replacement=None,
        ))
        # Synthetic external custody selects the revision; the workflow never synthesizes this binding.
        binding = self.authorize(identifier, action, target, f"EXTERNAL-{identifier}", raw_digest(operation), actor,
                                 operation=operation, reviewer=reviewer)
        return intent, binding

    def evidence(self, questions, *, reject=None, review_only=False):
        items = {}
        for q in questions:
            for mapping in build_mappings(ASSESSMENT, q, NOW, active=True):
                mid, eid = mapping["mapping_id"], mapping["evidence_id"]
                data = f"Synthetic evidence: {eid}\n".encode()
                path = f"{eid}.txt"
                (self.root / path).write_bytes(data)
                sha = raw_digest(data)
                items[eid] = dict(evidence_id=eid, path=path, media_type="text/plain", declared_sha256=sha)
                payload = dict(question_id=q.question_id, requirement_ref=q.requirement_ref, evidence_id=eid, sha256=sha)
                review, binding = self.operation(f"REVIEW-{mid}", "RECORD_EVIDENCE_CONTENT_REVIEW",
                                                 mid, "REVIEWED", "HUM-REVIEW", payload)
                self.req.reviews[mid] = review
                if not review_only:
                    acceptance, _ = self.operation(f"ACCEPT-{mid}", "APPROVE_EVIDENCE_DECISION", mid,
                        "REJECTED" if q.question_id == reject else "ACCEPTED", "HUM-ACCEPT",
                        {**payload, "review_revision_id": binding.revision_id,
                         "review_authorization_id": review.authorization_id, "reviewer": review.actor},
                        reviewer=review.actor)
                    self.req.acceptances[mid] = acceptance
        self.req.manifest = dict(schema_version="2.0.0", assessment_id=ASSESSMENT, evidence_items=list(items.values()))


def test_governed_clause05_complete_draft_with_disposition(tmp_path):
    provider = Clause05Provider()
    demo = Demonstration(provider, tmp_path)
    demo.applicability("NOT_APPLICABLE")
    demo.evidence([q for q in provider.spec.questions if q.condition_id is None], reject="Q-C05-5.1-001")
    engine = demo.workflow()
    first = engine.run(demo.req, now=NOW)
    assert first.state == "COMPLETED", first
    assert first.report["requirements"] == {"5.1": "UNSUPPORTED", "5.2": "SUPPORTED", "5.3": "SUPPORTED"}
    assert len(first.report["atomic"]) == 21
    not_applicable, = [item for item in first.report["atomic"] if item["outcome"] == "NOT_APPLICABLE"]
    assert not_applicable["accepted_evidence_acceptance_ids"] == []
    assert first.report["applicability"][not_applicable["question_id"]]["basis_refs"] == ["DEMO-BASIS"]
    finding, = first.report["findings"]
    finding_id = finding["finding_id"]
    intent, _ = demo.operation("AUTH-FINDING", "ACCEPT_ASSESSMENT_FINDING", finding_id,
        "ACCEPTED", "HUM-FINDING", dict(
            requirement_assessment_id=finding["requirement_assessment_id"], question_id=finding["question_id"],
            condition=finding["condition"], criteria=finding["criteria"], created_at=finding["created_at"],
            outcome="UNSUPPORTED",
        ))
    demo.req.dispositions[finding_id] = intent
    final = engine.run(demo.req, now=NOW)
    assert final.state == "COMPLETED", final
    assert final.report["report_state"]["status"] == "DRAFT"
    assert final.report["report_state"]["pending_finding_ids"] == []
    assert final.report["findings"][0]["disposition"] == "ACCEPTED"
    assert final.trace["execution_revision_id"] != first.trace["execution_revision_id"]
    assert final.report["acceptances"] and final.events
    verify_identities(TRACE, final.trace)
    assert all(entry["event_type"] not in {"OUTPUT_COMMITTED", "FINALIZATION_EVALUATED"} for entry in final.trace["entries"])
    assert engine.run(demo.req, now=NOW) == final


def test_second_provider_and_insufficient_evidence(tmp_path):
    demo = Demonstration(ToyProvider(), tmp_path)
    demo.evidence(demo.provider.spec.questions, review_only=True)
    result = demo.workflow().run(demo.req, now=NOW)
    assert result.state == "COMPLETED", result
    assert len(result.report["atomic"]) == 2 and result.report["requirements"] == {"9.1": "UNRESOLVED"}
    assert len(result.report["findings"]) == 2
    assert result.report["acceptances"] == ()
    demo.evidence(demo.provider.spec.questions)
    supported = demo.workflow().run(demo.req, now=NOW)
    assert supported.state == "COMPLETED" and supported.report["requirements"] == {"9.1": "SUPPORTED"}


@pytest.mark.parametrize("mutation,reason", [
    ("plan", "approved_plan_scope_mismatch"),
    ("review_payload", "operational_subject_mismatch"),
    ("file_hash", "review_requires_verified_evidence"),
    ("no_review", "acceptance_requires_content_review"),
    ("same_reviewer", "acceptance_independence_or_time"),
])
def test_fail_closed_before_credit(tmp_path, mutation, reason):
    demo = Demonstration(ToyProvider(), tmp_path)
    demo.evidence(demo.provider.spec.questions)
    mid = sorted(demo.req.reviews)[0]
    if mutation == "plan":
        plan = {key: value for key, value in demo.req.plan.items() if key not in
                ("plan_revision_id", "plan_digest", "authorization_record_id", "approved_at")}
        plan["context_digest"] = "b" * 64
        demo.req.plan = plan | dict(plan_digest=projection_digest("DP02", plan), plan_revision_id=subject_revision("DP02", plan),
                                    authorization_record_id="AUTH-PLAN", approved_at=START)
    elif mutation == "review_payload":
        demo.req.reviews[mid] = replace(demo.req.reviews[mid], rationale="Substituted")
    elif mutation == "file_hash":
        (tmp_path / "EVD-TST.txt").write_text("Different content")
    elif mutation == "no_review":
        del demo.req.reviews[mid]
    else:
        demo.req.acceptances[mid] = replace(demo.req.acceptances[mid], actor="HUM-REVIEW")
    result = demo.workflow().run(demo.req, now=NOW)
    assert (result.state, result.reason, result.report) == ("VALIDATION_FAILED", reason, None)


def test_checkpoint_and_terminal_states(tmp_path):
    demo = Demonstration(ToyProvider(), tmp_path)
    engine = demo.workflow()
    proof = demo.req.authorizations.pop("AUTH-PLAN")
    waiting = engine.run(demo.req, now=NOW)
    assert waiting.state == "WAITING_FOR_HUMAN"
    demo.req.authorizations["AUTH-PLAN"] = proof
    for pause, state in [(0, "CREATED"), (3, "RUNNING")]:
        checkpoint = engine.run(replace(demo.req, pause_after=pause), now=NOW)
        assert checkpoint.state == state
        assert engine.resume(demo.req, now=NOW, checkpoint=checkpoint.trace,
                             expected_checkpoint_digest=checkpoint.trace["trace_digest"]).state == "COMPLETED"
    result = engine.resume(demo.req, now=NOW, checkpoint=waiting.trace,
                           expected_checkpoint_digest=waiting.trace["trace_digest"])
    assert result.state == "COMPLETED"
    assert result.trace["execution_revision_id"] != waiting.trace["execution_revision_id"]
    with pytest.raises(WorkflowError, match="terminal_checkpoint"):
        engine.resume(demo.req, now=NOW, checkpoint=result.trace, expected_checkpoint_digest=result.trace["trace_digest"])
    with pytest.raises(WorkflowError, match="untrusted_checkpoint"):
        engine.resume(demo.req, now=NOW, checkpoint=waiting.trace, expected_checkpoint_digest="b" * 64)
    with pytest.raises(WorkflowError, match="checkpoint_scope_mismatch"):
        engine.resume(replace(demo.req, run_id="OTHER"), now=NOW, checkpoint=waiting.trace,
                      expected_checkpoint_digest=waiting.trace["trace_digest"])


def test_explicit_policy_selection_denial_and_failed_state(tmp_path):
    data = files("governance").joinpath("generic_workflow_policy_s34.yaml").read_bytes()
    pin = raw_digest(data.replace(b"\r\n", b"\n"))
    with pytest.raises(WorkflowError, match="invalid_policy_identity"):
        AuthorizationGateway(expected_policy_digest=pin, trust_context=lambda: None, policy_bytes=data)
    policy = yaml.safe_load(data)
    policy["permissions"][-1]["denied_actions"].append("SELECT_PROVIDER")
    blocked = Demonstration(ToyProvider(), tmp_path, policy)
    result = blocked.workflow().run(blocked.req, now=NOW)
    assert (result.state, result.reason) == ("BLOCKED", "explicit_deny")
    assert result.trace["provider_snapshot_digest"] is None

    demo = Demonstration(ToyProvider(), tmp_path)
    engine = demo.workflow()

    def unavailable(_):
        raise OSError("Synthetic authority outage")

    engine._resolve_approval = unavailable
    assert engine.run(demo.req, now=NOW).state == "FAILED"

def test_applicable_activation_and_partial_all_of(tmp_path):
    demo = Demonstration(Clause05Provider(), tmp_path)
    demo.applicability("APPLICABLE")
    mandatory = next(q for q in demo.provider.spec.questions if q.question_id == "Q-C05-5.1-001")
    demo.evidence([replace(mandatory, evidence_ids=mandatory.evidence_ids[:1])])
    result = demo.workflow().run(demo.req, now=NOW)
    assert result.state == "COMPLETED"
    assessments = {row["question_id"]: row for row in result.report["atomic"]}
    assert assessments[mandatory.question_id]["outcome"] == "UNRESOLVED"
    assert not assessments[mandatory.question_id]["accepted_evidence_acceptance_ids"]
    external = [row for row in result.report["mappings"] if row["question_id"] == "Q-C05-5.2-006"]
    assert external and all(row["mapping_status"] == "IN_SCOPE" for row in external)
    assert assessments["Q-C05-5.2-006"]["outcome"] == "UNRESOLVED"


@pytest.mark.parametrize("mode", ["denied", "stale_subject", "wrong_human", "unsafe_path", "untrusted_policy"])
def test_candidate_gateway_and_integrity_negative_cases(tmp_path, mode):
    demo = Demonstration(ToyProvider(), tmp_path)
    if mode == "denied":
        plan = demo.req.plan
        demo.authorize("AUTH-PLAN", "APPROVE_ASSESSMENT_PLAN", ASSESSMENT, plan["plan_revision_id"],
                       plan["plan_digest"], "HUM-OWNER", decision="DENIED")
        result = demo.workflow().run(demo.req, now=NOW)
        assert (result.state, result.reason) == ("BLOCKED", "human_denied")
    elif mode == "stale_subject":
        trusted = demo.trusted["AUTH-PLAN"]
        demo.trusted["AUTH-PLAN"] = replace(trusted, subject=replace(trusted.subject, revision_id="STALE"))
        result = demo.workflow().run(demo.req, now=NOW)
        assert result.reason == "trusted_subject_mismatch"
    elif mode == "wrong_human":
        demo.evidence(demo.provider.spec.questions, review_only=True)
        key = min(demo.req.reviews)
        demo.req.reviews[key] = replace(demo.req.reviews[key], actor="HUM-FORGED")
        assert demo.workflow().run(demo.req, now=NOW).reason == "operational_subject_mismatch"
    elif mode == "unsafe_path":
        demo.evidence(demo.provider.spec.questions, review_only=True)
        demo.req.manifest["evidence_items"][0]["path"] = "../outside.txt"
        result = demo.workflow().run(demo.req, now=NOW)
        assert result.state == "VALIDATION_FAILED" and result.report is None
    else:
        data = files("governance").joinpath("generic_workflow_policy_s34.yaml").read_bytes()
        with pytest.raises(WorkflowError, match="untrusted_policy"):
            AuthorizationGateway(expected_policy_digest=S34_PIN, trust_context=lambda: None,
                                 policy_profile="S34", policy_bytes=data + b"# substituted")
