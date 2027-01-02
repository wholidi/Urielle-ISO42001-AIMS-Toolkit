"""Replay committed synthetic Clause 05 decisions through the governed workflow."""

from dataclasses import fields
from importlib.resources import files
from pathlib import Path
import stat

from agentic_assessment.clause05.adapter import source_evidence_id
from agentic_assessment.clause05.config import load_evidence_map
from agentic_assessment.generic_workflow.authority_intake import AuthorityPin, verify_authority
from agentic_assessment.generic_workflow.authorization_gateway import (
    AuthorizationGateway, SubjectBinding, TrustedAuthorization,
)
from agentic_assessment.generic_workflow.canonicalization import WorkflowError, canonical_bytes, parse_json
from agentic_assessment.generic_workflow.clause05_provider import Clause05Provider
from agentic_assessment.generic_workflow.finalization import framed_digest
from agentic_assessment.generic_workflow.provider import ProviderRegistry, build_mappings
from agentic_assessment.generic_workflow.publication import Destination
from agentic_assessment.generic_workflow.records import raw_digest, verify_identities
from agentic_assessment.generic_workflow.validation import APPLICABILITY, AUTH, PLAN
from agentic_assessment.generic_workflow.workflow import (
    DraftRequest, FinalApproval, FinalResult, FinalWorkflow, HumanDecision, Scope,
)
from agentic_assessment.shared_kernel.validation import require_contract


SCENARIO_ROOT = Path(__file__).resolve().parents[1] / "scenarios" / "clause05"
SCENARIO_IDS = ("SCN-C05-01-COMPLETE", "SCN-C05-02-INCOMPLETE")
PROVIDER_DIGEST = "70f73e6c9071099c7065cabf1df1281af9a5edd7727ea3ff0157752ed189bfe3"
POLICY_DIGEST = "c2bd9022c23087d3406e4b0aa01a433cce370fb97e997e5b11458ff092fed954"

_REQUEST = {
    "schema_version", "scenario_id", "organisation", "assessment_id", "run_id",
    "plan", "manifest", "applicability", "authorizations", "reviews", "acceptances",
    "dispositions", "expected",
}
_AUTHORITY = {
    "schema_version", "scenario_id", "now", "policy_profile", "policy_digest",
    "provider_descriptor_digest", "scope", "context", "snapshot", "authority_pin",
    "snapshot_encoding", "approvals", "destination", "finalization_record_id",
    "external_dependencies",
}
_EXPECTED = {
    "question_outcomes", "clause_outcomes", "findings", "workflow_state", "report_status",
    "finalization_eligibility", "failed_gate_ids", "publication_status",
}
_INTENT = {field.name for field in fields(HumanDecision)}
_MAPPING = {"configured_mapping_id", "mapping_id", "question_id", "evidence_id"}
_REVIEW_LINK = {"review_authorization_id", "review_revision_id"}
_FINDING_SUBJECT = {"condition", "criteria", "created_at", "outcome", "question_id", "requirement_assessment_id"}
_EVIDENCE_PAYLOAD = {"question_id", "requirement_ref", "evidence_id", "sha256"}
_OPERATION_PAYLOADS = {
    "EVIDENCE_CONTENT_REVIEW": _EVIDENCE_PAYLOAD,
    "EVIDENCE_ACCEPTANCE": _EVIDENCE_PAYLOAD | _REVIEW_LINK | {"reviewer"},
    "FINDING_DISPOSITION": _FINDING_SUBJECT,
}
_OUTCOMES = ("SUPPORTED", "UNSUPPORTED", "UNRESOLVED", "NOT_APPLICABLE")
_GATE_IDS = tuple(f"FG{i:02}" for i in range(1, 15))


def _closed(row, keys, label):
    if not isinstance(row, dict):
        raise WorkflowError("invalid_scenario_object", (label,))
    missing, unknown = keys - row.keys(), row.keys() - keys
    if missing or unknown:
        raise WorkflowError("invalid_scenario_fields", (label, sorted(missing), sorted(unknown)))


def _indexed(rows, key, keys):
    if not isinstance(rows, list):
        raise WorkflowError("invalid_scenario_list", (key,))
    index = {}
    for row in rows:
        _closed(row, keys, key)
        identifier = row[key]
        if not isinstance(identifier, str) or not identifier or identifier in index:
            raise WorkflowError("invalid_or_duplicate_scenario_identity", (key, identifier))
        index[identifier] = row
    return index


def _scope(authority, request):
    data = authority["scope"]
    _closed(data, {field.name for field in fields(Scope)}, "scope")
    context = authority["context"]
    _closed(context, {
        "context_revision_id", "evidence_snapshot", "external_policy_commitment",
        "organisation", "scope", "service",
    }, "context")
    if (raw_digest(canonical_bytes(context)) != data["context_digest"]
            or context["context_revision_id"] != data["context_revision_id"]
            or context["organisation"] != request["organisation"]
            or data["assessment_id"] != request["assessment_id"]):
        raise WorkflowError("scenario_scope_mismatch")
    heads = data["applicability_heads"]
    if (not isinstance(heads, list)
            or any(not isinstance(pair, list) or len(pair) != 2
                   or any(not isinstance(value, str) for value in pair) for pair in heads)
            or len({pair[0] for pair in heads}) != len(heads)):
        raise WorkflowError("invalid_scenario_applicability_heads")
    return Scope(**{**data, "applicability_heads": tuple(tuple(pair) for pair in heads)})


def _approvals(authority):
    pin_data = authority["authority_pin"]
    _closed(pin_data, {field.name for field in fields(AuthorityPin)}, "authority_pin")
    pin = AuthorityPin(**pin_data)
    snapshot = canonical_bytes(authority["snapshot"])
    now, encoding = authority["now"], authority["snapshot_encoding"]
    if encoding != "json":
        raise WorkflowError("invalid_scenario_snapshot_encoding")
    verify_authority(snapshot, expected=pin, now=now, encoding=encoding)
    rows = authority["approvals"]
    if not isinstance(rows, dict):
        raise WorkflowError("invalid_scenario_approvals")
    context_fields = {field.name for field in fields(TrustedAuthorization)} - {
        "now", "snapshot_data", "authority_pin", "snapshot_encoding",
    }
    approvals = {}
    for identifier, row in rows.items():
        _closed(row, context_fields | {"operation"}, "approval")
        _closed(row["subject"], {field.name for field in fields(SubjectBinding)}, "subject")
        subject = SubjectBinding(**row["subject"])
        if identifier != row["authorization_id"]:
            raise WorkflowError("scenario_approval_identity_mismatch", (identifier,))
        operation = row["operation"]
        if subject.subject_type in ("ASSESSMENT_PLAN", "APPLICABILITY_DECISION"):
            if operation is not None:
                raise WorkflowError("unexpected_scenario_operation", (identifier,))
        elif isinstance(subject.subject_type, str) and subject.subject_type in _OPERATION_PAYLOADS:
            _closed(operation, {
                "action", "actor", "assessment_id", "at", "basis_refs", "outcome",
                "payload", "plan_revision_id", "rationale", "replacement", "target_id",
            }, "operation")
            _closed(operation["payload"], _OPERATION_PAYLOADS[subject.subject_type], "operation payload")
        else:
            raise WorkflowError("unknown_scenario_subject_type", (identifier,))
        context = {key: row[key] for key in context_fields - {"subject"}}
        approvals[identifier] = FinalApproval(
            TrustedAuthorization(
                **context, now=now, snapshot_data=snapshot, authority_pin=pin,
                snapshot_encoding=encoding, subject=subject,
            ),
            None if operation is None else canonical_bytes(operation),
        )
    return approvals


def _intent(row, outcomes):
    basis, replacement = row["basis_refs"], row["replacement"]
    if (row["decision"] not in outcomes
            or any(not isinstance(row[key], str) or not row[key] for key in
                   ("authorization_id", "actor", "at", "rationale"))
            or not isinstance(basis, list) or not basis
            or any(not isinstance(value, str) or not value for value in basis)
            or len(set(basis)) != len(basis)
            or (replacement is not None and (
                not isinstance(replacement, list) or len(replacement) != 2
                or any(not isinstance(value, str) or not value for value in replacement)
            ))):
        raise WorkflowError("invalid_scenario_intent", (row["authorization_id"],))
    return HumanDecision(
        **{key: row[key] for key in _INTENT - {"basis_refs", "replacement"}},
        basis_refs=tuple(basis), replacement=None if replacement is None else tuple(replacement),
    )


def _request(data, scope, provider, configured, approvals, now):
    verify_identities(PLAN, data["plan"])
    manifest = require_contract("evidence_manifest", data["manifest"])
    if not isinstance(data["applicability"], list) or not isinstance(data["authorizations"], dict):
        raise WorkflowError("invalid_scenario_request_records")
    for row in data["applicability"]:
        verify_identities(APPLICABILITY, row)
    for identifier, row in data["authorizations"].items():
        verify_identities(AUTH, row)
        if identifier != row["authorization_record_id"]:
            raise WorkflowError("scenario_authorization_identity_mismatch", (identifier,))
    mappings = {
        row["mapping_id"]: (row["question_id"], row["evidence_id"])
        for question in provider.spec.questions
        for row in build_mappings(scope.assessment_id, question, now, active=True)
    }
    reviews = _indexed(data["reviews"], "mapping_id", _INTENT | _MAPPING)
    acceptances = _indexed(data["acceptances"], "mapping_id", _INTENT | _MAPPING | _REVIEW_LINK)
    dispositions = _indexed(
        data["dispositions"], "finding_id", _INTENT | {"finding_id", "question_id", "subject"},
    )
    review_intents = {key: _intent(row, ("REVIEWED",)) for key, row in reviews.items()}
    acceptance_intents = {key: _intent(row, ("ACCEPTED", "REJECTED")) for key, row in acceptances.items()}
    disposition_intents = {
        key: _intent(row, ("ACCEPTED", "REJECTED", "MODIFIED")) for key, row in dispositions.items()
    }
    for index in (reviews, acceptances):
        for identifier, row in index.items():
            expected = (row["question_id"], row["evidence_id"])
            configured_id = row["configured_mapping_id"]
            if (not isinstance(configured_id, str) or mappings.get(identifier) != expected
                    or configured.get(configured_id) != expected):
                raise WorkflowError("scenario_mapping_mismatch", (identifier,))
    for identifier, row in acceptances.items():
        review = review_intents.get(identifier)
        approval = approvals.get(review.authorization_id) if review is not None else None
        if (approval is None or row["review_authorization_id"] != review.authorization_id
                or row["review_revision_id"] != approval.context.subject.revision_id):
            raise WorkflowError("scenario_review_link_mismatch", (identifier,))
    for identifier, row in dispositions.items():
        _closed(row["subject"], _FINDING_SUBJECT, "finding subject")
        approval = approvals.get(disposition_intents[identifier].authorization_id)
        approved = parse_json(approval.operation)["payload"] if approval and approval.operation else None
        if row["question_id"] != row["subject"]["question_id"] or row["subject"] != approved:
            raise WorkflowError("scenario_finding_link_mismatch", (identifier,))
    return DraftRequest(
        run_id=data["run_id"], plan=data["plan"], manifest=manifest,
        applicability=tuple(data["applicability"]),
        authorizations={key: canonical_bytes(row) for key, row in data["authorizations"].items()},
        reviews=review_intents, acceptances=acceptance_intents, dispositions=disposition_intents,
    )


def _validate_expected(expected, provider):
    _closed(expected, _EXPECTED, "expected")
    questions = provider.spec.questions
    for key, coverage in (
        ("question_outcomes", {q.question_id for q in questions}),
        ("clause_outcomes", {q.requirement_ref for q in questions}),
    ):
        _closed(expected[key], coverage, key)
        if any(outcome not in _OUTCOMES for outcome in expected[key].values()):
            raise WorkflowError("invalid_expected_outcome", (key,))
    findings = _indexed(expected["findings"], "finding_id", {"finding_id", "question_id", "outcome", "disposition"})
    for row in findings.values():
        if (not isinstance(row["question_id"], str)
                or expected["question_outcomes"].get(row["question_id"]) != row["outcome"]
                or row["outcome"] not in ("UNRESOLVED", "UNSUPPORTED")
                or row["disposition"] not in ("PENDING", "ACCEPTED", "MODIFIED", "REJECTED")):
            raise WorkflowError("invalid_expected_finding", (row["finding_id"],))
    gate_ids = expected["failed_gate_ids"]
    if (not isinstance(gate_ids, list) or any(gate not in _GATE_IDS for gate in gate_ids)
            or len(set(gate_ids)) != len(gate_ids)):
        raise WorkflowError("invalid_expected_gates")
    state = tuple(expected[key] for key in (
        "workflow_state", "report_status", "finalization_eligibility", "publication_status",
    ))
    if state not in (
        ("COMPLETED", "FINAL", "ELIGIBLE", "VERIFIED_COMMITTED"),
        ("BLOCKED", "DRAFT", "NOT_ELIGIBLE", None),
    ):
        raise WorkflowError("invalid_expected_scenario_state", state)


def _check_result(result, expected):
    if result.report is None or result.finalization is None:
        raise WorkflowError("scenario_workflow_failed", (result.state, result.reason, result.publication_status))
    report = result.report
    atomic = {row["question_id"]: row["outcome"] for row in report["atomic"]}
    if len(atomic) != len(report["atomic"]) or atomic.keys() != expected["question_outcomes"].keys():
        raise WorkflowError("unexpected_scenario_coverage")
    for question, outcome in expected["question_outcomes"].items():
        if atomic[question] != outcome:
            raise WorkflowError("unexpected_scenario_outcome", (question, outcome, atomic[question]))
    findings = [
        {**{key: row[key] for key in ("finding_id", "question_id", "disposition")},
         "outcome": atomic[row["question_id"]]}
        for row in report["findings"]
    ]
    actual = {
        "workflow_state": result.state,
        "report_status": report["report_state"]["status"],
        "finalization_eligibility": result.finalization["eligibility"],
        "publication_status": result.publication_status,
        "failed_gate_ids": sorted(row["gate_id"] for row in result.gate_results if row["status"] != "PASS"),
        "findings": sorted(findings, key=lambda row: row["finding_id"]),
        "clause_outcomes": report["requirements"],
    }
    expected = dict(expected, findings=sorted(expected["findings"], key=lambda row: row["finding_id"]),
                    failed_gate_ids=sorted(expected["failed_gate_ids"]))
    for key, value in actual.items():
        if value != expected[key]:
            raise WorkflowError("unexpected_scenario_result", (key, expected[key], value, result.reason))
    if tuple(row["gate_id"] for row in result.gate_results) != _GATE_IDS:
        raise WorkflowError("unexpected_scenario_gate_coverage")
    if actual["report_status"] == "FINAL":
        commit = result.trace["entries"][-1]
        if (result.receipt is None or commit["event_type"] != "OUTPUT_COMMITTED"
                or commit["result_digest"] != result.receipt["receipt_digest"]):
            raise WorkflowError("scenario_publication_not_verified")
    elif result.receipt is not None:
        raise WorkflowError("unexpected_scenario_receipt")


def _existing_bytes(path):
    facts = path.lstat()
    if (not stat.S_ISREG(facts.st_mode) or facts.st_nlink != 1
            or getattr(facts, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
        raise WorkflowError("unsafe_scenario_diagnostic", (path.name,))
    return path.read_bytes()


def _export_result(target, request, result):
    if result.receipt is not None:
        path = target.with_name(target.name + ".postcommit-trace.json")
        content = canonical_bytes(result.trace)
        try:
            with path.open("xb") as handle:
                handle.write(content)
        except FileExistsError:
            if _existing_bytes(path) != content:
                raise WorkflowError("conflicting_scenario_diagnostic", (path.name,)) from None
        return
    documents = {
        "report.json": {key: list(value) if isinstance(value, tuple) else value
                        for key, value in result.report.items()},
        "evidence-manifest.json": request.manifest,
        "execution-events.json": list(result.events),
        "workflow-trace.json": result.trace,
        "finalization-record.json": result.finalization,
    }
    contents = {name: canonical_bytes(value) for name, value in documents.items()}
    try:
        target.mkdir()
    except FileExistsError:
        facts = target.lstat()
        if (not stat.S_ISDIR(facts.st_mode)
                or getattr(facts, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or {path.name for path in target.iterdir()} != contents.keys()
                or any(_existing_bytes(target / name) != data for name, data in contents.items())):
            raise WorkflowError("conflicting_scenario_destination", (target.name,)) from None
        return
    for name, data in contents.items():
        with (target / name).open("xb") as handle:
            handle.write(data)


def run_scenario(scenario_id: str, *, output_root: Path, scenario_root: Path = SCENARIO_ROOT) -> FinalResult:
    """Run one known pack at an existing controlled output root and check its result."""
    return replay_scenario(
        scenario_id, scenario_ids=SCENARIO_IDS, output_root=output_root, scenario_root=scenario_root,
        load_provider=Clause05Provider, load_configured_mappings=_configured_mappings,
        provider_digest=PROVIDER_DIGEST, policy_digest=POLICY_DIGEST,
    )


def _configured_mappings():
    return {
        row["mapping_id"]: (row["question_id"], source_evidence_id(row["evidence_id"]))
        for row in load_evidence_map()["mappings"]
    }


def replay_scenario(scenario_id, *, scenario_ids, output_root, scenario_root, load_provider,
                    load_configured_mappings, provider_digest, policy_digest):
    """Replay and verify the records of a single synthetic portfolio scenario."""
    if scenario_id not in scenario_ids:
        raise WorkflowError("unknown_scenario", (scenario_id,))
    data = parse_json((scenario_root / f"{scenario_id}.json").read_bytes())
    authority = parse_json((scenario_root / f"{scenario_id}.authority.json").read_bytes())
    _closed(data, _REQUEST, "request")
    _closed(authority, _AUTHORITY, "authority")
    for record in (data, authority):
        if (record["schema_version"], record["scenario_id"]) != ("1.0.0", scenario_id):
            raise WorkflowError("invalid_scenario_identity", (scenario_id,))
    if (authority["policy_profile"], authority["policy_digest"], authority["provider_descriptor_digest"]) != (
        "S56", policy_digest, provider_digest,
    ):
        raise WorkflowError("scenario_trust_pin_mismatch")
    if authority["external_dependencies"] != []:
        raise WorkflowError("unsupported_scenario_external_dependencies")
    provider = load_provider()
    registry = ProviderRegistry([(provider, provider_digest)])
    _validate_expected(data["expected"], provider)
    scope = _scope(authority, data)
    approvals = _approvals(authority)
    request = _request(data, scope, provider, load_configured_mappings(), approvals, authority["now"])
    template = authority["destination"]
    _closed(template, {
        "schema_version", "destination_id", "assessment_id", "approved_plan_revision_id",
        "run_id", "relative_directory",
    }, "destination")
    if template["relative_directory"] != scenario_id:
        raise WorkflowError("scenario_destination_mismatch")
    binding = dict(template, resolved_root=str(output_root.resolve(strict=True)))
    destination = Destination(
        canonical_bytes(binding), "REV-" + framed_digest("OUTPUT_DESTINATION_BINDING", binding),
    )
    _, _, target = destination.verify(
        assessment_id=scope.assessment_id, approved_plan_revision_id=scope.plan_revision_id, run_id=request.run_id,
    )
    policy = files("governance").joinpath("generic_workflow_policy_s56.yaml").read_bytes()
    gateway = AuthorizationGateway(
        policy_profile="S56", expected_policy_digest=policy_digest, policy_bytes=policy,
        trust_context=lambda: None,
    )
    engine = FinalWorkflow(
        gateway=gateway, registry=registry, scope=scope, resolve_approval=approvals.get,
        evidence_root=scenario_root, destination=destination, policy_bytes=policy,
        finalization_record_id=authority["finalization_record_id"],
    )
    result = engine.run(request, now=authority["now"])
    _check_result(result, data["expected"])
    _export_result(target, request, result)
    return result
