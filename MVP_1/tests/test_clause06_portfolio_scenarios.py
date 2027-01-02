"""Check the authored Clause 06 scenarios and their governed replay."""

from collections import Counter
from shutil import copytree

import pytest

from agentic_assessment.clause06_portfolio_scenarios import (
    PACK_ROOT, RULES, SCENARIO_IDS, SCENARIO_ROOT, run_scenario,
)
from agentic_assessment.generic_workflow.canonicalization import WorkflowError, canonical_bytes, parse_json
from scripts.author_clause06_portfolio_scenarios import rebuild
from scripts.run_clause06_portfolio_scenarios import verify_summary
from _portfolio_scenario_fixtures import (
    _accepted_artifacts, _assert_draft, _assert_stopped, _atomic, _observe_variant,
    _omit_intent, _read_pack, _rebind_snapshot, _write_pack,
)
from test_pack_ci import _numeric_rules


COMPLETE, INCOMPLETE = SCENARIO_IDS
UNSUPPORTED = "Q-C06-6.1.3-006"
NOT_APPLICABLE = "Q-C06-6.1.4-008"
UNRESOLVED = {
    "Q-C06-6.1.2-001", "Q-C06-6.1.2-002", "Q-C06-6.1.2-005",
    "Q-C06-6.1.3-010", "Q-C06-6.1.4-006", "Q-C06-6.2-003",
}


def _read(path):
    return parse_json(path.read_bytes())


@pytest.fixture
def copied_scenarios(tmp_path):
    return copytree(SCENARIO_ROOT, tmp_path / "scenarios")


def test_rules_match_pack_ci():
    assert RULES == _numeric_rules("clause06", _read(PACK_ROOT / "questions.json"))


def test_complete_publishes_with_disposed_unsupported_finding(tmp_path):
    result = run_scenario(COMPLETE, output_root=tmp_path)

    assert (result.state, result.report["report_state"]["status"]) == ("COMPLETED", "FINAL")
    assert result.publication_status == "VERIFIED_COMMITTED"
    atomic = {row["question_id"]: row["outcome"] for row in result.report["atomic"]}
    assert Counter(atomic.values()) == {"SUPPORTED": 57, "UNSUPPORTED": 1}
    assert atomic[UNSUPPORTED] == "UNSUPPORTED"
    assert atomic[NOT_APPLICABLE] == "SUPPORTED"
    finding, = result.report["findings"]
    assert (finding["question_id"], finding["disposition"]) == (UNSUPPORTED, "ACCEPTED")
    rejected, = [row for row in result.report["acceptances"] if row["decision"] == "REJECTED"]
    assert (rejected["question_id"], rejected["evidence_id"]) == (UNSUPPORTED, "EVD-S5-21")
    assert result.report["requirements"] == {
        "6.1.1": "SUPPORTED", "6.1.2": "SUPPORTED", "6.1.3": "UNSUPPORTED",
        "6.1.4": "SUPPORTED", "6.2": "SUPPORTED", "6.3": "SUPPORTED",
    }
    assert all(row["status"] == "PASS" for row in result.gate_results)
    assert (tmp_path / COMPLETE / "manifest.json").is_file()


def test_incomplete_reports_exact_gaps_and_failed_gates(tmp_path):
    result = run_scenario(INCOMPLETE, output_root=tmp_path)

    assert (result.state, result.report["report_state"]["status"]) == ("BLOCKED", "DRAFT")
    assert result.reason == "finalization_ineligible"
    assert result.publication_status is None and result.receipt is None
    atomic = {row["question_id"]: row["outcome"] for row in result.report["atomic"]}
    assert Counter(atomic.values()) == {"SUPPORTED": 50, "UNSUPPORTED": 1, "UNRESOLVED": 6, "NOT_APPLICABLE": 1}
    assert {qid for qid, outcome in atomic.items() if outcome == "UNRESOLVED"} == UNRESOLVED
    assert atomic[UNSUPPORTED] == "UNSUPPORTED"
    assert atomic[NOT_APPLICABLE] == "NOT_APPLICABLE"
    findings = {row["question_id"]: row["disposition"] for row in result.report["findings"]}
    assert findings == {**dict.fromkeys(UNRESOLVED, "PENDING"), UNSUPPORTED: "ACCEPTED"}
    assert result.report["requirements"] == {
        "6.1.1": "SUPPORTED", "6.1.2": "UNRESOLVED", "6.1.3": "UNSUPPORTED",
        "6.1.4": "UNRESOLVED", "6.2": "UNRESOLVED", "6.3": "SUPPORTED",
    }
    assert {row["gate_id"]: row["reason_code"] for row in result.gate_results if row["status"] != "PASS"} == {
        "FG08": "unresolved_mandatory_questions", "FG11": "finding_dispositions_missing",
    }
    assert (tmp_path / INCOMPLETE / "report.json").is_file()
    assert not (tmp_path / INCOMPLETE / "manifest.json").exists()


def test_rebuild_matches_committed_files_on_both_runs(tmp_path):
    for _ in range(2):
        rebuild(output_root=tmp_path)
        filenames = {f"{sid}{suffix}.json" for sid in SCENARIO_IDS for suffix in ("", ".authority")}
        assert {path.name for path in tmp_path.iterdir()} == filenames
        for filename in filenames:
            assert (tmp_path / filename).read_bytes() == (SCENARIO_ROOT / filename).read_bytes()


def test_author_rejects_missing_mapping(tmp_path, copied_scenarios):
    path = copied_scenarios / "decisions.json"
    data = _read(path)
    del data[COMPLETE]["mappings"]["C06MAP-6.1.2-001-A"]
    path.write_bytes(canonical_bytes(data))
    output = tmp_path / "rebuild"
    output.mkdir()

    with pytest.raises(WorkflowError, match="invalid_scenario_fields") as error:
        rebuild(scenario_root=copied_scenarios, output_root=output)
    assert error.value.path == ("mappings", ["C06MAP-6.1.2-001-A"], [])
    assert not list(output.iterdir())


@pytest.mark.parametrize("change", ["unknown", "missing"])
def test_runner_rejects_unknown_or_missing_decision_field(tmp_path, copied_scenarios, change):
    path = copied_scenarios / f"{COMPLETE}.json"
    data = _read(path)
    if change == "unknown":
        data["reviews"][0]["unexpected"] = True
    else:
        del data["reviews"][0]["decision"]
    path.write_bytes(canonical_bytes(data))

    with pytest.raises(WorkflowError, match="invalid_scenario_fields") as error:
        run_scenario(COMPLETE, scenario_root=copied_scenarios, output_root=tmp_path)
    assert error.value.path == (
        "mapping_id", ["decision"] if change == "missing" else [], ["unexpected"] if change == "unknown" else [],
    )
    assert not (tmp_path / COMPLETE).exists()


def test_runner_does_not_supply_removed_acceptance(tmp_path, copied_scenarios):
    path = copied_scenarios / f"{INCOMPLETE}.json"
    data = _read(path)
    question = "Q-C06-6.1.1-001"
    acceptance, = [row for row in data["acceptances"] if row["question_id"] == question]
    data["acceptances"].remove(acceptance)
    path.write_bytes(canonical_bytes(data))

    with pytest.raises(WorkflowError, match="unexpected_scenario_outcome") as error:
        run_scenario(INCOMPLETE, scenario_root=copied_scenarios, output_root=tmp_path)
    assert error.value.path == (question, "SUPPORTED", "UNRESOLVED")
    assert not (tmp_path / INCOMPLETE).exists()


@pytest.mark.parametrize("scenario_id", SCENARIO_IDS)
def test_readme_matches_explicit_decision_table(scenario_id):
    lines = (SCENARIO_ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    header, = [line for line in lines if line.startswith("| Question |")]
    column = header.strip("| ").split(" | ").index(scenario_id)
    rows = [line.strip("| ").split(" | ") for line in lines if line.startswith("| Q-C06-")]
    cells = {row[0]: row[column].split(" / ") for row in rows}
    source = _read(SCENARIO_ROOT / "decisions.json")[scenario_id]
    assert len(rows) == len(cells) == 58
    assert cells.keys() == source["questions"].keys()

    for qid, entry in source["questions"].items():
        grouped = {"Accept": [], "Reject": [], "Review only": [], "Omitted": [], "No decision": []}
        for mapping in source["mappings"].values():
            if mapping["question_id"] != qid:
                continue
            artifact = mapping["evidence_id"]
            labels = {
                ("REVIEWED", "ACCEPTED"): "Accept",
                ("REVIEWED", "REJECTED"): "Reject",
                ("REVIEWED", None): "Review only",
                (None, None): "Omitted" if source["evidence"][artifact] is None else "No decision",
            }
            label = labels[mapping["review"], mapping["acceptance"]]
            grouped[label].append(artifact)
        expected = [f"{label} " + ", ".join(sorted(artifacts)) for label, artifacts in grouped.items() if artifacts]
        if entry["applicability"] is not None:
            expected.insert(0, "Applicability " + entry["applicability"]["decision"])
        if entry["finding"] is not None:
            expected.append("Finding accepted" if entry["finding"]["decision"] else "Finding pending")
        assert cells[qid] == [*expected, entry["outcome"]]


def test_missing_residual_risk_acceptance(tmp_path, copied_scenarios, monkeypatch):
    question = "Q-C06-6.1.3-008"
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    _omit_intent(request, authority, "acceptances", question_id=question, evidence_id="EVD-S5-11")
    _write_pack(copied_scenarios, COMPLETE, request, authority)

    result = _observe_variant(
        monkeypatch, copied_scenarios, COMPLETE, tmp_path, "unexpected_scenario_outcome", runner=run_scenario,
    )
    _assert_draft(result, {"FG08": "unresolved_mandatory_questions", "FG11": "finding_dispositions_missing"})
    assert _atomic(result, question)["outcome"] == "UNRESOLVED"
    accepted, = [
        row for row in result.report["acceptances"]
        if row["question_id"] == question and row["decision"] == "ACCEPTED"
    ]
    assert accepted["evidence_id"] == "EVD-S5-22"
    assert "EVD-S5-11" not in _accepted_artifacts(result, question)


def test_missing_finding_disposition(tmp_path, copied_scenarios, monkeypatch):
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    _omit_intent(request, authority, "dispositions", question_id=UNSUPPORTED)
    _write_pack(copied_scenarios, COMPLETE, request, authority)

    result = _observe_variant(
        monkeypatch, copied_scenarios, COMPLETE, tmp_path, "unexpected_scenario_result", runner=run_scenario,
    )
    _assert_draft(result, {"FG11": "finding_dispositions_missing"})
    assert _atomic(result, UNSUPPORTED)["outcome"] == "UNSUPPORTED"
    finding, = result.report["findings"]
    assert (finding["question_id"], finding["disposition"]) == (UNSUPPORTED, "PENDING")


def test_changed_impact_record_fails_closed(tmp_path, copied_scenarios, monkeypatch):
    source = copied_scenarios / "evidence" / "shared" / "S5-24.txt"
    source.write_bytes(source.read_bytes() + b"Synthetic byte change.\n")

    result = _observe_variant(
        monkeypatch, copied_scenarios, COMPLETE, tmp_path, "scenario_workflow_failed", runner=run_scenario,
    )
    _assert_stopped(result, state="VALIDATION_FAILED", reason="review_requires_verified_evidence", stage="S07")
    assert not any(row["event_type"] == "EVIDENCE_ACCEPTANCE_RECORDED" for row in result.events)


def test_moved_acceptance_fails_closed(tmp_path, copied_scenarios, monkeypatch):
    request, authority = _read_pack(copied_scenarios, INCOMPLETE)
    source, = [
        row for row in request["acceptances"] if row["question_id"] == "Q-C06-6.1.3-008"
        and row["evidence_id"] == "EVD-S5-22"
    ]
    target, = [
        row for row in request["reviews"] if row["question_id"] == "Q-C06-6.1.3-010"
        and row["evidence_id"] == "EVD-S5-22"
    ]
    for key in ("configured_mapping_id", "mapping_id", "question_id"):
        source[key] = target[key]
    source["review_authorization_id"] = target["authorization_id"]
    source["review_revision_id"] = authority["approvals"][target["authorization_id"]]["subject"]["revision_id"]
    _write_pack(copied_scenarios, INCOMPLETE, request, authority)

    result = _observe_variant(
        monkeypatch, copied_scenarios, INCOMPLETE, tmp_path, "scenario_workflow_failed", runner=run_scenario,
    )
    _assert_stopped(result, state="VALIDATION_FAILED", reason="operational_subject_mismatch", stage="S08")
    assert not any(
        row["event_type"] == "AUTHORIZATION_VALIDATED" and row["authorization_record_id"] == source["authorization_id"]
        for row in result.trace["entries"]
    )


def test_missing_sharing_applicability_keeps_question_in_coverage(tmp_path, copied_scenarios, monkeypatch):
    question = NOT_APPLICABLE
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    decision, = [row for row in request["applicability"] if row["question_id"] == question]
    request["applicability"].remove(decision)
    authorization_id = decision["authorization_record_id"]
    del request["authorizations"][authorization_id]
    del authority["approvals"][authorization_id]
    authority["scope"]["applicability_heads"].remove([question, decision["decision_revision_id"]])
    for collection in ("reviews", "acceptances"):
        _omit_intent(request, authority, collection, question_id=question, evidence_id="EVD-S5-24")
    _write_pack(copied_scenarios, COMPLETE, request, authority)

    result = _observe_variant(
        monkeypatch, copied_scenarios, COMPLETE, tmp_path, "unexpected_scenario_outcome", runner=run_scenario,
    )
    _assert_draft(result, {
        "FG05": "invalid_applicability", "FG08": "unresolved_mandatory_questions",
        "FG11": "finding_dispositions_missing",
    })
    atomic = result.report["atomic"]
    assert len(atomic) == 58
    assert {row["question_id"] for row in atomic} == request["expected"]["question_outcomes"].keys()
    assert {row["question_id"] for row in atomic if row["outcome"] == "UNRESOLVED"} == {question}
    assert question not in result.report["applicability"]


def test_missing_impact_record_preserves_procedure_credit(tmp_path, copied_scenarios, monkeypatch):
    evidence = "EVD-S5-24"
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    sources = request["manifest"]["evidence_items"]
    source, = [row for row in sources if row["evidence_id"] == evidence]
    sources.remove(source)
    questions = {f"Q-C06-6.1.4-{number:03d}" for number in range(2, 12)}
    for collection in ("reviews", "acceptances"):
        assert {row["question_id"] for row in request[collection] if row["evidence_id"] == evidence} == questions
        for question in sorted(questions):
            _omit_intent(request, authority, collection, question_id=question, evidence_id=evidence)
    _write_pack(copied_scenarios, COMPLETE, request, authority)

    result = _observe_variant(
        monkeypatch, copied_scenarios, COMPLETE, tmp_path, "unexpected_scenario_outcome", runner=run_scenario,
    )
    _assert_draft(result, {"FG08": "unresolved_mandatory_questions", "FG11": "finding_dispositions_missing"})
    procedure = "Q-C06-6.1.4-001"
    assert _atomic(result, procedure)["outcome"] == "SUPPORTED"
    assert _accepted_artifacts(result, procedure) == {"EVD-S5-23"}
    assert {row["question_id"] for row in result.report["atomic"] if row["outcome"] == "UNRESOLVED"} == questions
    assert all(evidence not in _accepted_artifacts(result, question) for question in questions)


def test_non_human_acceptor_is_rejected(tmp_path, copied_scenarios):
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    acceptor = request["acceptances"][0]["actor"]
    principal_index, = [
        index for index, principal in enumerate(authority["snapshot"]["principals"])
        if principal["principal_id"] == acceptor
    ]
    _rebind_snapshot(
        request, authority, "AUTOMATED",
        acceptor_id=acceptor, snapshot_id=authority["snapshot"]["authority_snapshot_id"],
    )
    _write_pack(copied_scenarios, COMPLETE, request, authority)
    output_root = tmp_path / "runtime"
    output_root.mkdir()

    with pytest.raises(WorkflowError, match="schema_enum") as error:
        run_scenario(COMPLETE, scenario_root=copied_scenarios, output_root=output_root)
    assert error.value.path == ("principals", principal_index, "principal_type")
    assert not list(output_root.iterdir())


def test_wrong_provider_digest_is_rejected_before_write(tmp_path, copied_scenarios):
    request, authority = _read_pack(copied_scenarios, COMPLETE)
    authority["provider_descriptor_digest"] = "0" * 64
    _write_pack(copied_scenarios, COMPLETE, request, authority)
    output_root = tmp_path / "runtime"
    output_root.mkdir()

    with pytest.raises(WorkflowError, match="scenario_trust_pin_mismatch") as error:
        run_scenario(COMPLETE, scenario_root=copied_scenarios, output_root=output_root)
    assert error.value.code == "scenario_trust_pin_mismatch"
    assert not list(output_root.iterdir())



def test_repeat_at_same_output_root_matches_both_summaries(tmp_path):
    def run_both():
        for scenario in SCENARIO_IDS:
            verify_summary(scenario, run_scenario(scenario, output_root=tmp_path))
        return {path.relative_to(tmp_path): path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}

    first = run_both()
    assert first
    assert run_both() == first
