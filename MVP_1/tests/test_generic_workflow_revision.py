"""Literal NCS-01 digest and revision vectors."""

import pytest

from agentic_assessment.generic_workflow.canonicalization import WorkflowError, parse_json
from agentic_assessment.generic_workflow.records import (
    companion_revision, projection_bytes, projection_digest, raw_digest,
    revision_bytes, revision_id, subject_revision, verify_identities,
)
from agentic_assessment.generic_workflow.validation import validate_local

VECTORS = {
    'NCS-DP02': (
        b'{"domain":"PLAN_APPROVAL_SUBJECT","payload":{"assessment_id":"ASM-001","configuration_digest":"aaaaa'
        b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_digest":"aaaaaaaaaaaaaaaaaaaaa'
        b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_revision_id":"CTX-1","mandatory_coverage_diges'
        b't":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","provider_id":"PACK-001","prov'
        b'ider_revision":"PROV-1","question_bank_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
        b'aaaaaaaaaaaa","revision":1,"schema_version":"1.0.0","supersedes_plan_revision_id":null},"profile":"U'
        b'R-C14N-1"}',
        '4f02e68f396ad996d0388b50f272d650c8cec98f0eed55214572089eefd15c44',
    ),
    'NCS-DP03': (
        b'{"domain":"APPLICABILITY_SUBJECT","payload":{"approved_plan_revision_id":"PLAN-1","assessment_id":"A'
        b'SM-001","basis_refs":["A","B"],"condition_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
        b'aaaaaaaaaaaaaaa","condition_id":"COND-1","configuration_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
        b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
        b'aaaaaaaaaaaaa","context_revision_id":"CTX-1","decided_at":"2026-12-15T14:00:00.000000Z","decision":"'
        b'NOT_APPLICABLE","decision_id":"DEC-001","human_decision_maker_id":"HUM-1","question_bank_digest":"aa'
        b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","question_id":"Q-001","rationale":"S'
        b'ynthetic basis","requirement_ref":"5.2","revision":1,"schema_version":"1.0.0","supersedes_revision_i'
        b'd":null},"profile":"UR-C14N-1"}',
        'adefe3ea04a6b84686fdbbaf2fec7211e6121f04457804b9612948a9d51d0af2',
    ),
    'NCS-DP04': (
        b'{"domain":"AUTHORITY_SNAPSHOT","payload":{"assurance_classification":"CONTROLLED_DEMONSTRATION","aut'
        b'hority_registry_id":"REG-1","authority_snapshot_id":"AUTH-SNAP-1","effective_from":"2026-12-15T14:00'
        b':00.000000Z","effective_until":null,"independence_rules":[],"issued_at":"2026-12-15T14:00:00.000000Z'
        b'","principals":[],"revision":1,"revocations":[],"role_assignments":[],"schema_version":"1.0.0","sour'
        b'ce_reference":"synthetic","supersedes_snapshot_id":null},"profile":"UR-C14N-1"}',
        '8787d3f9d54a118bff316b6d5516c10acb5c81dd1c2e313e36a17ca34b0c882c',
    ),
    'NCS-DP05': (
        b'{"domain":"WORKFLOW_TRACE","payload":{"approved_plan_revision_id":null,"assessment_id":"ASM-001","as'
        b'surance_classification":"CONTROLLED_DEMONSTRATION","authority_snapshot_id":null,"entries":[],"execut'
        b'ion_revision_id":"EXEC-1","execution_state":"CREATED","governance_snapshot_digest":null,"provider_sn'
        b'apshot_digest":null,"record_revisions":[],"requirement_summaries":[],"run_id":"RUN-1","schema_versio'
        b'n":"1.0.0","trace_id":"TRACE-1"},"profile":"UR-C14N-1"}',
        '619cda28d095bf97006766c9b41cf443c05e2a50f856a93f84f2294ed0e6373e',
    ),
    'NCS-R01': (
        b'{"content_digest":"4f02e68f396ad996d0388b50f272d650c8cec98f0eed55214572089eefd15c44","dependencies":'
        b'["CTX-1","PROV-1"],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"ASM-001","profile":"UR-C14N-1",'
        b'"record_type":"ASSESSMENT_PLAN"}',
        '0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0',
    ),
    'NCS-R02': (
        b'{"content_digest":"adefe3ea04a6b84686fdbbaf2fec7211e6121f04457804b9612948a9d51d0af2","dependencies":'
        b'["CTX-1","PLAN-1"],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"DEC-001","profile":"UR-C14N-1",'
        b'"record_type":"APPLICABILITY_DECISION"}',
        'cbd7591b294cd16e88e6b372210f12729270a88a3a97d22532d18fa3d9f614d0',
    ),
    'NCS-DP10-PLAN_APPROVAL_BINDING': (
        b'{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"approved_at":"2026-12-15T14:00:00.000000Z"'
        b',"assessment_id":"ASM-001","authorization_record_id":"AUTH-1","configuration_digest":"aaaaaaaaaaaaaa'
        b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
        b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_revision_id":"CTX-1","mandatory_coverage_digest":"aaaaa'
        b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","plan_digest":"4f02e68f396ad996d0388b50'
        b'f272d650c8cec98f0eed55214572089eefd15c44","provider_id":"PACK-001","provider_revision":"PROV-1","que'
        b'stion_bank_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","revision":1,"'
        b'schema_version":"1.0.0","supersedes_plan_revision_id":null},"record_type":"PLAN_APPROVAL_BINDING"},"'
        b'profile":"UR-C14N-1"}',
        '9e468339501b61d839a7f4a10698b59f75439eb157e6099cfcfdb21326fe9ee5',
    ),
    'NCS-REV-PLAN_APPROVAL_BINDING': (
        b'{"content_digest":"9e468339501b61d839a7f4a10698b59f75439eb157e6099cfcfdb21326fe9ee5","dependencies":'
        b'["AUTH-1","REV-0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0"],"domain":"WORKFLOW'
        b'_RECORD_REVISION","logical_id":"ASM-001","profile":"UR-C14N-1","record_type":"PLAN_APPROVAL_BINDING"'
        b'}',
        '60748e1ce6c107fad1c88df83b1171f7815cf54660fd4fcfdcc8c3d594e41d6e',
    ),
    'NCS-DP10-HUMAN_AUTHORIZATION_RECORD': (
        b'{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"action":"APPROVE_ASSESSMENT_PLAN","approva'
        b'l_rule_id":"HAR-007","approvals":[{"approved_at":"2026-12-15T14:00:00.000000Z","basis_refs":["A"],"p'
        b'rincipal_id":"HUM-1","rationale":"Synthetic assertion","role_assignment_id":"ASSIGN-1"}],"assessment'
        b'_id":"ASM-001","authority_snapshot_id":"AUTH-SNAP-1","authorization_record_id":"AUTH-1","decision":"'
        b'APPROVED","issued_at":"2026-12-15T14:00:00.000000Z","originator_principal_id":"HUM-0","schema_versio'
        b'n":"1.0.0","source_record_ref":"synthetic","subject_digest":"4f02e68f396ad996d0388b50f272d650c8cec98'
        b'f0eed55214572089eefd15c44","subject_id":"ASM-001","subject_revision_id":"REV-0a75ebfa76eedab5e620f59'
        b'e3ea93e2a12ea0558010342fbaeffb038447476c0","subject_type":"ASSESSMENT_PLAN","supersedes_authorizatio'
        b'n_id":null,"valid_until":null},"record_type":"HUMAN_AUTHORIZATION_RECORD"},"profile":"UR-C14N-1"}',
        '59811e16c11b6b71593583cae0ab17fd4c173dac7e0e2817d63515361937885d',
    ),
    'NCS-REV-HUMAN_AUTHORIZATION_RECORD': (
        b'{"content_digest":"59811e16c11b6b71593583cae0ab17fd4c173dac7e0e2817d63515361937885d","dependencies":'
        b'["AUTH-SNAP-1","REV-0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0"],"domain":"WOR'
        b'KFLOW_RECORD_REVISION","logical_id":"AUTH-1","profile":"UR-C14N-1","record_type":"HUMAN_AUTHORIZATIO'
        b'N_RECORD"}',
        '248ec84e66c1fbea9beba10cf98dc07e09be7fd6dd816adfd7ec76633d6454de',
    ),
    'NCS-DP10-APPLICABILITY_DECISION_RECORD': (
        b'{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"approved_plan_revision_id":"PLAN-1","asses'
        b'sment_id":"ASM-001","authorization_record_id":"AUTH-2","basis_refs":["A","B"],"condition_digest":"aa'
        b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","condition_id":"COND-1","configurati'
        b'on_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_digest":"aaaa'
        b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_revision_id":"CTX-1","decided'
        b'_at":"2026-12-15T14:00:00.000000Z","decision":"NOT_APPLICABLE","decision_id":"DEC-001","human_decisi'
        b'on_maker_id":"HUM-1","question_bank_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa'
        b'aaaaaaaaa","question_id":"Q-001","rationale":"Synthetic basis","requirement_ref":"5.2","revision":1,'
        b'"schema_version":"1.0.0","supersedes_revision_id":null},"record_type":"APPLICABILITY_DECISION_RECORD'
        b'"},"profile":"UR-C14N-1"}',
        '23eaa1cabde80764eefd8ae664b3a4474c43edd1f6981f6a957f8ca124f94d57',
    ),
    'NCS-REV-APPLICABILITY_DECISION_RECORD': (
        b'{"content_digest":"23eaa1cabde80764eefd8ae664b3a4474c43edd1f6981f6a957f8ca124f94d57","dependencies":'
        b'["AUTH-2","REV-cbd7591b294cd16e88e6b372210f12729270a88a3a97d22532d18fa3d9f614d0"],"domain":"WORKFLOW'
        b'_RECORD_REVISION","logical_id":"DEC-001","profile":"UR-C14N-1","record_type":"APPLICABILITY_DECISION'
        b'_RECORD"}',
        '5531988cfd57e1d102cdb95533636c29e85dbf19c3f5edcde6b7f09d453dfadf',
    ),
    'NCS-DP10-AUTHORITY_SNAPSHOT': (
        b'{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"assurance_classification":"CONTROLLED_DEMO'
        b'NSTRATION","authority_registry_id":"REG-1","authority_snapshot_id":"AUTH-SNAP-1","effective_from":"2'
        b'026-12-15T14:00:00.000000Z","effective_until":null,"independence_rules":[],"issued_at":"2026-12-15T1'
        b'4:00:00.000000Z","principals":[],"revision":1,"revocations":[],"role_assignments":[],"schema_version'
        b'":"1.0.0","source_reference":"synthetic","supersedes_snapshot_id":null},"record_type":"AUTHORITY_SNA'
        b'PSHOT"},"profile":"UR-C14N-1"}',
        '57e4bbf9dfc7bcf5c087089bf50345383bae96d3d25b59a82790e931b4067817',
    ),
    'NCS-REV-AUTHORITY_SNAPSHOT': (
        b'{"content_digest":"57e4bbf9dfc7bcf5c087089bf50345383bae96d3d25b59a82790e931b4067817","dependencies":'
        b'[],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"REG-1","profile":"UR-C14N-1","record_type":"AUT'
        b'HORITY_SNAPSHOT"}',
        '47f74f5874329be0f947e5321669919099080cb643d257fa08e4601f7f84fded',
    ),
    'NCS-DP10-WORKFLOW_TRACE': (
        b'{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"approved_plan_revision_id":null,"assessmen'
        b't_id":"ASM-001","assurance_classification":"CONTROLLED_DEMONSTRATION","authority_snapshot_id":null,"'
        b'entries":[],"execution_revision_id":"EXEC-1","execution_state":"CREATED","governance_snapshot_digest'
        b'":null,"provider_snapshot_digest":null,"record_revisions":[],"requirement_summaries":[],"run_id":"RU'
        b'N-1","schema_version":"1.0.0","trace_id":"TRACE-1"},"record_type":"WORKFLOW_TRACE"},"profile":"UR-C1'
        b'4N-1"}',
        '58cdccc5a025585dcef7e0db1aef3aaadcb6af9ddc01dbf957bc7a628465e434',
    ),
    'NCS-REV-WORKFLOW_TRACE': (
        b'{"content_digest":"58cdccc5a025585dcef7e0db1aef3aaadcb6af9ddc01dbf957bc7a628465e434","dependencies":'
        b'["EXEC-1"],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"TRACE-1","profile":"UR-C14N-1","record_'
        b'type":"WORKFLOW_TRACE"}',
        '47be10e388cd0368658e6a66952b2d4c0cc2ef076be417dfcd0358c73c99c8ec',
    ),
    'NCS-DP10-FINALIZATION_RECORD': (
        b'{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"applicable_question_count":0,"approved_pla'
        b'n_revision_id":"REV-0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0","assessed_ques'
        b'tion_count":0,"assessment_id":"ASM-001","disposed_finding_count":0,"eligibility":"NOT_ELIGIBLE","eva'
        b'luated_at":"2026-12-15T14:00:00.000000Z","execution_revision_id":"EXEC-1","finalization_record_id":"'
        b'FIN-1","gate_results":[{"basis_revision_ids":[],"gate_id":"FG01","reason_code":"NO_EVIDENCE","status'
        b'":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG02","reason_code":"NO_EVIDENCE","status":'
        b'"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG03","reason_code":"NO_EVIDENCE","status":"N'
        b'OT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG04","reason_code":"NO_EVIDENCE","status":"NOT'
        b'_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG05","reason_code":"NO_EVIDENCE","status":"NOT_E'
        b'STABLISHED"},{"basis_revision_ids":[],"gate_id":"FG06","reason_code":"NO_EVIDENCE","status":"NOT_EST'
        b'ABLISHED"},{"basis_revision_ids":[],"gate_id":"FG07","reason_code":"NO_EVIDENCE","status":"NOT_ESTAB'
        b'LISHED"},{"basis_revision_ids":[],"gate_id":"FG08","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLI'
        b'SHED"},{"basis_revision_ids":[],"gate_id":"FG09","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISH'
        b'ED"},{"basis_revision_ids":[],"gate_id":"FG10","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED'
        b'"},{"basis_revision_ids":[],"gate_id":"FG11","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"}'
        b',{"basis_revision_ids":[],"gate_id":"FG12","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{'
        b'"basis_revision_ids":[],"gate_id":"FG13","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"b'
        b'asis_revision_ids":[],"gate_id":"FG14","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"}],"man'
        b'datory_question_count":0,"not_applicable_question_count":0,"record_set_digest":"aaaaaaaaaaaaaaaaaaaa'
        b'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","required_finding_count":0,"schema_version":"1.0.0","t'
        b'race_prefix_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","unresolved_q'
        b'uestion_count":0,"unsupported_question_count":0},"record_type":"FINALIZATION_RECORD"},"profile":"UR-'
        b'C14N-1"}',
        'd844b74593db4d821a71680698ddedf8bb9c56e20960efef4bffa5c7c03cd92c',
    ),
    'NCS-REV-FINALIZATION_RECORD': (
        b'{"content_digest":"d844b74593db4d821a71680698ddedf8bb9c56e20960efef4bffa5c7c03cd92c","dependencies":'
        b'["EXEC-1","REV-0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0"],"domain":"WORKFLOW'
        b'_RECORD_REVISION","logical_id":"FIN-1","profile":"UR-C14N-1","record_type":"FINALIZATION_RECORD"}',
        '0db814a28845086c4ca393f681bcf294e0c9370f78704baa671fc749953da60e',
    ),
    'NCS-DP08': (
        b'A\r\nB\n',
        '4251f6fcb362ff199d419e7f08a23653701a09b70b08c10d3d0ed4ed2dbd5b92',
    ),
}


PROJECTIONS = {
    "DP02": ("PLAN_APPROVAL_BINDING", "plan_revision_id", "plan_digest"),
    "DP03": ("APPLICABILITY_DECISION_RECORD", "decision_revision_id", None),
    "DP04": ("AUTHORITY_SNAPSHOT", None, "snapshot_digest"),
    "DP05": ("WORKFLOW_TRACE", None, "trace_digest"),
}


def complete_records():
    records = {
        name.removeprefix("NCS-DP10-"): parse_json(data)["payload"]["record"]
        for name, (data, _) in VECTORS.items() if name.startswith("NCS-DP10-")
    }
    for projection, (kind, revision, digest) in PROJECTIONS.items():
        if revision:
            records[kind][revision] = "REV-" + VECTORS[{"DP02": "NCS-R01", "DP03": "NCS-R02"}[projection]][1]
        if digest:
            records[kind][digest] = VECTORS["NCS-" + projection][1]
    return records


@pytest.mark.parametrize("name", VECTORS)
def test_ncs_literal_vectors(name):
    data, digest = VECTORS[name]
    if name == "NCS-DP08":
        assert raw_digest(data) == digest
        assert raw_digest(data.replace(b"\r\n", b"\n")) != digest
        return
    frame = parse_json(data)
    records = complete_records()
    if name.startswith(("NCS-REV-", "NCS-R0")):
        args = tuple(frame[key] for key in ("record_type", "logical_id", "content_digest", "dependencies"))
        assert revision_bytes(*args) == data
        assert revision_id(*args) == "REV-" + digest
        if name.startswith("NCS-REV-"):
            assert companion_revision(args[0], records[args[0]]) == "REV-" + digest
        else:
            projection = "DP0" + str(1 + int(name[-1]))
            kind = PROJECTIONS[projection][0]
            assert subject_revision(projection, records[kind]) == "REV-" + digest
            subject = parse_json(VECTORS["NCS-" + projection][0])["payload"]
            assert subject_revision(projection, subject) == "REV-" + digest
    else:
        if name.startswith("NCS-DP10-"):
            kind = frame["payload"]["record_type"]
            projection, projected, kwargs = "DP10", frame["payload"]["record"], {"record_type": kind}
        else:
            projection = name.removeprefix("NCS-")
            kind = PROJECTIONS[projection][0]
            projected, kwargs = frame["payload"], {}
        assert projection_bytes(projection, projected, **kwargs) == data
        assert projection_bytes(projection, records[kind], **kwargs) == data
        assert projection_digest(projection, records[kind], **kwargs) == digest


@pytest.mark.parametrize("kind", complete_records())
def test_record_validation_and_identity(kind):
    record = complete_records()[kind]
    contract = "workflow." + kind.lower()
    validate_local(contract, record)
    verify_identities(contract, record)
    record["unapproved_field"] = "unexpected"
    with pytest.raises(WorkflowError):
        projection_bytes("DP10", record, record_type=kind)


@pytest.mark.parametrize("projection,kind,excluded,included", [
    ("DP02", "PLAN_APPROVAL_BINDING", "authorization_record_id", "provider_id"),
    ("DP03", "APPLICABILITY_DECISION_RECORD", "authorization_record_id", "question_id"),
    ("DP04", "AUTHORITY_SNAPSHOT", "snapshot_digest", "source_reference"),
    ("DP05", "WORKFLOW_TRACE", "trace_digest", "run_id"),
    ("DP10", "PLAN_APPROVAL_BINDING", "plan_revision_id", "authorization_record_id"),
    ("DP10", "APPLICABILITY_DECISION_RECORD", "decision_revision_id", "authorization_record_id"),
    ("DP10", "AUTHORITY_SNAPSHOT", "snapshot_digest", "source_reference"),
    ("DP10", "WORKFLOW_TRACE", "trace_digest", "run_id"),
    ("DP10", "FINALIZATION_RECORD", None, "finalization_record_id"),
    ("DP10", "HUMAN_AUTHORIZATION_RECORD", None, "source_record_ref"),
])
def test_exact_projection_membership(projection, kind, excluded, included):
    record = complete_records()[kind]
    kwargs = {"record_type": kind} if projection == "DP10" else {}
    expected = projection_digest(projection, record, **kwargs)
    if excluded:
        record[excluded] = "b" * 64 if excluded.endswith("digest") else "OTHER"
        assert projection_digest(projection, record, **kwargs) == expected
        if excluded.endswith("digest"):
            with pytest.raises(WorkflowError, match="digest_mismatch"):
                verify_identities("workflow." + kind.lower(), record)
    record[included] = "OTHER"
    assert projection_digest(projection, record, **kwargs) != expected


def test_revision_domains_membership_and_graph():
    digest = "a" * 64
    args = ("ASSESSMENT_PLAN", "PLAN-1", digest, ["EXT-1", "EXT-2"])
    rid = revision_id(*args)
    assert rid == revision_id(*args[:3], list(reversed(args[3])))
    assert rid != revision_id("PLAN_APPROVAL_BINDING", *args[1:])
    assert rid != revision_id(args[0], "PLAN-2", *args[2:])
    assert rid != revision_id(*args[:2], "b" * 64, args[3])
    assert rid != revision_id(*args[:3], ["EXT-1"])
    with pytest.raises(WorkflowError, match="unknown_record_type"):
        revision_id("FINDING", *args[1:])
    with pytest.raises(WorkflowError, match="duplicate_dependency"):
        revision_id(*args[:3], ["EXT-1", "EXT-1"])
    with pytest.raises(WorkflowError, match="self_dependency"):
        revision_id(*args, expected_id="EXT-1")
    with pytest.raises(WorkflowError, match="dependency_cycle"):
        revision_id(*args, graph={"EXT-1": [rid]})
    record = complete_records()["PLAN_APPROVAL_BINDING"]
    with pytest.raises(WorkflowError, match="dependency_membership"):
        subject_revision("DP02", record, dependencies=["CTX-1"])
    assert subject_revision("DP02", record, dependencies=["PROV-1", "CTX-1"])



def test_external_applicability_digest_and_reserved_projections():
    kind = "APPLICABILITY_DECISION_RECORD"
    record = complete_records()[kind]
    contract = "workflow." + kind.lower()
    verify_identities(contract, record, subject_digest=VECTORS["NCS-DP03"][1])
    with pytest.raises(WorkflowError, match="digest_mismatch"):
        verify_identities(contract, record, subject_digest="b" * 64)
    for projection in ("DP01", "DP06", "DP07", "DP09"):
        with pytest.raises(WorkflowError, match="unknown_projection"):
            projection_bytes(projection, record)


def test_companion_dependency_sources():
    from test_generic_workflow_contracts import populated_records

    fixtures = populated_records()
    trace = fixtures["WORKFLOW_TRACE"]
    trace.update(approved_plan_revision_id="PLAN-1", authority_snapshot_id="SNAP")
    trace["entries"][0].update(subject_revision_id="SUBJECT", authorization_record_id="AUTH")
    expected = ["EXEC-1", "PLAN-1", "PLAN-2", "SNAP", "SUBJECT", "AUTH", "RA-1", "RA-2"]
    assert companion_revision("WORKFLOW_TRACE", trace, dependencies=expected)
    with pytest.raises(WorkflowError, match="dependency_membership"):
        companion_revision("WORKFLOW_TRACE", trace, dependencies=expected + ["EXT-1"])
    with pytest.raises(WorkflowError, match="dependency_cycle"):
        companion_revision("WORKFLOW_TRACE", trace, graph={"EXT-1": ["PLAN-1"]})
    final = fixtures["FINALIZATION_RECORD"]
    expected = ["EXEC-1", final["approved_plan_revision_id"], "A", "B"]
    assert companion_revision("FINALIZATION_RECORD", final, dependencies=expected)
    with pytest.raises(WorkflowError, match="dependency_membership"):
        companion_revision("FINALIZATION_RECORD", final, dependencies=expected[:-1])
