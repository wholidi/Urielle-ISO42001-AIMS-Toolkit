"""Acceptance checks for the committed Clause 05 portfolio packs."""

from shutil import copytree

import pytest

from agentic_assessment.clause05_portfolio_scenarios import SCENARIO_IDS, SCENARIO_ROOT, run_scenario
from agentic_assessment.generic_workflow.canonicalization import WorkflowError, canonical_bytes, parse_json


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
