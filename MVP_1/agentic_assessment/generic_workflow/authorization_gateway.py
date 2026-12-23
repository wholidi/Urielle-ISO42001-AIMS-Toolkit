"""Isolated deterministic S2 policy and human authorization enforcement.

The integrator supplies policy pins and the current trust-context provider during
setup. Request callers supply only operation coordinates, subject claims and
record bytes. Trust providers are privileged demonstration inputs.
"""

from dataclasses import dataclass
from importlib.resources import files
import re
from threading import Lock
from typing import Callable

from .authority_intake import (
    AuthorityPin, DEMONSTRATION, _is_digest, _is_id, _parse_document, _within,
    verify_authority,
)
from .canonicalization import WorkflowError
from .records import projection_digest, raw_digest
from .validation import AUTH, validate_local

_GATEWAY = "generic_workflow.authorization_gateway"
_INTAKE = "generic_workflow.authority_intake"
_RESOURCE = "HUMAN_AUTHORIZATION_RECORD"
_OPERATIONS = {
    _GATEWAY: (_RESOURCE, {"VALIDATE_HUMAN_AUTHORIZATION", "CONSUME_HUMAN_AUTHORIZATION"}),
    _INTAKE: ("AUTHORITY_SNAPSHOT", {"VERIFY_AUTHORITY_SNAPSHOT"}),
}
_S34_OPERATIONS = {
    **_OPERATIONS,
    "generic_workflow.engine": ("DRAFT_ASSESSMENT", {
        "VALIDATE_GOVERNANCE",
        "SELECT_PROVIDER",
        "VERIFY_APPROVED_PLAN",
        "RESOLVE_APPLICABILITY",
        "BUILD_EVIDENCE_MAPPINGS",
        "VERIFY_EVIDENCE_INTEGRITY",
        "RECORD_CONTENT_REVIEW",
        "RECORD_EVIDENCE_ACCEPTANCE",
        "ASSESS_QUESTIONS",
        "AGGREGATE_REQUIREMENTS",
        "DERIVE_DRAFT_FINDINGS",
        "RECORD_FINDING_DISPOSITION",
        "ASSEMBLE_DRAFT",
    }),
}
_S56_OPERATIONS = {
    **_S34_OPERATIONS,
    "generic_workflow.finalization": ("FINALIZATION_CANDIDATE", {"FREEZE_INPUTS", "EVALUATE_GATES"}),
    "generic_workflow.publication": ("ASSESSMENT_OUTPUT", {
        "PREPARE_PUBLICATION", "INSTALL_PUBLICATION", "VERIFY_PUBLICATION",
    }),
}
_POLICY_PROFILES = {
    "S2": ("GENERIC_WORKFLOW_S2", "generic_workflow_policy.yaml", _OPERATIONS),
    "S34": ("GENERIC_WORKFLOW_S34", "generic_workflow_policy_s34.yaml", _S34_OPERATIONS),
    "S56": ("GENERIC_WORKFLOW_S56", "generic_workflow_policy_s56.yaml", _S56_OPERATIONS),
}
_OVERRIDE = "OVERRIDE_POLICY_DECISION"
_ACTION = re.compile(r"[A-Z][A-Z0-9_]{2,99}")
_LEAD = "AI_GOVERNANCE_LEAD"
_OWNER = "AIMS_OWNER"
_EVIDENCE = "EVIDENCE_OWNER"
_REVIEWER = "INDEPENDENT_REVIEWER"
_FINDING = "FINDING_DISPOSITION"
_APPLICABILITY = "APPLICABILITY_DECISION"
_RULES = {
    "HAR-001": ("ACCEPT_ASSESSMENT_FINDING", _FINDING, {_LEAD, _REVIEWER}),
    "HAR-002": ("MODIFY_ASSESSMENT_FINDING", _FINDING, {_LEAD, _REVIEWER}),
    "HAR-003": ("REJECT_ASSESSMENT_FINDING", _FINDING, {_LEAD, _REVIEWER}),
    "HAR-004": ("CONFIRM_NOT_APPLICABLE", _APPLICABILITY, {_OWNER, _LEAD}),
    "HAR-005": ("APPROVE_EVIDENCE_DECISION", "EVIDENCE_ACCEPTANCE", {_EVIDENCE, _LEAD}),
    "HAR-007": ("APPROVE_ASSESSMENT_PLAN", "ASSESSMENT_PLAN", {_OWNER, _LEAD}),
    "HAR-008": ("CONFIRM_APPLICABLE", _APPLICABILITY, {_OWNER, _LEAD}),
    "HAR-009": ("RECORD_UNDETERMINED_APPLICABILITY", _APPLICABILITY, {_OWNER, _LEAD}),
    "HAR-010": ("RECORD_EVIDENCE_CONTENT_REVIEW", "EVIDENCE_CONTENT_REVIEW", {_EVIDENCE, _LEAD}),
}
_NEW_RULES = {"HAR-007", "HAR-008", "HAR-009", "HAR-010"}


def _require(condition, reason):
    if not condition:
        raise WorkflowError(reason)


def _shape(row, fields):
    _require(type(row) is dict and set(row) == set(fields.split()), "invalid_policy_structure")


def _string_set(items, pattern):
    _require(type(items) is list and all(type(item) is str and pattern.fullmatch(item) for item in items),
             "invalid_policy_structure")
    _require(len(items) == len(set(items)), "duplicate_policy_entry")
    return frozenset(items)


def _index(rows, key, keys):
    _require(type(rows) is list, "invalid_policy_structure")
    result = {}
    for row in rows:
        _require(type(row) is dict and type(row.get(key)) is str, "invalid_policy_structure")
        value = row[key]
        _require(value not in result, "duplicate_policy_entry")
        result[value] = row
    _require(set(result) == keys, "invalid_policy_entries")
    return result


def _rule_index(rows):
    result = {}
    new = _index(rows, "rule_id", _NEW_RULES)
    legacy_data = files("governance").joinpath("human_approval_rules.yaml").read_bytes()
    legacy = _parse_document(legacy_data, "yaml")
    _require(legacy["self_approval_prohibited"] is True and legacy["approval_bypass_prohibited"] is True,
             "invalid_legacy_rules")
    legacy_ids = set(_RULES) - _NEW_RULES
    previous = _index([r for r in legacy["rules"] if r["rule_id"] != "HAR-006"], "rule_id", legacy_ids)
    for identifier, (action, subject_type, roles) in _RULES.items():
        if identifier in new:
            row = new[identifier]
            _shape(row, "rule_id action subject_type minimum_approvals allowed_approval_roles")
            _require(row["subject_type"] == subject_type, "invalid_policy_rule")
        else:
            row = previous[identifier]
            _require(row["approval_required"] is True and row["automated_approval_allowed"] is False
                     and row["reason_required"] is True and row["evidence_reference_required"] is True,
                     "invalid_legacy_rules")
        role_set = _string_set(row["allowed_approval_roles"], _ACTION)
        _require(row["action"] == action and role_set == roles and
                 type(row["minimum_approvals"]) is int and row["minimum_approvals"] == 1,
                 "invalid_policy_rule")
        result[action] = identifier, subject_type, role_set, row["minimum_approvals"]
    return result


def _load_policy(data, expected_digest, policy_id, operations):
    _require(_is_digest(expected_digest), "missing_policy_pin")
    _require(type(data) is bytes and raw_digest(data.replace(b"\r\n", b"\n")) == expected_digest, "untrusted_policy")
    policy = _parse_document(data, "yaml")
    _shape(policy, "schema_version policy_id assurance_classification components permissions rules")
    _require(policy["schema_version"] == "1.0.0" and policy["policy_id"] == policy_id
             and policy["assurance_classification"] == DEMONSTRATION, "invalid_policy_identity")
    registry = _index(policy["components"], "component_id", operations.keys())
    permissions = _index(policy["permissions"], "component_id", operations.keys())
    compiled = {}
    for component, (resource, actions) in operations.items():
        entry, matrix = registry[component], permissions[component]
        _shape(entry, "component_id enabled execution_mode allowed_actions denied_actions")
        _shape(matrix, "component_id resource allowed_actions denied_actions")
        _require(type(entry["enabled"]) is bool and entry["execution_mode"] == "DETERMINISTIC_ONLY",
                 "invalid_policy_component")
        _require(matrix["resource"] == resource, "invalid_policy_resource")
        registry_allow = _string_set(entry["allowed_actions"], _ACTION)
        matrix_allow = _string_set(matrix["allowed_actions"], _ACTION)
        _require(registry_allow <= actions and matrix_allow <= actions, "invalid_policy_action")
        denied = _string_set(entry["denied_actions"], _ACTION) | _string_set(matrix["denied_actions"], _ACTION)
        compiled[component] = entry["enabled"], resource, registry_allow, matrix_allow, denied
    return compiled, _rule_index(policy["rules"])


@dataclass(frozen=True)
class SubjectBinding:
    """Exact operation-independent WC02 subject coordinates."""

    action: str
    assessment_id: str
    subject_type: str
    subject_id: str
    revision_id: str
    digest: str


@dataclass(frozen=True)
class TrustedAuthorization:
    """Current independent evidence supplied by the integrator, outside request data."""

    now: str
    snapshot_data: bytes
    authority_pin: AuthorityPin
    subject: SubjectBinding
    authorization_id: str
    authorization_digest: str
    originator_id: str | None
    provider_id: str | None = None
    deterministic_subject: bool = False
    content_reviewer_id: str | None = None
    evidence_acceptor_id: str | None = None
    snapshot_encoding: str = "json"


@dataclass(frozen=True)
class Decision:
    """An explicit permit or fail-closed reason."""

    permitted: bool
    reason: str
    replay: bool = False


class AuthorizationGateway:
    """S2 verification and process-local consumption for controlled demonstration."""

    def __init__(self, *, expected_policy_digest: str,
                 trust_context: Callable[[], TrustedAuthorization | None],
                 policy_bytes: bytes | None = None, policy_profile: str = "S2"):
        _require(callable(trust_context), "missing_trust_provider")
        _require(type(policy_profile) is str and policy_profile in _POLICY_PROFILES,
                 "unknown_policy_profile")
        policy_id, resource, operations = _POLICY_PROFILES[policy_profile]
        if policy_bytes is None:
            policy_bytes = files("governance").joinpath(resource).read_bytes()
        self._permissions, self._rules = _load_policy(
            policy_bytes, expected_policy_digest, policy_id, operations,
        )
        self._policy_identity = policy_profile, expected_policy_digest
        self._trust_context = trust_context
        self._consumed = {}
        self._lock = Lock()

    @property
    def policy_identity(self):
        """Return the profile and trusted resource pin selected at setup."""
        return self._policy_identity

    def check_operation(self, *, component_id: str, resource: str, action: str) -> Decision:
        """Evaluate deterministic operation permission only."""
        if not all(type(value) is str for value in (component_id, resource, action)):
            return Decision(False, "invalid_operation")
        if action == _OVERRIDE:
            return Decision(False, "legacy_override_excluded")
        entry = self._permissions.get(component_id)
        if entry is None:
            return Decision(False, "unknown_component")
        enabled, expected_resource, registry_allow, matrix_allow, denied = entry
        if not enabled:
            return Decision(False, "disabled_component")
        if resource != expected_resource:
            return Decision(False, "resource_mismatch")
        if action in denied:
            return Decision(False, "explicit_deny")
        if (action in registry_allow) != (action in matrix_allow):
            return Decision(False, "permission_disagreement")
        if action not in registry_allow:
            return Decision(False, "action_not_allowed")
        return Decision(True, "operation_permitted")

    def check_human(self, record_bytes, *, subject: SubjectBinding, encoding: str = "json") -> Decision:
        """Validate a current human decision independently of consumption."""
        try:
            self._verify_human(record_bytes, subject, encoding)
        except WorkflowError as error:
            return Decision(False, error.code)
        return Decision(True, "human_authorized")

    def consume(self, record_bytes, *, subject: SubjectBinding, encoding: str = "json") -> Decision:
        """Consume once per gateway instance, with no cross-process or durable effects."""
        with self._lock:
            permission = self.check_operation(component_id=_GATEWAY, resource=_RESOURCE,
                                              action="CONSUME_HUMAN_AUTHORIZATION")
            if not permission.permitted:
                return permission
            try:
                identifier, digest = self._verify_human(record_bytes, subject, encoding)
            except WorkflowError as error:
                return Decision(False, error.code)
            fingerprint = subject, digest
            previous = self._consumed.get(identifier)
            if previous is not None:
                if previous != fingerprint:
                    return Decision(False, "conflicting_consumption")
                return Decision(True, "already_consumed", replay=True)
            self._consumed[identifier] = fingerprint
            return Decision(True, "consumed")

    def _verify_human(self, data, subject, encoding):
        for component, resource, action in (
            (_GATEWAY, _RESOURCE, "VALIDATE_HUMAN_AUTHORIZATION"),
            (_INTAKE, "AUTHORITY_SNAPSHOT", "VERIFY_AUTHORITY_SNAPSHOT"),
        ):
            operation = self.check_operation(component_id=component, resource=resource, action=action)
            _require(operation.permitted, operation.reason)
        try:
            context = self._trust_context()
        except (OSError, LookupError) as error:
            raise WorkflowError("trust_context_unavailable") from error
        _require(type(context) is TrustedAuthorization and type(context.subject) is SubjectBinding
                 and _is_id(context.authorization_id) and _is_digest(context.authorization_digest),
                 "missing_trust_context")
        _require(type(subject) is SubjectBinding and subject == context.subject, "untrusted_subject")
        snapshot = verify_authority(context.snapshot_data, expected=context.authority_pin,
                                    now=context.now, encoding=context.snapshot_encoding)
        record = _parse_document(data, encoding)
        validate_local(AUTH, record)
        claimed = SubjectBinding(record["action"], record["assessment_id"], record["subject_type"],
                                 record["subject_id"], record["subject_revision_id"], record["subject_digest"])
        _require(claimed == context.subject, "subject_binding_mismatch")
        identifier = record["authorization_record_id"]
        digest = projection_digest("DP10", record, record_type="HUMAN_AUTHORIZATION_RECORD")
        _require((identifier, digest) == (context.authorization_id, context.authorization_digest),
                 "untrusted_authorization")
        _require(record["authority_snapshot_id"] == snapshot["authority_snapshot_id"], "snapshot_binding_mismatch")
        _require(record["decision"] == "APPROVED", "human_denied")
        _require(_within(context.now, record["issued_at"], record["valid_until"])
                 and record["issued_at"] >= snapshot["effective_from"], "authorization_not_effective")
        rule = self._rules.get(record["action"])
        _require(rule is not None, "action_not_authorized")
        rule_id, subject_type, roles, minimum = rule
        _require((record["approval_rule_id"], record["subject_type"]) == (rule_id, subject_type), "rule_mismatch")
        self._verify_approvals(record, snapshot, context, roles, minimum)
        return identifier, digest

    @staticmethod
    def _verify_approvals(record, snapshot, context, roles, minimum):
        revoked = {(item["target_type"], item["target_id"]) for item in snapshot["revocations"]
                   if item["effective_at"] <= context.now}
        _require(("AUTHORIZATION", record["authorization_record_id"]) not in revoked, "authorization_revoked")
        _require(len(record["approvals"]) >= minimum, "insufficient_approvals")
        policy = next((item for item in snapshot["independence_rules"] if item["action"] == record["action"]), None)
        _require(policy is not None, "missing_independence_policy")
        originator = context.originator_id
        _require(originator == record["originator_principal_id"] and (
            _is_id(originator) or (originator is None and context.deterministic_subject is True)
        ), "unresolved_originator")
        excluded = {originator}
        # The trusted originator (if any) is always excluded by the global self-approval rule.
        for flag, identity in (
            ("distinct_from_content_reviewer", context.content_reviewer_id),
            ("distinct_from_evidence_acceptor", context.evidence_acceptor_id),
        ):
            if policy[flag]:
                _require(_is_id(identity), "unresolved_independence")
                excluded.add(identity)
        principals = {item["principal_id"]: item for item in snapshot["principals"]}
        assignments = {item["assignment_id"]: item for item in snapshot["role_assignments"]}
        scopes = {("ASSESSMENT", context.subject.assessment_id)}
        if _is_id(context.provider_id):
            scopes.add(("PROVIDER", context.provider_id))
        for approval in record["approvals"]:
            actor, assignment_id = approval["principal_id"], approval["role_assignment_id"]
            principal, assignment = principals.get(actor), assignments.get(assignment_id)
            _require(principal is not None and principal["status"] == "ACTIVE", "inactive_or_unknown_principal")
            _require(actor not in excluded, "independence_violation")
            _require(("PRINCIPAL", actor) not in revoked, "principal_revoked")
            _require(assignment is not None and assignment["principal_id"] == actor, "invalid_assignment")
            _require(("ROLE_ASSIGNMENT", assignment_id) not in revoked, "assignment_revoked")
            _require(assignment["role"] in roles and
                     (assignment["scope_type"], assignment["scope_id"]) in scopes, "role_or_scope_mismatch")
            _require(all(_within(instant, assignment["effective_from"], assignment["effective_until"])
                         for instant in (approval["approved_at"], context.now)), "assignment_not_effective")
