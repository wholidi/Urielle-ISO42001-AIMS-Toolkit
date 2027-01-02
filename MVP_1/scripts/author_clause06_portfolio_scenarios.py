"""Build the four Clause 06 request and authority files from decisions.json."""

import argparse
from importlib.resources import files
from pathlib import Path

from agentic_assessment.clause05_portfolio_scenarios import _closed, _validate_expected
from agentic_assessment.clause06_portfolio_scenarios import (
    POLICY_DIGEST, PROVIDER_DIGEST, SCENARIO_IDS, SCENARIO_ROOT, configured_mappings, load_provider,
)
from agentic_assessment.generic_workflow.authorization_gateway import AuthorizationGateway
from agentic_assessment.generic_workflow.canonicalization import WorkflowError, canonical_bytes, parse_json
from agentic_assessment.generic_workflow.provider import ProviderRegistry, build_mappings
from agentic_assessment.generic_workflow.records import projection_digest, raw_digest, subject_revision
from agentic_assessment.shared_kernel.findings import derive_findings
from agentic_assessment.shared_kernel.records import RequirementAssessment
from agentic_assessment.shared_kernel.validation import canonical_identifier


ORG = "SYNTHETIC ORG C06-NEBULA-NULL"
ORIGINATOR = "HUM-SYN-PERSON-05"
PLAN_OWNER = "HUM-SYN-PERSON-06"
REVIEWER = "HUM-SYN-PERSON-07"
ACCEPTOR = "HUM-SYN-PERSON-08"
FINDING_REVIEWER = "HUM-SYN-PERSON-09"
ROLES = {
    PLAN_OWNER: "AIMS_OWNER",
    REVIEWER: "EVIDENCE_OWNER",
    ACCEPTOR: "EVIDENCE_OWNER",
    FINDING_REVIEWER: "INDEPENDENT_REVIEWER",
}
ACTIONS = {
    "PLAN": ("APPROVE_ASSESSMENT_PLAN", "ASSESSMENT_PLAN", "HAR-007", PLAN_OWNER, "11:00"),
    "APPLICABLE": ("CONFIRM_APPLICABLE", "APPLICABILITY_DECISION", "HAR-008", PLAN_OWNER, "11:05"),
    "NOT_APPLICABLE": ("CONFIRM_NOT_APPLICABLE", "APPLICABILITY_DECISION", "HAR-004", PLAN_OWNER, "11:05"),
    "REVIEW": ("RECORD_EVIDENCE_CONTENT_REVIEW", "EVIDENCE_CONTENT_REVIEW", "HAR-010", REVIEWER, "11:15"),
    "ACCEPTANCE": ("APPROVE_EVIDENCE_DECISION", "EVIDENCE_ACCEPTANCE", "HAR-005", ACCEPTOR, "11:30"),
    "FINDING": ("ACCEPT_ASSESSMENT_FINDING", "FINDING_DISPOSITION", "HAR-001", FINDING_REVIEWER, "12:00"),
}


def _time(clock):
    return f"2030-01-15T{clock}:00.000000Z"


def _decision(row, allowed, label):
    _closed(row, {"decision", "rationale"}, label)
    if row["decision"] not in allowed or not isinstance(row["rationale"], str) or not row["rationale"].strip():
        raise WorkflowError("invalid_authored_decision", (label,))


class ScenarioAuthor:
    def __init__(self, scenario_id, provider, source):
        self.scenario_id = scenario_id
        self.code = scenario_id.removeprefix("SCN-")
        self.assessment = f"ASM-SYN-{self.code}"
        self.now = _time("12:00")
        self.authorizations = {}
        self.approvals = {}
        self.applicability = []
        self.reviews = []
        self.acceptances = []
        self.dispositions = []
        self.expected_findings = []
        self.spec = provider.spec
        self.context = dict(
            context_revision_id=f"SYN-CTX-{self.code}-1", evidence_snapshot=source["evidence_snapshot"],
            external_policy_commitment=source["sharing_context"], organisation=ORG,
            scope="Customer support ticket routing and human queue override", service="SYN-AI-01",
        )
        self.binding = dict(
            context_revision_id=self.context["context_revision_id"],
            context_digest=raw_digest(canonical_bytes(self.context)),
            question_bank_digest=self.spec.question_bank_digest, configuration_digest=self.spec.configuration_digest,
        )
        registry_id = "SYN-AUTHORITY-REGISTRY-C06"
        snapshot_id = f"SYN-WC06-{self.code}"
        self.snapshot = dict(
            schema_version="1.0.0", authority_registry_id=registry_id, authority_snapshot_id=snapshot_id,
            assurance_classification="CONTROLLED_DEMONSTRATION", revision=1, supersedes_snapshot_id=None,
            source_reference="SYNTHETIC CLAUSE 06 AUTHORITY FIXTURE", issued_at=_time("10:30"),
            effective_from=_time("10:30"), effective_until=None, revocations=[],
            principals=[
                dict(principal_id=person, principal_type="HUMAN", status="ACTIVE",
                     external_identity_ref=f"SYN-IDENTITY-{person}")
                for person in (ORIGINATOR, *ROLES)
            ],
            role_assignments=[
                dict(assignment_id=f"ASSIGN-{person}", principal_id=person, role=role,
                     scope_type="ASSESSMENT", scope_id=self.assessment,
                     effective_from=_time("10:30"), effective_until=None)
                for person, role in ROLES.items()
            ],
            independence_rules=[
                dict(rule_id=f"SYN-INDEP-{rule}", action=action, distinct_approvers_required=True,
                     distinct_from_originator=True, distinct_from_content_reviewer=kind == "ACCEPTANCE",
                     distinct_from_evidence_acceptor=False)
                for kind, (action, _, rule, _, _) in ACTIONS.items()
            ],
        )
        self.snapshot["snapshot_digest"] = projection_digest("DP04", self.snapshot)
        self.pin = dict(registry_id=registry_id, snapshot_id=snapshot_id, revision=1,
                        snapshot_digest=self.snapshot["snapshot_digest"])

        _decision(source["plan_approval"], {"APPROVED"}, "plan approval")
        plan = dict(
            schema_version="1.0.0", assessment_id=self.assessment, provider_id=self.spec.provider_id,
            provider_revision=self.spec.revision, revision=1, supersedes_plan_revision_id=None,
            mandatory_coverage_digest=self.spec.coverage_digest, **self.binding,
        )
        plan.update(plan_digest=projection_digest("DP02", plan), plan_revision_id=subject_revision("DP02", plan))
        self.plan = plan
        self.authorize("PLAN", "PLAN", self.assessment, source["plan_approval"]["rationale"],
                       [self.context["context_revision_id"]], revision=plan["plan_revision_id"],
                       digest=plan["plan_digest"])
        plan.update(authorization_record_id=self.auth_id("PLAN"), approved_at=_time("11:00"))

    def auth_id(self, suffix):
        return f"SYN-AUTH-{self.code}-{suffix}"

    def authorize(self, kind, suffix, target, rationale, basis, *, revision=None, digest=None,
                  outcome=None, payload=None):
        action, subject_type, rule, actor, clock = ACTIONS[kind]
        at, identifier = _time(clock), self.auth_id(suffix)
        basis = sorted(basis)
        operation = None
        if payload is not None:
            revision = f"SYN-SUBJECT-{self.code}-{suffix}"
            operation = dict(
                action=action, assessment_id=self.assessment, plan_revision_id=self.plan["plan_revision_id"],
                target_id=target, outcome=outcome, actor=actor, at=at, rationale=rationale,
                basis_refs=basis, payload=payload, replacement=None,
            )
            digest = raw_digest(canonical_bytes(operation))
        record = dict(
            schema_version="1.0.0", authorization_record_id=identifier, assessment_id=self.assessment,
            authority_snapshot_id=self.pin["snapshot_id"], action=action, approval_rule_id=rule,
            subject_id=target, subject_type=subject_type, subject_revision_id=revision, subject_digest=digest,
            originator_principal_id=ORIGINATOR, source_record_ref=f"SYNTHETIC-{suffix}",
            decision="APPROVED", issued_at=at, valid_until=None, supersedes_authorization_id=None,
            approvals=[dict(principal_id=actor, role_assignment_id=f"ASSIGN-{actor}", approved_at=at,
                            rationale=rationale, basis_refs=basis)],
        )
        self.authorizations[identifier] = record
        self.approvals[identifier] = dict(
            authorization_id=identifier, originator_id=ORIGINATOR, provider_id=self.spec.provider_id,
            authorization_digest=projection_digest("DP10", record, record_type="HUMAN_AUTHORIZATION_RECORD"),
            deterministic_subject=False, evidence_acceptor_id=None, operation=operation,
            content_reviewer_id=REVIEWER if kind == "ACCEPTANCE" else None,
            subject=dict(action=action, assessment_id=self.assessment, subject_type=subject_type,
                         subject_id=target, revision_id=revision, digest=digest),
        )
        return dict(authorization_id=identifier, actor=actor, at=at, rationale=rationale,
                    basis_refs=basis, decision=outcome, replacement=None)

    def add_applicability(self, question, entry):
        _decision(entry, {"APPLICABLE", "NOT_APPLICABLE"}, question.question_id)
        suffix = f"APP-{question.question_id}"
        row = dict(
            schema_version="1.0.0", assessment_id=self.assessment, decision_id=f"SYN-{self.code}-{suffix}",
            approved_plan_revision_id=self.plan["plan_revision_id"], question_id=question.question_id,
            requirement_ref=question.requirement_ref, condition_id=question.condition_id,
            condition_digest=question.condition_digest, revision=1, supersedes_revision_id=None,
            human_decision_maker_id=PLAN_OWNER, decided_at=_time("11:05"),
            basis_refs=[self.context["context_revision_id"]], **self.binding, **entry,
        )
        revision, digest = subject_revision("DP03", row), projection_digest("DP03", row)
        self.authorize(entry["decision"], suffix, row["decision_id"], entry["rationale"], row["basis_refs"],
                       revision=revision, digest=digest)
        row.update(decision_revision_id=revision, authorization_record_id=self.auth_id(suffix))
        self.applicability.append(row)

    def add_mapping(self, config_id, mapping, entry, manifest_item, active):
        _closed(entry, {"question_id", "evidence_id", "review", "acceptance", "rationale"}, config_id)
        evidence_id, qid = mapping["evidence_id"], mapping["question_id"]
        if (entry["question_id"], f'EVD-{entry["evidence_id"]}') != (qid, evidence_id):
            raise WorkflowError("authored_mapping_identity_mismatch", (config_id,))
        eligible = active and manifest_item is not None
        _decision({"decision": entry["review"], "rationale": entry["rationale"]},
                  {"REVIEWED"} if eligible else {None}, config_id)
        if entry["acceptance"] not in ({None, "ACCEPTED", "REJECTED"} if eligible else {None}):
            raise WorkflowError("invalid_authored_acceptance", (config_id,))
        if not eligible:
            return
        mid = mapping["mapping_id"]
        identity = dict(configured_mapping_id=config_id, mapping_id=mid, question_id=qid, evidence_id=evidence_id)
        payload = dict(question_id=qid, evidence_id=evidence_id, requirement_ref=mapping["requirement_ref"],
                       sha256=manifest_item["declared_sha256"])
        basis = [config_id, entry["evidence_id"]]
        review = self.authorize("REVIEW", f"REVIEW-{config_id}", mid, entry["rationale"], basis,
                                outcome=entry["review"], payload=payload)
        self.reviews.append(dict(identity, **review))
        if entry["acceptance"] is not None:
            review_id = review["authorization_id"]
            link = dict(review_authorization_id=review_id,
                        review_revision_id=self.approvals[review_id]["subject"]["revision_id"])
            acceptance = self.authorize(
                "ACCEPTANCE", f"ACCEPTANCE-{config_id}", mid, entry["rationale"], [*basis, review_id],
                outcome=entry["acceptance"], payload=dict(payload, **link, reviewer=review["actor"]),
            )
            self.acceptances.append(dict(identity, **link, **acceptance))

    def add_finding(self, question, outcome, entry):
        qid, ref = question.question_id, question.requirement_ref
        _decision(entry, {"ACCEPTED", None}, qid)
        assessment = RequirementAssessment(
            canonical_identifier("REQ", self.assessment, ref, qid), self.assessment, ref, qid,
            outcome, (), entry["rationale"], self.now,
        )
        finding, = derive_findings([assessment])
        disposition = entry["decision"]
        if disposition is not None:
            contract = finding.to_contract()
            payload = {key: contract[key] for key in
                       ("requirement_assessment_id", "question_id", "condition", "criteria", "created_at")}
            payload["outcome"] = outcome
            intent = self.authorize("FINDING", f"FINDING-{qid}", finding.finding_id, entry["rationale"],
                                    [qid], outcome=disposition, payload=payload)
            self.dispositions.append(dict(intent, finding_id=finding.finding_id, question_id=qid, subject=payload))
        self.expected_findings.append(dict(finding_id=finding.finding_id, question_id=qid, outcome=outcome,
                                           disposition=disposition or "PENDING"))

    def records(self, manifest, expected):
        run_id = f"RUN-SYN-{self.code}"
        common = dict(schema_version="1.0.0", scenario_id=self.scenario_id)
        request = dict(
            common, organisation=ORG, assessment_id=self.assessment, run_id=run_id, plan=self.plan,
            manifest=dict(schema_version="2.0.0", assessment_id=self.assessment, evidence_items=list(manifest.values())),
            applicability=self.applicability, authorizations=self.authorizations, reviews=self.reviews,
            acceptances=self.acceptances, dispositions=self.dispositions,
            expected=dict(expected, findings=self.expected_findings),
        )
        authority = dict(
            common, now=self.now, policy_profile="S56", policy_digest=POLICY_DIGEST,
            provider_descriptor_digest=PROVIDER_DIGEST, context=self.context, snapshot=self.snapshot,
            authority_pin=self.pin, snapshot_encoding="json", approvals=self.approvals,
            scope=dict(
                assessment_id=self.assessment, provider_id=self.spec.provider_id, provider_revision=self.spec.revision,
                context_revision_id=self.binding["context_revision_id"], context_digest=self.binding["context_digest"],
                plan_revision_id=self.plan["plan_revision_id"],
                applicability_heads=[[row["question_id"], row["decision_revision_id"]] for row in self.applicability],
            ),
            destination=dict(
                schema_version="1.0.0", destination_id=f"SYN-DEST-{self.code}", assessment_id=self.assessment,
                approved_plan_revision_id=self.plan["plan_revision_id"], run_id=run_id, relative_directory=self.scenario_id,
            ),
            finalization_record_id=f"SYN-FIN-{self.code}", external_dependencies=[],
        )
        return request, authority


def _manifest(root, versions, evidence_ids):
    _closed(versions, {item.removeprefix("EVD-") for item in evidence_ids}, "evidence inventory")
    manifest = {}
    for artifact, variant in sorted(versions.items()):
        if variant is None:
            continue
        if variant not in {"shared", "incomplete"}:
            raise WorkflowError("unknown_authored_evidence_variant", (artifact,))
        path = f"evidence/{variant}/{artifact}.txt"
        evidence_id = f"EVD-{artifact}"
        manifest[evidence_id] = dict(
            evidence_id=evidence_id, media_type="text/plain", path=path,
            declared_sha256=raw_digest((root / path).read_bytes()),
        )
    return manifest


def _build_scenario(root, scenario_id, provider, configured, source):
    _closed(source, {"evidence_snapshot", "sharing_context", "plan_approval", "evidence", "questions",
                     "mappings", "expected"}, scenario_id)
    questions = {q.question_id: q for q in provider.spec.questions}
    _closed(source["questions"], questions.keys(), "questions")
    _closed(source["mappings"], configured.keys(), "mappings")
    author = ScenarioAuthor(scenario_id, provider, source)
    manifest = _manifest(root, source["evidence"], {evidence_id for _, evidence_id in configured.values()})
    outcomes = {}
    active = {}
    mappings = {}
    for qid, question in sorted(questions.items()):
        entry = source["questions"][qid]
        _closed(entry, {"outcome", "applicability", "finding"}, qid)
        applicability, finding, outcome = entry["applicability"], entry["finding"], entry["outcome"]
        if question.condition_id is not None:
            author.add_applicability(question, applicability)
        elif applicability is not None:
            raise WorkflowError("unexpected_authored_applicability", (qid,))
        outcomes[qid] = outcome
        active[qid] = applicability is None or applicability["decision"] == "APPLICABLE"
        if outcome in {"UNSUPPORTED", "UNRESOLVED"}:
            author.add_finding(question, outcome, finding)
        elif finding is not None:
            raise WorkflowError("unexpected_authored_finding", (qid,))
        for mapping in build_mappings(author.assessment, question, author.now, active=active[qid]):
            mappings[qid, mapping["evidence_id"]] = mapping
    for config_id, (qid, evidence_id) in sorted(configured.items()):
        author.add_mapping(config_id, mappings[qid, evidence_id], source["mappings"][config_id],
                           manifest.get(evidence_id), active[qid])
    _closed(source["expected"], {"clause_outcomes", "failed_gate_ids", "workflow_state", "report_status",
                                 "finalization_eligibility", "publication_status"}, "expected result")
    request, authority = author.records(manifest, dict(source["expected"], question_outcomes=outcomes))
    _validate_expected(request["expected"], provider)
    return request, authority


def rebuild(*, scenario_root=SCENARIO_ROOT, output_root=None):
    """Convert the explicit fixture table and hash the selected evidence bytes."""
    provider = load_provider()
    ProviderRegistry([(provider, PROVIDER_DIGEST)])
    policy = files("governance").joinpath("generic_workflow_policy_s56.yaml").read_bytes()
    AuthorizationGateway(policy_profile="S56", expected_policy_digest=POLICY_DIGEST, policy_bytes=policy,
                         trust_context=lambda: None)
    table = parse_json((scenario_root / "decisions.json").read_bytes())
    _closed(table, set(SCENARIO_IDS), "scenario decisions")
    configured = configured_mappings()
    outputs = {}
    for scenario_id in SCENARIO_IDS:
        request, authority = _build_scenario(scenario_root, scenario_id, provider, configured, table[scenario_id])
        outputs[f"{scenario_id}.json"] = canonical_bytes(request)
        outputs[f"{scenario_id}.authority.json"] = canonical_bytes(authority)
    output_root = scenario_root if output_root is None else output_root
    for filename, content in outputs.items():
        (output_root / filename).write_bytes(content)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    rebuild()


if __name__ == "__main__":
    main()
