"""S2 policy isolation, human authorization and process-local replay."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from dataclasses import replace
from importlib.resources import files
import json
import shutil

import pytest
import yaml

from agentic_assessment.generic_workflow.authorization_gateway import (
    AuthorizationGateway, SubjectBinding, TrustedAuthorization,
)
from agentic_assessment.generic_workflow.canonicalization import WorkflowError
from agentic_assessment.generic_workflow.records import projection_digest, raw_digest
from governance.config_loader import ConfigurationLoader
from governance.startup_validator import initialize_governance
from test_generic_workflow_authority import END, NOW, authority, pin_snapshot
from test_generic_workflow_revision import complete_records

POLICY_PIN = "3b6f71c732af927748f948aec8ea90cf118983ab0aa792bae789a03ce7e4c428"
GATEWAY = "generic_workflow.authorization_gateway"
RESOURCE = "HUMAN_AUTHORIZATION_RECORD"
NEW_ACTIONS = (
    "APPROVE_ASSESSMENT_PLAN", "CONFIRM_APPLICABLE",
    "RECORD_UNDETERMINED_APPLICABILITY", "RECORD_EVIDENCE_CONTENT_REVIEW",
)
LEGACY = tuple(
    (row["component_id"], row["resource"])
    for row in ConfigurationLoader().load().permission_matrix["permissions"]
)


def policy_bytes():
    return files("governance").joinpath("generic_workflow_policy.yaml").read_bytes()


def gateway_for_policy(policy):
    raw = yaml.safe_dump(policy).encode()
    return AuthorizationGateway(expected_policy_digest=raw_digest(raw), trust_context=lambda: None,
                                policy_bytes=raw)


def subject(record):
    return SubjectBinding(record["action"], record["assessment_id"], record["subject_type"],
                          record["subject_id"], record["subject_revision_id"], record["subject_digest"])


def context(authority, record, **overrides):
    pin = pin_snapshot(authority)
    return replace(TrustedAuthorization(
        now=NOW, snapshot_data=json.dumps(authority).encode(), authority_pin=pin,
        subject=subject(record), authorization_id=record["authorization_record_id"],
        authorization_digest=projection_digest("DP10", record, record_type="HUMAN_AUTHORIZATION_RECORD"),
        originator_id=record["originator_principal_id"],
    ), **overrides)


@pytest.fixture
def approval(authority):
    snapshot, _ = authority
    record = complete_records()["HUMAN_AUTHORIZATION_RECORD"]
    record["valid_until"] = END
    snapshot["role_assignments"][0]["assignment_id"] = "ASSIGN-1"
    snapshot["independence_rules"][0]["action"] = record["action"]
    return snapshot, record


def gateway(trust):
    return AuthorizationGateway(expected_policy_digest=POLICY_PIN, trust_context=trust)


@pytest.mark.parametrize("action", NEW_ACTIONS)
@pytest.mark.parametrize("component,resource", LEGACY)
def test_legacy_denials_stay_denied(component, resource, action):
    runtime = initialize_governance()
    result = runtime.policy_enforcer.evaluate(component_id=component, resource=resource, action=action)
    assert result.decision.value == "DENY"
    assert result.approval_rule_id is None


def test_legacy_loader_ignores_isolated_policy(tmp_path):
    source = ConfigurationLoader().governance_root
    copy = tmp_path / "governance"
    shutil.copytree(source, copy)
    (copy / "generic_workflow_policy.yaml").write_text("invalid: [")
    original = initialize_governance(source).configuration
    independent = initialize_governance(copy).configuration
    assert original == independent
    assert [row["rule_id"] for row in independent.human_approval_rules["rules"]] == [
        f"HAR-{index:03}" for index in range(1, 7)
    ]


def test_policy_pin_and_substitution():
    raw = policy_bytes()
    assert gateway(lambda: None)
    assert AuthorizationGateway(expected_policy_digest=POLICY_PIN, trust_context=lambda: None,
                                policy_bytes=raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    with pytest.raises(WorkflowError, match="untrusted_policy"):
        AuthorizationGateway(expected_policy_digest=POLICY_PIN, trust_context=lambda: None,
                             policy_bytes=raw + b"# substituted\n")
    with pytest.raises(WorkflowError, match="missing_policy_pin"):
        AuthorizationGateway(expected_policy_digest="", trust_context=lambda: None)


@pytest.mark.parametrize("raw,reason", [
    (b"key: 1\nkey: 2\n", "duplicate_yaml_key"),
    (b"key: 1\n", "invalid_policy_structure"),
])
def test_invalid_policy_even_with_a_pin(raw, reason):
    with pytest.raises(WorkflowError, match=reason):
        AuthorizationGateway(expected_policy_digest=raw_digest(raw), trust_context=lambda: None,
                             policy_bytes=raw)


@pytest.mark.parametrize("mutation,reason", [
    ("duplicate", "duplicate_policy_entry"), ("rule", "invalid_policy_rule"),
    ("resource", "invalid_policy_resource"), ("outside_scope", "invalid_policy_action"),
])
def test_policy_inventory_and_rule_constraints(mutation, reason):
    policy = yaml.safe_load(policy_bytes())
    if mutation == "duplicate":
        policy["permissions"].append(deepcopy(policy["permissions"][0]))
    elif mutation == "rule":
        policy["rules"][0]["minimum_approvals"] = 2
    elif mutation == "resource":
        policy["permissions"][0]["resource"] = "OTHER"
    else:
        policy["components"][0]["allowed_actions"].append("RUN_WORKFLOW")
    with pytest.raises(WorkflowError, match=reason):
        gateway_for_policy(policy)


@pytest.mark.parametrize("component,resource,action,reason", [
    ("other.component", RESOURCE, "VALIDATE_HUMAN_AUTHORIZATION", "unknown_component"),
    (GATEWAY, "OTHER_RESOURCE", "VALIDATE_HUMAN_AUTHORIZATION", "resource_mismatch"),
    (GATEWAY, RESOURCE, "APPROVE_ASSESSMENT_PLAN", "action_not_allowed"),
    (GATEWAY, RESOURCE, "CALL_EXTERNAL_MODEL", "explicit_deny"),
    (GATEWAY, RESOURCE, "OVERRIDE_POLICY_DECISION", "legacy_override_excluded"),
])
def test_operation_checks(component, resource, action, reason):
    check = gateway(lambda: None)
    assert check.check_operation(component_id=GATEWAY, resource=RESOURCE,
                                 action="VALIDATE_HUMAN_AUTHORIZATION").permitted
    decision = check.check_operation(component_id=component, resource=resource, action=action)
    assert not decision.permitted and decision.reason == reason


@pytest.mark.parametrize("change,reason", [
    ("disabled", "disabled_component"), ("registry_only", "permission_disagreement"),
    ("matrix_only", "permission_disagreement"), ("deny", "explicit_deny"),
])
def test_registry_matrix_intersection(change, reason):
    policy = yaml.safe_load(policy_bytes())
    component, matrix = policy["components"][1], policy["permissions"][1]
    action = "VALIDATE_HUMAN_AUTHORIZATION"
    if change == "disabled":
        component["enabled"] = False
    elif change == "registry_only":
        matrix["allowed_actions"].remove(action)
    elif change == "matrix_only":
        component["allowed_actions"].remove(action)
    else:
        matrix["denied_actions"].append(action)
    result = gateway_for_policy(policy).check_operation(component_id=GATEWAY, resource=RESOURCE, action=action)
    assert not result.permitted and result.reason == reason


def test_human_check_and_consumption_are_separate(approval):
    snapshot, record = approval
    trusted = context(snapshot, record)
    auth = gateway(lambda: trusted)
    raw = json.dumps(record)
    assert auth.check_human(raw, subject=trusted.subject).reason == "human_authorized"
    assert auth.consume(raw, subject=trusted.subject).reason == "consumed"
    replay = auth.consume(yaml.safe_dump(record), subject=trusted.subject, encoding="yaml")
    assert replay.permitted and replay.replay and replay.reason == "already_consumed"


@pytest.mark.parametrize("mutation,reason", [
    ("forged_principal", "inactive_or_unknown_principal"),
    ("wrong_assignment", "invalid_assignment"), ("wrong_role", "role_or_scope_mismatch"),
    ("wrong_scope", "role_or_scope_mismatch"), ("provider_not_established", "role_or_scope_mismatch"),
    ("assignment_future", "assignment_not_effective"), ("assignment_expired", "assignment_not_effective"),
    ("future", "authorization_not_effective"), ("expired", "authorization_not_effective"),
    ("authorization_revoked", "authorization_revoked"), ("principal_revoked", "principal_revoked"),
    ("assignment_revoked", "assignment_revoked"), ("human_denied", "human_denied"),
    ("independence_violation", "independence_violation"), ("unresolved_independence", "unresolved_independence"),
    ("missing_rule", "missing_independence_policy"), ("wrong_snapshot", "snapshot_binding_mismatch"),
    ("originator_substitution", "unresolved_originator"),
])
def test_human_authorization_failure_reasons(approval, mutation, reason):
    snapshot, record = approval
    person = record["approvals"][0]
    assignment = snapshot["role_assignments"][0]
    rule = snapshot["independence_rules"][0]
    overrides = {}
    if mutation == "forged_principal":
        person["principal_id"] = "FORGED"
    elif mutation == "wrong_assignment":
        person["role_assignment_id"] = "ASG-2"
    elif mutation == "wrong_role":
        assignment["role"] = "EVIDENCE_OWNER"
    elif mutation == "wrong_scope":
        assignment["scope_id"] = "ASM-OTHER"
    elif mutation == "provider_not_established":
        assignment["scope_type"] = "PROVIDER"
    elif mutation == "assignment_future":
        assignment["effective_from"] = NOW
    elif mutation == "assignment_expired":
        assignment["effective_until"] = NOW
    elif mutation == "future":
        record["issued_at"] = "2026-12-15T14:40:00.000000Z"
    elif mutation == "expired":
        record["valid_until"] = NOW
    elif mutation.endswith("_revoked"):
        target, identifier = {
            "authorization_revoked": ("AUTHORIZATION", record["authorization_record_id"]),
            "principal_revoked": ("PRINCIPAL", person["principal_id"]),
            "assignment_revoked": ("ROLE_ASSIGNMENT", person["role_assignment_id"]),
        }[mutation]
        snapshot["revocations"].append(dict(revocation_id="REVOKED", target_type=target,
            target_id=identifier, effective_at=NOW, reason="Synthetic revocation", source_reference="Log"))
    elif mutation == "human_denied":
        record["decision"] = "DENIED"
    elif mutation in {"independence_violation", "unresolved_independence"}:
        rule["distinct_from_content_reviewer"] = True
        if mutation == "independence_violation":
            overrides["content_reviewer_id"] = person["principal_id"]
    elif mutation == "missing_rule":
        snapshot["independence_rules"] = []
    elif mutation == "wrong_snapshot":
        record["authority_snapshot_id"] = "OLD"
    elif mutation == "originator_substitution":
        overrides["originator_id"] = "OTHER"
    trusted = context(snapshot, record, **overrides)
    result = gateway(lambda: trusted).consume(json.dumps(record), subject=trusted.subject)
    assert not result.permitted and result.reason == reason


@pytest.mark.parametrize("field,value", [
    ("approvals", []), ("action", "OVERRIDE_POLICY_DECISION"), ("approval_rule_id", "HAR-006"),
    ("originator_principal_id", "HUM-1"),
])
def test_invalid_or_self_approved_records(approval, field, value):
    snapshot, record = approval
    trusted = context(snapshot, record)
    record[field] = value
    assert not gateway(lambda: trusted).consume(json.dumps(record), subject=trusted.subject).permitted


def test_duplicate_approvals_keys_and_forged_record(approval):
    snapshot, record = approval
    trusted = context(snapshot, record)
    auth = gateway(lambda: trusted)
    duplicate = dict(record, approvals=record["approvals"] * 2)
    assert auth.check_human(json.dumps(duplicate), subject=trusted.subject).reason == "duplicate_key"
    assert auth.check_human('{"decision":"DENIED","decision":"APPROVED"}',
                            subject=trusted.subject).reason == "duplicate_json_key"
    assert auth.check_human("decision: DENIED\ndecision: APPROVED", encoding="yaml",
                            subject=trusted.subject).reason == "duplicate_yaml_key"
    forged = deepcopy(record)
    forged["approvals"][0]["rationale"] = "Substituted rationale"
    assert auth.check_human(json.dumps(forged), subject=trusted.subject).reason == "untrusted_authorization"


@pytest.mark.parametrize("field,altered", [("revision_id", "SUPERSEDED"), ("digest", "b" * 64)])
def test_stale_request_and_incorrect_record_subject(approval, field, altered):
    snapshot, record = approval
    trusted = context(snapshot, record)
    auth = gateway(lambda: trusted)
    request = replace(trusted.subject, **{field: altered})
    assert auth.consume(json.dumps(record), subject=request).reason == "untrusted_subject"
    changed = dict(record, **{f"subject_{field}": altered})
    assert auth.consume(json.dumps(changed), subject=trusted.subject).reason == "subject_binding_mismatch"


def test_missing_trust_context(approval):
    _, record = approval
    assert gateway(lambda: None).consume(json.dumps(record), subject=subject(record)).reason == "missing_trust_context"


def test_provider_scope_and_future_revocation(approval):
    snapshot, record = approval
    snapshot["role_assignments"][0].update(scope_type="PROVIDER", scope_id="PROVIDER-1")
    snapshot["revocations"].append(dict(revocation_id="FUTURE", target_type="AUTHORIZATION",
        target_id=record["authorization_record_id"], effective_at=END, reason="Future", source_reference="Log"))
    trusted = context(snapshot, record, provider_id="PROVIDER-1")
    assert gateway(lambda: trusted).consume(json.dumps(record), subject=trusted.subject).reason == "consumed"


def test_concurrent_replay_and_conflicting_reuse(approval):
    snapshot, record = approval
    latest = [context(snapshot, record)]
    auth = gateway(lambda: latest[0])
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(lambda _: auth.consume(json.dumps(record), subject=latest[0].subject), range(8)))
    assert all(result.permitted for result in results)
    assert sum(not result.replay for result in results) == 1
    changed = dict(record, subject_id="OTHER")
    latest[0] = context(snapshot, changed)
    assert auth.consume(json.dumps(changed), subject=latest[0].subject).reason == "conflicting_consumption"
    snapshot["revocations"].append(dict(revocation_id="REPLAY", target_type="AUTHORIZATION",
        target_id=record["authorization_record_id"], effective_at=NOW, reason="Effective", source_reference="Log"))
    latest[0] = context(snapshot, record)
    assert auth.consume(json.dumps(record), subject=latest[0].subject).reason == "authorization_revoked"

@pytest.mark.parametrize("rule_id,action,subject_type,role", [
    ("HAR-001", "ACCEPT_ASSESSMENT_FINDING", "FINDING_DISPOSITION", "INDEPENDENT_REVIEWER"),
    ("HAR-002", "MODIFY_ASSESSMENT_FINDING", "FINDING_DISPOSITION", "AI_GOVERNANCE_LEAD"),
    ("HAR-003", "REJECT_ASSESSMENT_FINDING", "FINDING_DISPOSITION", "INDEPENDENT_REVIEWER"),
    ("HAR-004", "CONFIRM_NOT_APPLICABLE", "APPLICABILITY_DECISION", "AIMS_OWNER"),
    ("HAR-005", "APPROVE_EVIDENCE_DECISION", "EVIDENCE_ACCEPTANCE", "EVIDENCE_OWNER"),
    ("HAR-007", "APPROVE_ASSESSMENT_PLAN", "ASSESSMENT_PLAN", "AIMS_OWNER"),
    ("HAR-008", "CONFIRM_APPLICABLE", "APPLICABILITY_DECISION", "AI_GOVERNANCE_LEAD"),
    ("HAR-009", "RECORD_UNDETERMINED_APPLICABILITY", "APPLICABILITY_DECISION", "AIMS_OWNER"),
    ("HAR-010", "RECORD_EVIDENCE_CONTENT_REVIEW", "EVIDENCE_CONTENT_REVIEW", "EVIDENCE_OWNER"),
])
def test_each_approved_rule(rule_id, action, subject_type, role, approval):
    snapshot, record = approval
    record.update(approval_rule_id=rule_id, action=action, subject_type=subject_type)
    snapshot["role_assignments"][0]["role"] = role
    snapshot["independence_rules"] = [dict(snapshot["independence_rules"][0], action=action)]
    trusted = context(snapshot, record)
    assert gateway(lambda: trusted).check_human(json.dumps(record), subject=trusted.subject).permitted


def test_evidence_acceptor_independence(approval):
    snapshot, record = approval
    snapshot["independence_rules"][0]["distinct_from_evidence_acceptor"] = True
    independent = context(snapshot, record, evidence_acceptor_id="HUM-2")
    assert gateway(lambda: independent).check_human(json.dumps(record), subject=independent.subject).permitted
    same_actor = replace(independent, evidence_acceptor_id="HUM-1")
    assert gateway(lambda: same_actor).check_human(json.dumps(record),
                                                  subject=same_actor.subject).reason == "independence_violation"


def test_verified_absence_of_originator_for_deterministic_subject(approval):
    snapshot, record = approval
    snapshot["independence_rules"] = [dict(snapshot["independence_rules"][0], action="CONFIRM_APPLICABLE")]
    record.update(action="CONFIRM_APPLICABLE", subject_type="APPLICABILITY_DECISION",
                  approval_rule_id="HAR-008", originator_principal_id=None)
    trusted = context(snapshot, record)
    assert gateway(lambda: trusted).check_human(json.dumps(record), subject=trusted.subject).reason == "unresolved_originator"
    verified = replace(trusted, deterministic_subject=True)
    assert gateway(lambda: verified).check_human(json.dumps(record), subject=verified.subject).permitted
