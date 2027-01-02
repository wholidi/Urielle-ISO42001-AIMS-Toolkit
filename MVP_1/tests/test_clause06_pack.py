"""Deterministic acceptance and traceability checks for the Clause 06 pack."""

import re
from hashlib import sha256
from pathlib import Path

import pytest

from agentic_assessment.generic_workflow.json_pack_provider import JsonPackProvider
from agentic_assessment.generic_workflow.provider import build_mappings
from agentic_assessment.shared_kernel.lifecycle import verify_evidence_integrity
from agentic_assessment.shared_kernel.validation import SharedKernelError
from test_clause05_kernel_integration import TIMESTAMP
from test_json_pack_provider import _evaluate_inputs
from test_pack_ci import _numeric_rules, _read_json
from tests._shared_kernel_fixtures import manifest

ROOT = Path(__file__).resolve().parents[2]
PACK_DIR = ROOT / "MVP_1" / "agentic_assessment" / "packs" / "clause06"
REGISTRATION = dict(
    provider_id="CLAUSE06",
    revision="PACK-1",
    rules=_numeric_rules("clause06", _read_json(PACK_DIR / "questions.json")),
)
CRITERIA = "Q-C06-6.1.1-007"
ASSESSMENT_RECORDS = "Q-C06-6.1.2-005"
PROCEDURES = {"EVD-S5-16", "EVD-S5-18", "EVD-S5-20", "EVD-S5-23", "EVD-S5-26"}
RECORDS_AND_REGISTERS = {
    "EVD-S5-02", "EVD-S5-05", "EVD-S5-11", "EVD-S5-17", "EVD-S5-19",
    "EVD-S5-22", "EVD-S5-24", "EVD-S5-25", "EVD-S5-27",
}


@pytest.fixture(scope="module")
def provider():
    return JsonPackProvider(PACK_DIR, **REGISTRATION)


def test_methodology_acceptance_does_not_support_assessment_records(provider):
    criteria = _evaluate_inputs(
        provider, CRITERIA, lambda evidence: "ACCEPTED" if evidence == "EVD-S5-18" else None,
    )
    assert provider.evaluate(**criteria).outcome == "SUPPORTED"

    records = _evaluate_inputs(provider, ASSESSMENT_RECORDS, lambda _: None)
    for field in ("mappings", "lifecycles", "acceptances"):
        records[field] += criteria[field]
    assert provider.evaluate(**records).outcome == "UNRESOLVED"


@pytest.mark.parametrize(("decision", "outcome"), [(None, "UNRESOLVED"), ("REJECTED", "UNSUPPORTED")])
def test_unjustified_statement_of_applicability_exclusion(provider, decision, outcome):
    """Check the recorded human decision, not the document's content."""
    inputs = _evaluate_inputs(
        provider, "Q-C06-6.1.3-006", lambda evidence: decision if evidence == "EVD-S5-21" else None,
    )
    assert provider.evaluate(**inputs).outcome == outcome


def test_impact_assessment_acceptance_is_scoped_to_one_system(provider):
    question_id = "Q-C06-6.1.4-002"
    system_a = _evaluate_inputs(
        provider, question_id, lambda evidence: "ACCEPTED" if evidence == "EVD-S5-24" else None,
    )
    assert provider.evaluate(**system_a).outcome == "SUPPORTED"

    question = next(question for question in provider.spec.questions if question.question_id == question_id)
    system_b_id = "ASM-C06-SYSTEM-B"
    system_b = dict(
        assessment_id=system_b_id, question_id=question_id, evaluated_at=TIMESTAMP,
        mappings=build_mappings(system_b_id, question, TIMESTAMP, active=True),
        lifecycles=[], acceptances=[],
    )
    assert provider.evaluate(**system_b).outcome == "UNRESOLVED"
    with pytest.raises(SharedKernelError, match="Acceptance references a missing linked record"):
        provider.evaluate(**dict(system_b, acceptances=system_a["acceptances"]))


@pytest.mark.parametrize(("decision", "outcome"), [(None, "UNRESOLVED"), ("REJECTED", "UNSUPPORTED")])
def test_objective_with_no_measure_or_reason(provider, decision, outcome):
    """Check the recorded human decision, not the document's content."""
    inputs = _evaluate_inputs(
        provider, "Q-C06-6.2-003", lambda evidence: decision if evidence == "EVD-S5-25" else None,
    )
    assert provider.evaluate(**inputs).outcome == outcome


def test_matching_hash_without_human_acceptance_is_unresolved(provider, tmp_path):
    inputs = _evaluate_inputs(provider, CRITERIA, lambda _: None)
    mapping, = inputs["mappings"]
    payload = b"Synthetic integrity test fixture"
    path = tmp_path / "integrity.txt"
    path.write_bytes(payload)
    declared = sha256(payload).hexdigest()
    lifecycle = verify_evidence_integrity(
        mapping=mapping,
        manifest=manifest(assessment_id=inputs["assessment_id"], evidence_items=[{
            "evidence_id": mapping["evidence_id"], "path": path.name, "media_type": "text/plain",
            "declared_sha256": declared,
        }]),
        evidence_root=tmp_path, recorded_at=TIMESTAMP, recorded_by="KERNEL.TEST",
    )
    assert lifecycle.state == "INTEGRITY_VERIFIED"
    assert lifecycle.sha256 == declared
    inputs["lifecycles"] = [lifecycle]
    assert provider.evaluate(**inputs).outcome == "UNRESOLVED"


def test_every_all_of_question_requires_each_source(provider):
    rows = _read_json(PACK_DIR / "evidence_map.json")["mappings"]
    all_of_rows = [row for row in rows if row["combination_rule"] == "ALL_OF"]
    assert all_of_rows
    for row in all_of_rows:
        question_id = row["question_id"]
        omitted = f"EVD-{row['evidence_id']}"
        inputs = _evaluate_inputs(
            provider, question_id, lambda evidence: None if evidence == omitted else "ACCEPTED",
        )
        assert provider.evaluate(**inputs).outcome != "SUPPORTED", (question_id, omitted)


def test_procedure_acceptances_cannot_support_questions_that_name_records_or_registers(provider):
    questions = [q for q in provider.spec.questions if RECORDS_AND_REGISTERS.intersection(q.evidence_ids)]
    assert questions
    for question in questions:
        inputs = _evaluate_inputs(
            provider, question.question_id, lambda evidence: "ACCEPTED" if evidence in PROCEDURES else None,
        )
        assert provider.evaluate(**inputs).outcome != "SUPPORTED", question.question_id


def test_requirements_and_questions_trace_both_ways(provider):
    directory = ROOT / "requirements"
    requirements = (directory / "clause06_requirements.md").read_text(encoding="utf-8")
    traceability = (directory / "clause06_traceability.md").read_text(encoding="utf-8")
    retained, dropped_heading, _ = requirements.partition("\n## Topics dropped\n")
    assert dropped_heading
    statement_ids = set(re.findall(r"^\| (R-6[\d.]*-\d+) \|", retained, re.MULTILINE))
    links = re.findall(r"^\| (Q-C06-6[\d.]*-\d+) \| (R-6[\d.]*-\d+) \|", traceability, re.MULTILINE)
    statements_by_question = dict(links)
    assert len(links) == len(statements_by_question)
    assert statements_by_question.keys() == {q.question_id for q in provider.spec.questions}
    assert set(statements_by_question.values()) == statement_ids
    for question in provider.spec.questions:
        assert statements_by_question[question.question_id].startswith(f"R-{question.requirement_ref}-")
