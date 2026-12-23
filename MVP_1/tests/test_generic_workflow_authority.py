"""S2 verification of independent demonstration authority inputs."""

from copy import deepcopy
from dataclasses import replace
import json

import pytest
import yaml

from agentic_assessment.generic_workflow.authority_intake import AuthorityPin, verify_authority
from agentic_assessment.generic_workflow.canonicalization import WorkflowError
from agentic_assessment.generic_workflow.records import projection_digest
from test_generic_workflow_contracts import populated_records

START = "2026-12-15T14:00:00.000000Z"
NOW = "2026-12-15T14:30:00.000000Z"
END = "2026-12-15T15:00:00.000000Z"
BEFORE = "2026-12-15T13:59:59.000000Z"


def pin_snapshot(record):
    record["snapshot_digest"] = projection_digest("DP04", record)
    return AuthorityPin(record["authority_registry_id"], record["authority_snapshot_id"],
                        record["revision"], record["snapshot_digest"])


@pytest.fixture
def authority():
    snapshot = populated_records()["AUTHORITY_SNAPSHOT"]
    snapshot["effective_until"] = END
    for assignment in snapshot["role_assignments"]:
        assignment["effective_until"] = END
    return snapshot, pin_snapshot(snapshot)


@pytest.mark.parametrize("encoding", ["json", "yaml"])
def test_current_snapshot_from_independent_pin(authority, encoding):
    snapshot, pin = authority
    data = json.dumps(snapshot) if encoding == "json" else yaml.safe_dump(snapshot)
    assert verify_authority(data, expected=pin, now=NOW, encoding=encoding) == snapshot


@pytest.mark.parametrize("field,value,reason", [
    ("registry_id", "OTHER", "authority_registry_mismatch"),
    ("snapshot_id", "OTHER", "untrusted_authority_snapshot"),
    ("revision", 2, "stale_authority_revision"),
    ("snapshot_digest", "9" * 64, "untrusted_authority_snapshot"),
    ("snapshot_digest", "", "missing_authority_pin"),
])
def test_pinned_identity_disagreement(authority, field, value, reason):
    snapshot, pin = authority
    with pytest.raises(WorkflowError, match=reason):
        verify_authority(json.dumps(snapshot), expected=replace(pin, **{field: value}), now=NOW)


def test_mutation_and_self_asserted_digest_fail(authority):
    snapshot, original = authority
    altered = deepcopy(snapshot)
    altered["source_reference"] = "Different evidence"
    with pytest.raises(WorkflowError, match="digest_mismatch"):
        verify_authority(json.dumps(altered), expected=original, now=NOW)
    pin_snapshot(altered)
    with pytest.raises(WorkflowError, match="untrusted_authority_snapshot"):
        verify_authority(json.dumps(altered), expected=original, now=NOW)
    with pytest.raises(WorkflowError, match="missing_authority_pin"):
        verify_authority(json.dumps(altered), expected=None, now=NOW)


@pytest.mark.parametrize("instant", [BEFORE, END])
def test_effective_interval_is_half_open(authority, instant):
    snapshot, pin = authority
    with pytest.raises(WorkflowError, match="authority_not_effective"):
        verify_authority(json.dumps(snapshot), expected=pin, now=instant)


def test_invalid_trusted_timestamp(authority):
    snapshot, pin = authority
    with pytest.raises(WorkflowError, match="invalid_trusted_time"):
        verify_authority(json.dumps(snapshot), expected=pin, now="2026-02-30T00:00:00.000000Z")


@pytest.mark.parametrize("encoding,data,reason", [
    ("json", r'{"x":1,"\u0078":2}', "duplicate_json_key"),
    ("yaml", "principals: [{id: A, id: B}]", "duplicate_yaml_key"),
    ("yaml", "x: &value [A]\ny: *value", "yaml_alias_or_anchor"),
    ("yaml", "false: x", "non_string_yaml_key"),
    ("yaml", "object: !!python/object:tests.Nope {}", "invalid_yaml"),
])
def test_document_rejection_before_mapping(authority, encoding, data, reason):
    _, pin = authority
    with pytest.raises(WorkflowError, match=reason):
        verify_authority(data, expected=pin, now=NOW, encoding=encoding)


def test_only_demonstration_assurance_is_supported(authority):
    snapshot, _ = authority
    snapshot["assurance_classification"] = "CONTROLLED_EXTERNAL_AUTHORITY"
    pin = pin_snapshot(snapshot)
    with pytest.raises(WorkflowError, match="unsupported_assurance"):
        verify_authority(json.dumps(snapshot), expected=pin, now=NOW)
