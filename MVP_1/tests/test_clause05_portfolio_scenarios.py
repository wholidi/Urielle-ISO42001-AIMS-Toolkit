"""Acceptance checks for the committed Clause 05 portfolio packs."""

from shutil import copytree

import pytest

from agentic_assessment.clause05_portfolio_scenarios import SCENARIO_IDS, SCENARIO_ROOT, run_scenario
from agentic_assessment.generic_workflow.canonicalization import WorkflowError, canonical_bytes, parse_json
from agentic_assessment.generic_workflow.records import projection_bytes, projection_digest, raw_digest
from agentic_assessment.generic_workflow.workflow import FinalWorkflow
from scripts.run_clause05_portfolio_scenarios import verify_summary


COMPLETE, INCOMPLETE = SCENARIO_IDS
UNRESOLVED = {"Q-C05-5.2-002", "Q-C05-5.2-006", "Q-C05-5.3-006"}


@pytest.fixture
def copied_scenarios(tmp_path):
    return copytree(SCENARIO_ROOT, tmp_path / "scenarios")


def test_complete_finishes_and_publishes(tmp_path):
    result = run_scenario(COMPLETE, output_root=tmp_path)

    assert result.state == "COMPLETED"
    assert result.report["report_state"]["status"] == "FINAL"
    assert len(result.report["atomic"]) == 21
    assert result.publication_status == "VERIFIED_COMMITTED"
    assert result.trace["entries"][-1]["event_type"] == "OUTPUT_COMMITTED"
    assert (tmp_path / COMPLETE / "manifest.json").is_file()
    assert (tmp_path / f"{COMPLETE}.postcommit-trace.json").is_file()
    verify_summary(COMPLETE, result)


def test_incomplete_has_exactly_three_unresolved_questions(tmp_path):
    result = run_scenario(INCOMPLETE, output_root=tmp_path)

    assert result.state == "BLOCKED"
    assert result.reason == "finalization_ineligible"
    assert result.report["report_state"]["status"] == "DRAFT"
    assert {row["question_id"] for row in result.report["atomic"] if row["outcome"] == "UNRESOLVED"} == UNRESOLVED
    assert {row["gate_id"] for row in result.gate_results if row["status"] == "FAIL"} == {"FG05", "FG08", "FG11"}
    assert result.publication_status is None and result.receipt is None
    assert (tmp_path / INCOMPLETE / "report.json").is_file()
    assert not (tmp_path / INCOMPLETE / "manifest.json").exists()
    verify_summary(INCOMPLETE, result)


@pytest.mark.parametrize("change", ["unknown", "missing"])
def test_malformed_intent_is_rejected(tmp_path, copied_scenarios, change):
    path = copied_scenarios / f"{COMPLETE}.json"
    data = parse_json(path.read_bytes())
    review = data["reviews"][0]
    if change == "unknown":
        review["unexpected"] = True
    else:
        del review["decision"]
    path.write_bytes(canonical_bytes(data))

    with pytest.raises(WorkflowError, match="invalid_scenario_fields") as error:
        run_scenario(COMPLETE, scenario_root=copied_scenarios, output_root=tmp_path)
    assert error.value.path == (
        "mapping_id", ["decision"] if change == "missing" else [], ["unexpected"] if change == "unknown" else [],
    )
    assert not (tmp_path / COMPLETE).exists()


def test_missing_acceptance_is_never_supplied_by_the_runner(tmp_path, copied_scenarios):
    path = copied_scenarios / f"{INCOMPLETE}.json"
    data = parse_json(path.read_bytes())
    index = next(i for i, row in enumerate(data["acceptances"]) if row["question_id"] == "Q-C05-5.2-001")
    data["acceptances"].pop(index)
    path.write_bytes(canonical_bytes(data))

    # The content review and approval records are still present. A missing
    # intent must leave the question unresolved and fail the declared expectation.
    with pytest.raises(WorkflowError, match="unexpected_scenario_outcome") as error:
        run_scenario(INCOMPLETE, scenario_root=copied_scenarios, output_root=tmp_path)
    assert error.value.path == ("Q-C05-5.2-001", "SUPPORTED", "UNRESOLVED")
    assert not (tmp_path / INCOMPLETE).exists()


@pytest.mark.parametrize("scenario_id", SCENARIO_IDS)
def test_committed_decisions_match_readme(scenario_id):
    lines = (SCENARIO_ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    header = next(line for line in lines if line.startswith("| Question |"))
    columns = header.strip("| ").split(" | ")
    rows = [line.strip("| ").split(" | ") for line in lines if line.startswith("| Q-C05-")]
    assert len(rows) == 21
    cells = {row[0]: row[columns.index(scenario_id)].split(" / ") for row in rows}
    data = parse_json((SCENARIO_ROOT / f"{scenario_id}.json").read_bytes())
    authority = parse_json((SCENARIO_ROOT / f"{scenario_id}.authority.json").read_bytes())
    question_outcomes = data["expected"]["question_outcomes"]
    assert cells.keys() == question_outcomes.keys()
    plan_approval = data["plan"]["authorization_record_id"]
    assert data["authorizations"][plan_approval]["decision"] == "APPROVED"
    assert authority["approvals"][plan_approval]["subject"]["action"] == "APPROVE_ASSESSMENT_PLAN"
    manifest = {row["evidence_id"] for row in data["manifest"]["evidence_items"]}

    for question, segments in cells.items():
        accepted_or_rejected = {row["evidence_id"] for row in data["acceptances"]
                                if row["question_id"] == question}
        for tag, intent_key, decision in (
            ("Accept", "acceptances", "ACCEPTED"),
            ("Reject", "acceptances", "REJECTED"),
            ("Review only", "reviews", "REVIEWED"),
        ):
            listed = sorted(
                f"EVD-{artifact}"
                for segment in segments if segment.startswith(f"{tag} ")
                for artifact in segment.removeprefix(f"{tag} ").split(", ")
            )
            decisions = [row["evidence_id"] for row in data[intent_key]
                         if row["question_id"] == question and row["decision"] == decision]
            if tag == "Review only":
                decisions = [evidence for evidence in decisions if evidence not in accepted_or_rejected]
            assert sorted(decisions) == listed, (question, tag)
        assert all(row["decision"] == "REVIEWED" for row in data["reviews"] if row["question_id"] == question)
        assert {row["evidence_id"] for row in data["reviews"] if row["question_id"] == question} >= accepted_or_rejected
        applicability = [row["decision"] for row in data["applicability"] if row["question_id"] == question]
        assert applicability == (["APPLICABLE"] if "Applicability APPLICABLE" in segments else [])
        dispositions = [row["decision"] for row in data["dispositions"] if row["question_id"] == question]
        assert dispositions == (["ACCEPTED"] if "Finding accepted" in segments else [])
        findings = [row["disposition"] for row in data["expected"]["findings"] if row["question_id"] == question]
        assert findings == (["PENDING"] if "Finding pending" in segments else dispositions)
        if "S5-09 omitted" in segments:
            assert "EVD-S5-09" not in manifest
        if "No S5-05 decision" in segments:
            assert all(row["evidence_id"] != "EVD-S5-05" for row in data["reviews"] + data["acceptances"]
                       if row["question_id"] == question)
        assert segments[-1] == question_outcomes[question]


def _pack_paths(root, scenario_id):
    return root / f"{scenario_id}.json", root / f"{scenario_id}.authority.json"


def _read_pack(root, scenario_id):
    return tuple(parse_json(path.read_bytes()) for path in _pack_paths(root, scenario_id))


def _write_pack(root, scenario_id, request, authority):
    for path, row in zip(_pack_paths(root, scenario_id), (request, authority), strict=True):
        path.write_bytes(canonical_bytes(row))


def _omit_intent(request, authority, collection, **identity):
    """Remove one authored intent and the two records used to authorize it."""
    matches = [
        row for row in request[collection] if all(row[key] == value for key, value in identity.items())
    ]
    assert len(matches) == 1
    row, = matches
    request[collection].remove(row)
    del request["authorizations"][row["authorization_id"]]
    del authority["approvals"][row["authorization_id"]]


def _observe_variant(monkeypatch, root, scenario_id, output_root, expected_error):
    """Observe the raw outcome while the public runner still enforces pack expectations."""
    results = []
    run_workflow = FinalWorkflow.run

    def observe(workflow, request, *, now):
        result = run_workflow(workflow, request, now=now)
        results.append(result)
        return result

    monkeypatch.setattr(FinalWorkflow, "run", observe)
    with pytest.raises(WorkflowError) as error:
        run_scenario(scenario_id, scenario_root=root, output_root=output_root)
    assert error.value.code == expected_error
    assert not (output_root / scenario_id).exists()
    result, = results
    return result


def _atomic(result, question_id):
    record, = [row for row in result.report["atomic"] if row["question_id"] == question_id]
    return record


def _assert_draft(result, failed_gates):
    assert result.state == "BLOCKED" and result.reason == "finalization_ineligible"
    assert result.report["report_state"]["status"] == "DRAFT"
    assert result.finalization["eligibility"] == "NOT_ELIGIBLE"
    assert {row["gate_id"]: row["reason_code"] for row in result.gate_results if row["status"] == "FAIL"} == failed_gates
    assert result.receipt is None and result.publication_status is None


def _assert_stopped(result, *, state, reason, stage):
    assert (result.state, result.reason) == (state, reason)
    assert result.report is None and result.finalization is None
    assert result.receipt is None and result.publication_status is None
    assert result.trace["entries"][-1]["stage_id"] == stage
    assert result.trace["entries"][-1]["reason_code"] == reason


def _accepted_artifacts(result, question_id):
    record = _atomic(result, question_id)
    credits = set(record["accepted_evidence_acceptance_ids"])
    return {row["evidence_id"] for row in result.report["acceptances"] if row["acceptance_id"] in credits}


def test_fixture_a_disposed_unsupported_finding_allows_final(tmp_path):
    # COMPLETE already contains the explicit reviewed rejection and disposition.
    result = run_scenario(COMPLETE, output_root=tmp_path)

    assert result.state == "COMPLETED" and result.reason is None
    assert result.report["report_state"]["status"] == "FINAL"
    assert result.publication_status == "VERIFIED_COMMITTED" and result.receipt is not None
    assert _atomic(result, "Q-C05-5.2-003")["outcome"] == result.report["requirements"]["5.2"] == "UNSUPPORTED"
    finding, = result.report["findings"]
    assert (finding["question_id"], finding["disposition"]) == ("Q-C05-5.2-003", "ACCEPTED")
    rejection, = [row for row in result.report["acceptances"] if row["evidence_id"] == "EVD-S5-06"]
    assert (rejection["question_id"], rejection["decision"]) == ("Q-C05-5.2-003", "REJECTED")
    assert len(result.gate_results) == 14 and all(row["status"] == "PASS" for row in result.gate_results)


def test_fixture_b_omit_finding_disposition(tmp_path, copied_scenarios, monkeypatch):
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    _omit_intent(request, authority, "dispositions", question_id="Q-C05-5.2-003")
    _write_pack(copied_scenarios, COMPLETE, request, authority)

    result = _observe_variant(monkeypatch, copied_scenarios, COMPLETE, tmp_path, "unexpected_scenario_result")
    _assert_draft(result, {"FG11": "finding_dispositions_missing"})
    assert _atomic(result, "Q-C05-5.2-003")["outcome"] == "UNSUPPORTED"
    finding, = result.report["findings"]
    assert (finding["question_id"], finding["disposition"]) == ("Q-C05-5.2-003", "PENDING")


def test_fixture_c_omit_s5_15_acceptance(tmp_path, copied_scenarios, monkeypatch):
    question = "Q-C05-5.1-004"
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    _omit_intent(request, authority, "acceptances", question_id=question, evidence_id="EVD-S5-15")
    _write_pack(copied_scenarios, COMPLETE, request, authority)

    result = _observe_variant(monkeypatch, copied_scenarios, COMPLETE, tmp_path, "unexpected_scenario_outcome")
    _assert_draft(result, {"FG08": "unresolved_mandatory_questions", "FG11": "finding_dispositions_missing"})
    assert _atomic(result, question)["outcome"] == "UNRESOLVED"
    reviewed, = [row for row in result.report["lifecycles"] if row["evidence_id"] == "EVD-S5-15"]
    source, = [row for row in request["manifest"]["evidence_items"] if row["evidence_id"] == "EVD-S5-15"]
    assert (reviewed["state"], reviewed["sha256"]) == ("CONTENT_REVIEWED", source["declared_sha256"])
    assert "EVD-S5-15" not in _accepted_artifacts(result, question)


def test_fixture_d_acceptance_stays_with_its_question(tmp_path):
    # INCOMPLETE already offers the shared artifact with distinct question decisions.
    result = run_scenario(INCOMPLETE, output_root=tmp_path)

    _assert_draft(result, {
        "FG05": "invalid_applicability", "FG08": "unresolved_mandatory_questions",
        "FG11": "finding_dispositions_missing",
    })
    assert _atomic(result, "Q-C05-5.2-001")["outcome"] == "SUPPORTED"
    assert _accepted_artifacts(result, "Q-C05-5.2-001") == {"EVD-S5-01"}
    assert _atomic(result, "Q-C05-5.2-002")["outcome"] == "UNRESOLVED"
    assert not _accepted_artifacts(result, "Q-C05-5.2-002")


def test_fixture_d_move_existing_acceptance_under_other_mapping(tmp_path, copied_scenarios, monkeypatch):
    request, authority = _read_pack(copied_scenarios, INCOMPLETE)
    source, = [row for row in request["acceptances"] if row["question_id"] == "Q-C05-5.2-001"]
    target, = [row for row in request["reviews"] if row["question_id"] == "Q-C05-5.2-002"]
    # Move the same intent. Keep the original WC02 and trusted operation bytes.
    for key in ("configured_mapping_id", "mapping_id", "question_id"):
        source[key] = target[key]
    source["review_authorization_id"] = target["authorization_id"]
    source["review_revision_id"] = authority["approvals"][target["authorization_id"]]["subject"]["revision_id"]
    _write_pack(copied_scenarios, INCOMPLETE, request, authority)

    result = _observe_variant(monkeypatch, copied_scenarios, INCOMPLETE, tmp_path, "scenario_workflow_failed")
    _assert_stopped(result, state="VALIDATION_FAILED", reason="operational_subject_mismatch", stage="S08")
    assert not any(row["event_type"] == "AUTHORIZATION_VALIDATED" and
                   row["authorization_record_id"] == source["authorization_id"] for row in result.trace["entries"])


def test_fixture_e_omit_s5_05_and_its_decisions(tmp_path, copied_scenarios, monkeypatch):
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    sources = request["manifest"]["evidence_items"]
    source, = [row for row in sources if row["evidence_id"] == "EVD-S5-05"]
    sources.remove(source)
    for question in (
        "Q-C05-5.1-002", "Q-C05-5.1-003", "Q-C05-5.1-004", "Q-C05-5.1-005",
        "Q-C05-5.1-006", "Q-C05-5.2-007", "Q-C05-5.2-008", "Q-C05-5.3-006",
    ):
        for collection in ("reviews", "acceptances"):
            _omit_intent(request, authority, collection, question_id=question, evidence_id="EVD-S5-05")
    _write_pack(copied_scenarios, COMPLETE, request, authority)

    result = _observe_variant(monkeypatch, copied_scenarios, COMPLETE, tmp_path, "unexpected_scenario_outcome")
    _assert_draft(result, {"FG08": "unresolved_mandatory_questions", "FG11": "finding_dispositions_missing"})
    question = "Q-C05-5.3-006"
    assert _atomic(result, question)["outcome"] == "UNRESOLVED"
    assert {row["evidence_id"] for row in result.report["acceptances"]
            if row["question_id"] == question and row["decision"] == "ACCEPTED"} == {"EVD-S5-11", "EVD-S5-14"}
    assert "EVD-S5-05" not in _accepted_artifacts(result, question)


def test_fixture_f_missing_applicability_stays_in_coverage(tmp_path):
    # INCOMPLETE already omits the applicability record and its scope head.
    result = run_scenario(INCOMPLETE, output_root=tmp_path)

    _assert_draft(result, {
        "FG05": "invalid_applicability", "FG08": "unresolved_mandatory_questions",
        "FG11": "finding_dispositions_missing",
    })
    question = "Q-C05-5.2-006"
    assert len(result.report["atomic"]) == 21
    assert _atomic(result, question)["outcome"] == "UNRESOLVED"
    assert question not in result.report["applicability"]


def test_fixture_f_only_missing_applicability_is_unresolved(tmp_path, copied_scenarios, monkeypatch):
    question = "Q-C05-5.2-006"
    evidence = "EVD-S5-09"
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    decision, = [row for row in request["applicability"] if row["question_id"] == question]
    request["applicability"].remove(decision)
    authorization_id = decision["authorization_record_id"]
    del request["authorizations"][authorization_id]
    del authority["approvals"][authorization_id]
    authority["scope"]["applicability_heads"].remove([question, decision["decision_revision_id"]])
    manifest = request["manifest"]["evidence_items"]
    source, = [row for row in manifest if row["evidence_id"] == evidence]
    manifest.remove(source)
    for collection in ("reviews", "acceptances"):
        _omit_intent(request, authority, collection, question_id=question, evidence_id=evidence)
    _write_pack(copied_scenarios, COMPLETE, request, authority)

    result = _observe_variant(monkeypatch, copied_scenarios, COMPLETE, tmp_path, "unexpected_scenario_outcome")
    _assert_draft(result, {
        "FG05": "invalid_applicability", "FG08": "unresolved_mandatory_questions",
        "FG11": "finding_dispositions_missing",
    })
    atomic = result.report["atomic"]
    assert len(atomic) == 21
    assert {row["question_id"] for row in atomic} == request["expected"]["question_outcomes"].keys()
    assert {row["question_id"] for row in atomic if row["outcome"] == "UNRESOLVED"} == {question}
    assert question not in result.report["applicability"]


def test_fixture_g_change_s5_06_bytes_after_declaration(tmp_path, copied_scenarios, monkeypatch):
    source = copied_scenarios / "evidence" / "shared" / "S5-06.txt"
    source.write_bytes(source.read_bytes() + b"Synthetic byte change.\n")

    result = _observe_variant(monkeypatch, copied_scenarios, COMPLETE, tmp_path, "scenario_workflow_failed")
    _assert_stopped(result, state="VALIDATION_FAILED", reason="review_requires_verified_evidence", stage="S07")
    assert not any(row["event_type"] == "EVIDENCE_ACCEPTANCE_RECORDED" for row in result.events)


def _rebind_snapshot(request, authority, variant):
    """Rebind existing WC02 records to one dedicated fixture snapshot."""
    projection = parse_json(projection_bytes("DP04", authority["snapshot"]))
    snapshot = projection["payload"]
    snapshot["authority_snapshot_id"] = f"SYN-WC06-C05-S3-H-{variant}"
    acceptor_id = "HUM-SYN-C05-EVIDENCE-ACCEPTOR"
    if variant == "AUTOMATED":
        principal, = [row for row in snapshot["principals"] if row["principal_id"] == acceptor_id]
        principal["principal_type"] = "AUTOMATED"
    else:
        assignment, = [row for row in snapshot["role_assignments"] if row["principal_id"] == acceptor_id]
        assignment["scope_id"] = "ASM-SYN-C05-OUTSIDE-SCOPE"
    # Hash the framed projection directly because AUTOMATED violates the WC06 enum.
    digest = raw_digest(canonical_bytes(projection))
    authority["snapshot"] = dict(snapshot, snapshot_digest=digest)
    authority["authority_pin"].update(snapshot_id=snapshot["authority_snapshot_id"], snapshot_digest=digest)
    for identifier, wc02 in request["authorizations"].items():
        wc02["authority_snapshot_id"] = snapshot["authority_snapshot_id"]
        authority["approvals"][identifier]["authorization_digest"] = projection_digest(
            "DP10", wc02, record_type="HUMAN_AUTHORIZATION_RECORD",
        )


def test_fixture_h_automated_acceptor_snapshot_is_rejected(tmp_path, copied_scenarios):
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    _rebind_snapshot(request, authority, "AUTOMATED")
    _write_pack(copied_scenarios, COMPLETE, request, authority)

    with pytest.raises(WorkflowError, match="schema_enum") as error:
        run_scenario(COMPLETE, scenario_root=copied_scenarios, output_root=tmp_path)
    assert error.value.path[0] == "principals" and error.value.path[-1] == "principal_type"
    assert not (tmp_path / COMPLETE).exists()


def test_fixture_h_acceptor_outside_assessment_scope(tmp_path, copied_scenarios, monkeypatch):
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    _rebind_snapshot(request, authority, "OUTSIDE-SCOPE")
    _write_pack(copied_scenarios, COMPLETE, request, authority)

    result = _observe_variant(monkeypatch, copied_scenarios, COMPLETE, tmp_path, "scenario_workflow_failed")
    _assert_stopped(result, state="BLOCKED", reason="role_or_scope_mismatch", stage="S08")
    assert any(row["event_type"] == "CONTENT_REVIEW_RECORDED" for row in result.events)
    assert not any(row["event_type"] == "EVIDENCE_ACCEPTANCE_RECORDED" for row in result.events)


def _runtime_bytes(root):
    common = (
        "report.json", "execution-events.json", "workflow-trace.json", "finalization-record.json",
    )
    names = (
        *(f"{COMPLETE}/{name}" for name in (*common, "manifest.json", "records.json", "trace-prefix.json")),
        f"{COMPLETE}.receipt.json",
        f"{COMPLETE}.postcommit-trace.json",
        *(f"{INCOMPLETE}/{name}" for name in (*common, "evidence-manifest.json")),
    )
    return {name: (root / name).read_bytes() for name in names}


def test_same_root_replay_and_installed_bundle_conflict(tmp_path):
    root, preserved = tmp_path / "runtime", tmp_path / "preserved"
    root.mkdir()
    for scenario in SCENARIO_IDS:
        verify_summary(scenario, run_scenario(scenario, output_root=root))
    first = _runtime_bytes(root)

    exact = run_scenario(COMPLETE, output_root=root)
    assert exact.publication_status == "VERIFIED_COMMITTED"
    assert _runtime_bytes(root) == first

    # Move only the dedicated scratch directory to preserve the first byte inventory.
    assert root.resolve().parent == preserved.resolve().parent == tmp_path.resolve()
    root.rename(preserved)
    root.mkdir()
    for scenario in SCENARIO_IDS:
        verify_summary(scenario, run_scenario(scenario, output_root=root))
    assert _runtime_bytes(root) == _runtime_bytes(preserved) == first

    report = root / COMPLETE / "report.json"
    report.write_bytes(report.read_bytes() + b"\n")
    conflicting = _runtime_bytes(root)
    with pytest.raises(WorkflowError, match="unexpected_scenario_result") as error:
        run_scenario(COMPLETE, output_root=root)
    assert error.value.path == ("workflow_state", "COMPLETED", "BLOCKED", "conflicting_destination")
    assert _runtime_bytes(root) == conflicting
