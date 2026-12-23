"""Verify demonstration authority at a caller-controlled trust boundary."""

from dataclasses import dataclass
from datetime import datetime
import re

import yaml

from .canonicalization import WorkflowError, check_json, parse_json
from .records import verify_identities
from .validation import SNAPSHOT

DEMONSTRATION = "CONTROLLED_DEMONSTRATION"
_ID = re.compile(r"[A-Za-z0-9_.:-]{1,160}")
_DIGEST = re.compile(r"[a-f0-9]{64}")
_TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}Z")


def _is_id(value):
    return type(value) is str and _ID.fullmatch(value) is not None


def _is_digest(value):
    return type(value) is str and _DIGEST.fullmatch(value) is not None


def _validate_time(value):
    try:
        if type(value) is str and _TIME.fullmatch(value):
            datetime.strptime(value, "%Y-%m-%dT%H:%M:%S.%fZ")
            return
    except ValueError:
        pass
    raise WorkflowError("invalid_trusted_time")


def _within(instant, start, end):
    return start <= instant and (end is None or instant < end)


class _StrictYamlLoader(yaml.SafeLoader):
    def compose_node(self, parent, index):
        event = self.peek_event()
        if isinstance(event, yaml.AliasEvent) or getattr(event, "anchor", None) is not None:
            raise WorkflowError("yaml_alias_or_anchor")
        return super().compose_node(parent, index)

    def construct_mapping(self, node, deep=False):
        if not isinstance(node, yaml.MappingNode):
            raise WorkflowError("invalid_yaml_mapping")
        result = {}
        for key_node, value_node in node.value:
            if key_node.tag != "tag:yaml.org,2002:str":
                raise WorkflowError("non_string_yaml_key")
            key = self.construct_object(key_node, deep=deep)
            if key in result:
                raise WorkflowError("duplicate_yaml_key", (key,))
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def _parse_document(data, encoding):
    if type(data) not in (str, bytes):
        raise WorkflowError("document_bytes_required")
    if encoding == "json":
        return parse_json(data)
    if encoding != "yaml":
        raise WorkflowError("unsupported_document_encoding")
    try:
        value = yaml.load(data.decode("utf-8") if type(data) is bytes else data,
                          Loader=_StrictYamlLoader)
    except (UnicodeError, yaml.YAMLError) as error:
        raise WorkflowError("invalid_yaml") from error
    check_json(value)
    return value


@dataclass(frozen=True)
class AuthorityPin:
    """Latest identity and digest established by the trusted integrator."""

    registry_id: str
    snapshot_id: str
    revision: int
    snapshot_digest: str


def verify_authority(data, *, expected: AuthorityPin, now: str, encoding: str = "json"):
    """Verify a WC06 payload against a separately established current pin and clock."""
    if (type(expected) is not AuthorityPin or not _is_id(expected.registry_id)
            or not _is_id(expected.snapshot_id) or type(expected.revision) is not int
            or not 1 <= expected.revision <= 2147483647
            or not _is_digest(expected.snapshot_digest)):
        raise WorkflowError("missing_authority_pin")
    _validate_time(now)
    snapshot = _parse_document(data, encoding)
    verify_identities(SNAPSHOT, snapshot)
    if snapshot["assurance_classification"] != DEMONSTRATION:
        raise WorkflowError("unsupported_assurance")
    if snapshot["authority_registry_id"] != expected.registry_id:
        raise WorkflowError("authority_registry_mismatch")
    if snapshot["revision"] != expected.revision:
        raise WorkflowError("stale_authority_revision")
    if (snapshot["authority_snapshot_id"] != expected.snapshot_id
            or snapshot["snapshot_digest"] != expected.snapshot_digest):
        raise WorkflowError("untrusted_authority_snapshot")
    if not _within(now, snapshot["effective_from"], snapshot["effective_until"]):
        raise WorkflowError("authority_not_effective")
    return snapshot
