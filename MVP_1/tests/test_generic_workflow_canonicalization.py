"""UR-C14N-1 conformance tests."""

from copy import deepcopy
from hashlib import sha256

import pytest

from agentic_assessment.generic_workflow.canonicalization import WorkflowError, canonical_bytes, parse_json
from test_generic_workflow_contracts import populated_records

CV = [('CV01', '7b7d', '44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a'), ('CV02', '7b2261223a312c2262223a327d', '43258cff783fe7036d8a43033f830adfc60ec037382473548ac742b888292777'), ('CV03', '7b2274657874223a22636166c3a9227d', 'fddf2a5f8e88ebba1f1d753f3f1007780a7cf5af7e7ec350f8fb8af70fdc53d6'), ('CV04', '7b2274657874223a2263616665cc81227d', '747fa934aa290c52fbc6bfd5a6b1e87253d651728f7a68c7ddb79f1ec750358d'), ('CV05', '7b22696473223a5b2241222c2242225d7d', 'c35364d227c1f3e1f976fa5077dce6d38fc3ab5f2be293485aab529f950dba9c'), ('CV06', '7b226174223a22323032362d31322d31315431343a35313a30302e3030303030305a227d', '1129f251f22000891c6f00f184c09d6ba28eb6221c91b4d9213d035da7063839')]


@pytest.mark.parametrize("name,encoded,digest", CV, ids=[row[0] for row in CV])
def test_cv_known_answers(name, encoded, digest):
    data = bytes.fromhex(encoded)
    value = parse_json(data)
    if name == "CV02":
        value = {"b": 2, "a": 1}
    assert canonical_bytes(value) == data
    assert sha256(canonical_bytes(value)).hexdigest() == digest


@pytest.mark.parametrize("data", [
    b'{"a":0,"a":1}', br'{"a":0,"\u0061":1}', b'\xef\xbb\xbf{}',
    b'"\xff"', br'"\ud800"', br'"\udfff"', b"1.0", b"1e0", b"NaN",
    b"Infinity", b"-Infinity", b"9223372036854775808", b"-9223372036854775809",
])
def test_reject_invalid_wire_json(data):
    with pytest.raises(WorkflowError):
        parse_json(data)


@pytest.mark.parametrize("value", [{1: "bad"}, (), set(), b"", object(), 1.0, "\udfff"])
def test_reject_non_json_host_values(value):
    with pytest.raises(WorkflowError):
        canonical_bytes(value)


def test_encoding_boundaries():
    assert canonical_bytes(parse_json(" [ -9223372036854775808, -0, 9223372036854775807, true ] ")) == (
        b"[-9223372036854775808,0,9223372036854775807,true]"
    )
    assert canonical_bytes('\b\t\n\f\r\0\x1f/"\\\u2028\u2029') == (
        b'"\\b\\t\\n\\f\\r\\u0000\\u001f/\\"\\\\' + "\u2028\u2029".encode() + b'"'
    )
    assert canonical_bytes("\u00e9") != canonical_bytes("e\u0301")
    assert canonical_bytes(["A", "B"]) != canonical_bytes(["B", "A"])


@pytest.mark.parametrize("kind,location,key", [
    ("HUMAN_AUTHORIZATION_RECORD", "approvals", "principal_id"),
    ("HUMAN_AUTHORIZATION_RECORD", "approvals.basis_refs", None),
    ("APPLICABILITY_DECISION_RECORD", "basis_refs", None),
    ("WORKFLOW_TRACE", "record_revisions", "record_revision_id"),
    ("WORKFLOW_TRACE", "record_revisions.dependency_revision_ids", None),
    ("WORKFLOW_TRACE", "requirement_summaries", "requirement_ref"),
    ("WORKFLOW_TRACE", "requirement_summaries.expected_question_ids", None),
    ("WORKFLOW_TRACE", "requirement_summaries.assessment_revision_ids", None),
    ("WORKFLOW_TRACE", "requirement_summaries.missing_question_ids", None),
    ("WORKFLOW_TRACE", "requirement_summaries.unresolved_question_ids", None),
    ("FINALIZATION_RECORD", "gate_results", "gate_id"),
    ("FINALIZATION_RECORD", "gate_results.basis_revision_ids", None),
    ("AUTHORITY_SNAPSHOT", "principals", "principal_id"),
    ("AUTHORITY_SNAPSHOT", "role_assignments", "assignment_id"),
    ("AUTHORITY_SNAPSHOT", "revocations", "revocation_id"),
    ("AUTHORITY_SNAPSHOT", "independence_rules", "rule_id"),
])
def test_designated_sets(kind, location, key):
    original = populated_records()[kind]
    contract = "workflow." + kind.lower()
    changed = deepcopy(original)
    root, _, child = location.partition(".")
    rows = changed[root][0][child] if child else changed[root]
    assert len(rows) >= 2
    rows.reverse()
    after_reverse = deepcopy(changed)
    assert canonical_bytes(changed, contract=contract) == canonical_bytes(original, contract=contract)
    assert changed == after_reverse
    duplicate = deepcopy(rows[0])
    if key is not None:
        for field, value in duplicate.items():
            if field != key and isinstance(value, str) and field.endswith("_id"):
                duplicate[field] = "OTHER"
                break
    if root == "gate_results" and not child:
        rows[-1] = duplicate
    else:
        rows.append(duplicate)
    with pytest.raises(WorkflowError):
        canonical_bytes(changed, contract=contract)
