"""Deterministic Session B workflow producing a governed draft and WC04 trace."""

from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass, field

from agentic_assessment.shared_kernel.acceptance import record_acceptance
from agentic_assessment.shared_kernel.events import EventRecorder
from agentic_assessment.shared_kernel.findings import derive_findings
from agentic_assessment.shared_kernel.lifecycle import transition_lifecycle, verify_evidence_integrity
from agentic_assessment.shared_kernel.records import ReportState, RequirementAssessment
from agentic_assessment.shared_kernel.validation import SharedKernelError, canonical_identifier, require_contract

from .applicability import aggregate_outcomes, resolve_applicability
from .authority_intake import DEMONSTRATION, _is_digest, _is_id, _validate_time
from .authorization_gateway import AuthorizationGateway, SubjectBinding
from .canonicalization import WorkflowError, canonical_bytes, parse_json
from .provider import ProviderRegistry, build_mappings, descriptor_digest
from .records import companion_revision, projection_digest, verify_identities
from .validation import APPLICABILITY, AUTH, PLAN, TRACE

_COMPONENT = "generic_workflow.engine"
_RESOURCE = "DRAFT_ASSESSMENT"
_STAGES = (
    "VALIDATE_GOVERNANCE", "SELECT_PROVIDER", "VERIFY_APPROVED_PLAN", "RESOLVE_APPLICABILITY",
    "BUILD_EVIDENCE_MAPPINGS", "VERIFY_EVIDENCE_INTEGRITY", "RECORD_CONTENT_REVIEW",
    "RECORD_EVIDENCE_ACCEPTANCE", "ASSESS_QUESTIONS", "AGGREGATE_REQUIREMENTS",
    "DERIVE_DRAFT_FINDINGS", "RECORD_FINDING_DISPOSITION", "ASSEMBLE_DRAFT",
)
_EVENTS = frozenset({
    "INTEGRITY_CHECKED", "CONTENT_REVIEW_RECORDED", "EVIDENCE_ACCEPTANCE_RECORDED",
    "REQUIREMENT_ASSESSED", "FINDING_RECORDED", "REPORT_STATE_CHANGED",
})
_DISPOSITIONS = {
    "ACCEPTED": "ACCEPT_ASSESSMENT_FINDING",
    "MODIFIED": "MODIFY_ASSESSMENT_FINDING",
    "REJECTED": "REJECT_ASSESSMENT_FINDING",
}


@dataclass(frozen=True)
class Scope:
    """The integrator's independently established current assessment inputs."""

    assessment_id: str
    provider_id: str
    provider_revision: str
    plan_revision_id: str
    context_revision_id: str
    context_digest: str
    applicability_heads: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class HumanDecision:
    authorization_id: str
    decision: str
    actor: str
    at: str
    rationale: str
    basis_refs: tuple[str, ...]
    replacement: tuple[str, str] | None = None


@dataclass(frozen=True)
class TrustedApproval:
    """Independent custody of the current record and its exact operation payload.

    For review, acceptance and disposition, operation is the trusted canonical
    copy of the application payload. The external authority supplies subject
    revision and digest via its S2 gateway context. Session B verifies byte
    equality to the operation it will apply and preserves frozen v2 identities.
    """

    gateway: AuthorizationGateway
    subject: SubjectBinding
    operation: bytes | None = None


@dataclass
class DraftRequest:
    run_id: str
    plan: dict
    applicability: tuple[dict, ...] = ()
    authorizations: dict[str, bytes] = field(default_factory=dict)
    manifest: dict | None = None
    reviews: dict[str, HumanDecision] = field(default_factory=dict)
    acceptances: dict[str, HumanDecision] = field(default_factory=dict)
    dispositions: dict[str, HumanDecision] = field(default_factory=dict)
    pause_after: int | None = None


@dataclass(frozen=True)
class DraftResult:
    state: str
    reason: str | None
    report: dict | None
    trace: dict
    events: tuple[dict, ...]


class _Stop(Exception):
    def __init__(self, state, reason):
        self.state, self.reason = state, reason


class DraftWorkflow:
    """Integrate a pinned policy, controlled pack, scope and external approvals."""

    def __init__(self, *, gateway, registry: ProviderRegistry, scope: Scope,
                 resolve_approval, evidence_root):
        if type(gateway) is not AuthorizationGateway or gateway.policy_identity[0] != "S34":
            raise WorkflowError("s34_profile_required")
        if type(registry) is not ProviderRegistry or type(scope) is not Scope or not callable(resolve_approval):
            raise WorkflowError("untrusted_workflow_setup")
        identities = (scope.assessment_id, scope.provider_id, scope.provider_revision,
                      scope.plan_revision_id, scope.context_revision_id)
        if not all(_is_id(item) for item in identities) or not _is_digest(scope.context_digest):
            raise WorkflowError("invalid_scope")
        heads = dict(scope.applicability_heads)
        if len(heads) != len(scope.applicability_heads) or not all(
            _is_id(q) and _is_id(r) for q, r in heads.items()
        ):
            raise WorkflowError("invalid_applicability_heads")
        self._gateway, self._registry, self._scope = gateway, registry, scope
        self._resolve_approval, self._evidence_root, self._heads = resolve_approval, evidence_root, heads

    def run(self, request: DraftRequest, *, now: str):
        return self._attempt(request, now)

    def resume(self, request: DraftRequest, *, now: str, checkpoint: dict, expected_checkpoint_digest: str):
        """Rebuild from original inputs and reauthorize every stage after validating a pinned checkpoint."""
        verify_identities(TRACE, checkpoint)
        if checkpoint["trace_digest"] != expected_checkpoint_digest:
            raise WorkflowError("untrusted_checkpoint")
        if checkpoint["execution_state"] not in {"CREATED", "RUNNING", "WAITING_FOR_HUMAN"}:
            raise WorkflowError("terminal_checkpoint")
        if (checkpoint["assessment_id"] != self._scope.assessment_id
                or checkpoint["run_id"] != request.run_id
                or checkpoint["approved_plan_revision_id"] not in (None, self._scope.plan_revision_id)
                or checkpoint["governance_snapshot_digest"] != self._gateway.policy_identity[1]):
            raise WorkflowError("checkpoint_scope_mismatch")
        _validate_time(now)
        if checkpoint["entries"] and now < checkpoint["entries"][-1]["occurred_at"]:
            raise WorkflowError("checkpoint_clock_regression")
        attempt = _Attempt(self, deepcopy(request), now, checkpoint["execution_revision_id"])
        if checkpoint["provider_snapshot_digest"] is not None:
            _, spec = self._registry.select(self._scope.provider_id, self._scope.provider_revision)
            if spec.digest != checkpoint["provider_snapshot_digest"]:
                raise WorkflowError("checkpoint_provider_mismatch")
        return attempt.execute()

    def _attempt(self, request, now):
        return _Attempt(self, deepcopy(request), now, None).execute()


class _Attempt:
    def __init__(self, engine, request, now, previous):
        _validate_time(now)
        if type(request) is not DraftRequest or not _is_id(request.run_id):
            raise WorkflowError("invalid_run")
        if request.pause_after is not None and (
            type(request.pause_after) is not int or not 0 <= request.pause_after < len(_STAGES)
        ):
            raise WorkflowError("invalid_pause")
        self.engine, self.req, self.scope, self.now = engine, request, engine._scope, now
        self.stage = "S01"
        self.previous = previous
        self.observations = []
        self.applied_subjects = set()
        self.trace = dict(
            schema_version="1.0.0", trace_id=f"TRC-{descriptor_digest([request.run_id, self.scope.assessment_id])}",
            assessment_id=self.scope.assessment_id, run_id=request.run_id,
            execution_revision_id="PENDING",
            approved_plan_revision_id=None, provider_snapshot_digest=None,
            governance_snapshot_digest=engine._gateway.policy_identity[1], authority_snapshot_id=None,
            assurance_classification=DEMONSTRATION, entries=[], record_revisions=[], requirement_summaries=[],
            execution_state="CREATED",
        )
        self.events = EventRecorder(assessment_id=self.scope.assessment_id, component_id=_COMPONENT,
                                    authorized_event_types=_EVENTS)
        self.report = None

    def _entry(self, status, *, kind="STAGE_EXECUTION", reason=None, revision=None, authorization=None,
               event_id=None):
        seq = len(self.trace["entries"]) + 1
        self.trace["entries"].append(dict(
            entry_id=f"ENTRY-{seq}", sequence=seq, stage_id=self.stage,
            component_id=_COMPONENT, event_type=kind, status=status, occurred_at=self.now,
            subject_revision_id=revision, authorization_record_id=authorization,
            v2_event_id=event_id, reason_code=reason, result_digest=None,
        ))

    def _emit(self, event_type, subject_id):
        return self.events.record(event_type=event_type, status="SUCCEEDED", occurred_at=self.now,
                                  subject_id=subject_id).event_id

    def _revision(self, kind, record, logical, dependencies):
        revision = companion_revision(kind, record, dependencies=sorted(set(dependencies)))
        self.trace["record_revisions"].append(dict(
            record_type=kind, logical_record_id=logical, record_revision_id=revision,
            content_digest=projection_digest("DP10", record, record_type=kind),
            dependency_revision_ids=sorted(set(dependencies)), supersedes_record_revision_id=None,
        ))
        return revision

    def _authorize(self, identifier, subject, *, actor=None, at=None, rationale=None, basis_refs=None,
                   operation=None, expected_action=None, expected_type=None, object_id=None):
        proof = self.req.authorizations.get(identifier)
        if proof is None:
            raise _Stop("WAITING_FOR_HUMAN", "authorization_missing")
        trusted = self.engine._resolve_approval(identifier)
        if (type(trusted) is not TrustedApproval or type(trusted.gateway) is not AuthorizationGateway
                or trusted.gateway.policy_identity != self.engine._gateway.policy_identity
                or type(trusted.subject) is not SubjectBinding):
            raise WorkflowError("untrusted_approval_context")
        if operation is not None:
            if (type(trusted.operation) is not bytes or trusted.operation != operation
                    or trusted.subject.action != expected_action
                    or trusted.subject.subject_type != expected_type or trusted.subject.subject_id != object_id
                    or trusted.subject.assessment_id != self.scope.assessment_id):
                raise WorkflowError("operational_subject_mismatch")
            subject = trusted.subject
        if trusted.subject != subject:
            raise WorkflowError("trusted_subject_mismatch")
        record = parse_json(proof)
        verify_identities(AUTH, record)
        snapshot_id = record["authority_snapshot_id"]
        if record["authorization_record_id"] != identifier:
            raise WorkflowError("authorization_reference_mismatch")
        if self.trace["authority_snapshot_id"] not in (None, snapshot_id):
            raise WorkflowError("authority_snapshot_changed")
        eligible = [approval for approval in record["approvals"]
                    if (actor is None or approval["principal_id"] == actor)
                    and (at is None or approval["approved_at"] == at)
                    and (rationale is None or approval["rationale"] == rationale)
                    and (basis_refs is None or set(approval["basis_refs"]) == set(basis_refs))]
        if not eligible:
            raise WorkflowError("authorization_assertion_mismatch")
        if at is not None and at > self.now:
            raise WorkflowError("authorization_after_workflow_clock")
        result = trusted.gateway.consume(proof, subject=subject)
        if not result.permitted:
            self._entry("BLOCKED", kind="AUTHORIZATION_DENIED", reason=result.reason,
                        revision=subject.revision_id, authorization=identifier)
            raise _Stop("BLOCKED", result.reason)
        self.trace["authority_snapshot_id"] = snapshot_id
        if identifier not in self.applied_subjects:
            dependencies = [record["subject_revision_id"], snapshot_id]
            if record["supersedes_authorization_id"] is not None:
                dependencies.append(record["supersedes_authorization_id"])
            self._revision("HUMAN_AUTHORIZATION_RECORD", record, identifier, dependencies)
            self.applied_subjects.add(identifier)
        self.observations.append([identifier, subject.revision_id, subject.digest,
                                  projection_digest("DP10", record, record_type="HUMAN_AUTHORIZATION_RECORD")])
        self._entry("SUCCEEDED", kind="AUTHORIZATION_VALIDATED", revision=subject.revision_id,
                    authorization=identifier)
        return subject

    def execute(self):
        steps = (
            self._governance, self._provider, self._plan, self._applicability, self._mappings,
            self._integrity, self._review, self._accept, self._assess, self._aggregate,
            self._findings, self._dispositions, self._draft,
        )
        state, reason = "CREATED", None
        try:
            if self.req.pause_after != 0:
                state = "RUNNING"
                for index, (action, step) in enumerate(zip(_STAGES, steps), 1):
                    self.stage = f"S{min(index, 12):02}"
                    permission = self.engine._gateway.check_operation(
                        component_id=_COMPONENT, resource=_RESOURCE, action=action,
                    )
                    if not permission.permitted:
                        raise _Stop("BLOCKED", permission.reason)
                    self._entry("STARTED")
                    step()
                    self._entry("SUCCEEDED")
                    if self.req.pause_after == index:
                        break
                else:
                    state = "COMPLETED"
        except _Stop as error:
            state, reason = error.state, error.reason
            self._entry("AWAITING_HUMAN" if state == "WAITING_FOR_HUMAN" else "BLOCKED", reason=reason)
        except (WorkflowError, SharedKernelError) as error:
            state, reason = "VALIDATION_FAILED", getattr(error, "code", "kernel_validation")
            self._entry("BLOCKED", reason=reason)
        except (OSError, LookupError):
            state, reason = "FAILED", "dependency_unavailable"
            self._entry("FAILED", reason=reason)
        self.trace["execution_state"] = state
        # A separate run descriptor binds observations without using the WC04 digest to derive its own link.
        run_binding = [
            self.req.run_id, self.scope.assessment_id, self.scope.plan_revision_id,
            self.trace["governance_snapshot_digest"], self.trace["provider_snapshot_digest"],
            self.now, self.previous, state, reason, self.stage, self.observations,
        ]
        self.trace["execution_revision_id"] = f"EXR-{descriptor_digest(run_binding)}"
        self.trace["trace_digest"] = projection_digest("DP05", self.trace)
        verify_identities(TRACE, self.trace)
        return DraftResult(state, reason, self.report, self.trace, tuple(event.to_contract() for event in self.events.events))

    def _governance(self):
        self._entry("SUCCEEDED", kind="GOVERNANCE_VALIDATED")

    def _provider(self):
        self.provider, self.spec = self.engine._registry.select(self.scope.provider_id, self.scope.provider_revision)
        self.questions = {q.question_id: q for q in sorted(self.spec.questions, key=lambda row: row.question_id)}
        self.trace["provider_snapshot_digest"] = self.spec.digest
        self._entry("SUCCEEDED", kind="PROVIDER_VALIDATED")

    def _plan(self):
        plan = self.req.plan
        verify_identities(PLAN, plan)
        expected = dict(
            assessment_id=self.scope.assessment_id, provider_id=self.spec.provider_id,
            provider_revision=self.spec.revision, plan_revision_id=self.scope.plan_revision_id,
            question_bank_digest=self.spec.question_bank_digest, configuration_digest=self.spec.configuration_digest,
            context_revision_id=self.scope.context_revision_id, context_digest=self.scope.context_digest,
            mandatory_coverage_digest=self.spec.coverage_digest,
        )
        if any(plan[key] != value for key, value in expected.items()):
            raise WorkflowError("approved_plan_scope_mismatch")
        binding = SubjectBinding("APPROVE_ASSESSMENT_PLAN", self.scope.assessment_id, "ASSESSMENT_PLAN",
                                 self.scope.assessment_id, plan["plan_revision_id"], plan["plan_digest"])
        identifier = plan["authorization_record_id"]
        self._authorize(identifier, binding, at=plan["approved_at"])
        self.trace["approved_plan_revision_id"] = plan["plan_revision_id"]
        companion = self._revision("PLAN_APPROVAL_BINDING", plan, self.scope.assessment_id,
                                   [plan["plan_revision_id"], identifier])
        self._entry("SUCCEEDED", kind="PLAN_APPROVAL_VALIDATED", revision=companion, authorization=identifier)

    def _applicability(self):
        records = defaultdict(list)
        for row in self.req.applicability:
            if type(row) is not dict or type(row.get("question_id")) is not str:
                raise WorkflowError("invalid_applicability_input")
            records[row["question_id"]].append(row)
        if (set(records) | set(self.engine._heads)) - self.questions.keys():
            raise WorkflowError("unexpected_applicability_question")
        self.applicability = {}
        for qid, question in self.questions.items():
            answer = resolve_applicability(question=question, plan=self.req.plan, records=records[qid],
                                           expected_head=self.engine._heads.get(qid), authorize=self._authorize)
            self.applicability[qid] = answer
            self.observations.append([qid, answer.active, answer.outcome, answer.reason])
            if answer.decision is not None:
                row = answer.decision
                revision = self._revision(
                    "APPLICABILITY_DECISION_RECORD", row, row["decision_id"],
                    [row["decision_revision_id"], row["authorization_record_id"]],
                )
                if row["supersedes_revision_id"] is not None:
                    self._entry("SUCCEEDED", kind="DECISION_SUPERSEDED", revision=row["supersedes_revision_id"],
                                authorization=row["authorization_record_id"])
                self._entry("SUCCEEDED", kind="APPLICABILITY_RESOLVED", reason=answer.reason, revision=revision,
                            authorization=row["authorization_record_id"])
            elif answer.reason is not None:
                self._entry("SUCCEEDED", kind="APPLICABILITY_RESOLVED", reason=answer.reason)

    def _mappings(self):
        self.mappings = {
            mapping["mapping_id"]: mapping for qid, question in self.questions.items()
            for mapping in build_mappings(self.scope.assessment_id, question, self.now,
                                          active=self.applicability[qid].active)
        }
        if self.req.reviews.keys() - self.mappings.keys() or self.req.acceptances.keys() - self.mappings.keys():
            raise WorkflowError("unexpected_evidence_decision")

    def _integrity(self):
        self.lifecycle = {}
        if self.req.manifest is None:
            return
        manifest = require_contract("evidence_manifest", self.req.manifest)
        tagged = [item["evidence_id"] for item in manifest["evidence_items"]]
        if manifest["assessment_id"] != self.scope.assessment_id or len(tagged) != len(set(tagged)):
            raise WorkflowError("invalid_manifest_scope")
        for mid, mapping in self.mappings.items():
            if mapping["mapping_status"] == "IN_SCOPE" and mapping["evidence_id"] in tagged:
                record = verify_evidence_integrity(
                    mapping=mapping, manifest=manifest, evidence_root=self.engine._evidence_root,
                    recorded_at=self.now, recorded_by="GENERIC-WORKFLOW",
                ).to_contract()
                self.lifecycle[mid] = record
                self.observations.append([mid, record["state"], record.get("sha256")])
                event = self._emit("INTEGRITY_CHECKED", record["lifecycle_id"])
                self._entry("SUCCEEDED", event_id=event)

    def _intent(self, target, decision, action, subject_type, payload):
        if (type(decision) is not HumanDecision or type(decision.basis_refs) is not tuple
                or not decision.basis_refs or len(set(decision.basis_refs)) != len(decision.basis_refs)):
            raise WorkflowError("invalid_human_intent")
        _validate_time(decision.at)
        if decision.at < self.req.plan["approved_at"]:
            raise WorkflowError("human_intent_before_plan")
        operation = canonical_bytes(dict(
            action=action, assessment_id=self.scope.assessment_id, plan_revision_id=self.scope.plan_revision_id,
            target_id=target, outcome=decision.decision, actor=decision.actor, at=decision.at,
            rationale=decision.rationale, basis_refs=sorted(decision.basis_refs), payload=payload,
            replacement=list(decision.replacement) if decision.replacement is not None else None,
        ))
        return self._authorize(decision.authorization_id, None, actor=decision.actor, at=decision.at,
                               rationale=decision.rationale, basis_refs=decision.basis_refs,
                               operation=operation, expected_action=action, expected_type=subject_type,
                               object_id=target)

    def _evidence_payload(self, mid):
        mapping = self.mappings[mid]
        lifecycle = self.lifecycle[mid]
        return dict(question_id=mapping["question_id"], requirement_ref=mapping["requirement_ref"],
                    evidence_id=mapping["evidence_id"], sha256=lifecycle["sha256"])

    def _review(self):
        self.review_subjects = {}
        for mid, decision in sorted(self.req.reviews.items()):
            original = self.lifecycle.get(mid)
            if (original is None or original["state"] != "INTEGRITY_VERIFIED"
                    or type(decision) is not HumanDecision or decision.decision != "REVIEWED"
                    or decision.replacement is not None):
                raise WorkflowError("review_requires_verified_evidence")
            successor = transition_lifecycle(
                original, target_state="CONTENT_REVIEWED", recorded_at=decision.at,
                recorded_by=decision.actor, actor_type="HUMAN", comments=decision.rationale,
            ).to_contract()
            binding = self._intent(mid, decision, "RECORD_EVIDENCE_CONTENT_REVIEW", "EVIDENCE_CONTENT_REVIEW",
                                   self._evidence_payload(mid))
            self.lifecycle[mid] = successor
            self.review_subjects[mid] = (decision, binding)
            event = self._emit("CONTENT_REVIEW_RECORDED", successor["lifecycle_id"])
            self._entry("SUCCEEDED", revision=binding.revision_id, authorization=decision.authorization_id, event_id=event)

    def _accept(self):
        self.acceptance = {}
        for mid, decision in sorted(self.req.acceptances.items()):
            reviewed = self.review_subjects.get(mid)
            if (reviewed is None or type(decision) is not HumanDecision or decision.replacement is not None
                    or decision.decision not in {"ACCEPTED", "REJECTED"}):
                raise WorkflowError("acceptance_requires_content_review")
            review, review_binding = reviewed
            if decision.actor == review.actor or decision.authorization_id == review.authorization_id or decision.at < review.at:
                raise WorkflowError("acceptance_independence_or_time")
            terminal, acceptance = record_acceptance(
                mapping=self.mappings[mid], lifecycle=self.lifecycle[mid], decision=decision.decision,
                reviewer_id=decision.actor, decided_at=decision.at, rationale=decision.rationale,
            )
            binding = self._intent(mid, decision, "APPROVE_EVIDENCE_DECISION", "EVIDENCE_ACCEPTANCE",
                                   {**self._evidence_payload(mid), "review_revision_id": review_binding.revision_id,
                                    "review_authorization_id": review.authorization_id, "reviewer": review.actor})
            self.lifecycle[mid], self.acceptance[mid] = terminal.to_contract(), acceptance.to_contract()
            event = self._emit("EVIDENCE_ACCEPTANCE_RECORDED", acceptance.acceptance_id)
            self._entry("SUCCEEDED", revision=binding.revision_id, authorization=decision.authorization_id, event_id=event)

    def _assess(self):
        self.atomic = {}
        for qid, question in self.questions.items():
            mids = [mid for mid, item in self.mappings.items() if item["question_id"] == qid]
            assessment_id = self.scope.assessment_id
            answer = self.applicability[qid]
            if answer.outcome is not None:
                rationale = answer.decision["rationale"] if answer.decision else answer.reason
                if len(rationale) > 4000:
                    rationale = "See the linked applicability decision for its full rationale."
                record = RequirementAssessment(
                    canonical_identifier("REQ", assessment_id, question.requirement_ref, qid),
                    assessment_id, question.requirement_ref, qid, answer.outcome, (),
                    rationale, self.now,
                )
            else:
                record = self.provider.evaluate(
                    assessment_id=assessment_id, question_id=qid,
                    mappings=deepcopy([self.mappings[mid] for mid in mids]),
                    lifecycles=deepcopy([self.lifecycle[mid] for mid in mids if mid in self.lifecycle]),
                    acceptances=deepcopy([self.acceptance[mid] for mid in mids if mid in self.acceptance]),
                    evaluated_at=self.now,
                )
            value = require_contract("requirement_assessment", record)
            credit = {self.acceptance[mid]["acceptance_id"] for mid in mids
                      if mid in self.acceptance and self.acceptance[mid]["decision"] == "ACCEPTED"}
            if ((value["assessment_id"], value["requirement_ref"], value["question_id"]) !=
                    (assessment_id, question.requirement_ref, qid)
                    or (value["outcome"] == "NOT_APPLICABLE" and answer.outcome != "NOT_APPLICABLE")
                    or value["evaluated_at"] != self.now
                    or value["requirement_assessment_id"] != canonical_identifier(
                        "REQ", assessment_id, question.requirement_ref, qid,
                    )
                    or not set(value["accepted_evidence_acceptance_ids"]) <= credit):
                raise WorkflowError("invalid_provider_assessment")
            if any(item["requirement_assessment_id"] == value["requirement_assessment_id"]
                   for item in self.atomic.values()):
                raise WorkflowError("duplicate_atomic_id")
            self.atomic[qid] = value
            event = self._emit("REQUIREMENT_ASSESSED", value["requirement_assessment_id"])
            self._entry("SUCCEEDED", event_id=event)

    def _aggregate(self):
        self.requirements = {}
        grouped = defaultdict(list)
        for qid, question in self.questions.items():
            grouped[question.requirement_ref].append(qid)
        for ref, expected in sorted(grouped.items()):
            outcome = aggregate_outcomes(expected, [self.atomic[qid] for qid in expected])
            self.requirements[ref] = outcome
            self.trace["requirement_summaries"].append(dict(
                requirement_ref=ref, outcome=outcome, expected_question_ids=expected,
                assessment_revision_ids=[], missing_question_ids=[],
                unresolved_question_ids=[qid for qid in expected if self.atomic[qid]["outcome"] == "UNRESOLVED"],
            ))
            self._entry("SUCCEEDED", kind="REQUIREMENT_AGGREGATED")

    def _findings(self):
        self.findings = {item.finding_id: item.to_contract() for item in derive_findings(list(self.atomic.values()))}
        for finding_id in self.findings:
            self._entry("SUCCEEDED", event_id=self._emit("FINDING_RECORDED", finding_id))

    def _dispositions(self):
        for identifier, decision in sorted(self.req.dispositions.items()):
            original = self.findings.get(identifier)
            if original is None or type(decision) is not HumanDecision or decision.decision not in _DISPOSITIONS:
                raise WorkflowError("invalid_finding_disposition")
            if (decision.decision == "MODIFIED") != (decision.replacement is not None):
                raise WorkflowError("invalid_finding_replacement")
            changed = dict(original, status="RESOLVED", disposition=decision.decision,
                           reviewer_id=decision.actor, reviewed_at=decision.at, review_comments=decision.rationale)
            if decision.replacement is not None:
                changed["condition"], changed["criteria"] = decision.replacement
            require_contract("finding", changed)
            binding = self._intent(identifier, decision, _DISPOSITIONS[decision.decision], "FINDING_DISPOSITION",
                                   dict(requirement_assessment_id=original["requirement_assessment_id"],
                                        question_id=original["question_id"], condition=original["condition"],
                                        criteria=original["criteria"], created_at=original["created_at"],
                                        outcome=self.atomic[original["question_id"]]["outcome"]))
            self.findings[identifier] = changed
            self._entry("SUCCEEDED", revision=binding.revision_id, authorization=decision.authorization_id)

    def _draft(self):
        report = ReportState(
            canonical_identifier("RPT", self.scope.assessment_id, self.req.run_id, "DRAFT"),
            self.scope.assessment_id, "DRAFT",
            tuple(sorted(fid for fid, record in self.findings.items() if record["disposition"] == "PENDING")),
            tuple(sorted(record["requirement_assessment_id"] for record in self.atomic.values()
                         if record["outcome"] == "UNRESOLVED")), self.now,
        )
        self.report = dict(
            report_state=require_contract("report_state", report), requirements=self.requirements,
            atomic=tuple(self.atomic.values()), findings=tuple(self.findings.values()),
            mappings=tuple(self.mappings.values()), lifecycles=tuple(self.lifecycle.values()),
            acceptances=tuple(self.acceptance.values()),
            applicability={qid: item.decision for qid, item in self.applicability.items() if item.decision is not None},
            applicability_history=tuple(sorted(self.req.applicability,
                key=lambda row: (row["question_id"], row["revision"], row["decision_revision_id"]))),
        )
        self._entry("SUCCEEDED", event_id=self._emit("REPORT_STATE_CHANGED", report.report_id))
