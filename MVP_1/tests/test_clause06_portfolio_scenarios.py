"""Check the authored Clause 06 scenarios and their governed replay."""

from collections import Counter
from shutil import copytree

import pytest

from agentic_assessment.clause06_portfolio_scenarios import (
    PACK_ROOT, RULES, SCENARIO_IDS, SCENARIO_ROOT, run_scenario,
)
from agentic_assessment.generic_workflow.canonicalization import WorkflowError, canonical_bytes, parse_json
from scripts.author_clause06_portfolio_scenarios import rebuild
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
