"""S2 parity and fail-closed checks for the deterministic JSON-pack provider."""

import json
from dataclasses import replace
from pathlib import Path
from shutil import copytree

import pytest

from agentic_assessment.clause05.config import load_question_bank
from agentic_assessment.generic_workflow.canonicalization import WorkflowError
from agentic_assessment.generic_workflow.clause05_provider import Clause05Provider
from agentic_assessment.generic_workflow.json_pack_provider import JsonPackProvider, report_pack_digests
from agentic_assessment.generic_workflow.json_pack_validation import JsonPackRules
from agentic_assessment.generic_workflow.provider import ProviderRegistry, build_mappings
from agentic_assessment.shared_kernel.validation import SharedKernelError
from test_clause05_kernel_integration import ASSESSMENT_ID, TIMESTAMP, _acceptance, _lifecycle
from test_generic_workflow_execution import NOW, Demonstration
from test_generic_workflow_finalization import final_demo, read_bundle

CLAUSE05_DIR = Path(__file__).resolve().parents[1] / "agentic_assessment" / "clause05"
TOY_DIR = Path(__file__).resolve().parent / "fixtures" / "packs" / "toy"
CLAUSE05_IDS = tuple(row["question_id"] for row in load_question_bank()["questions"])
CLAUSE05_PIN = "70f73e6c9071099c7065cabf1df1281af9a5edd7727ea3ff0157752ed189bfe3"
# Computed independently from the fixture JSON and its expected descriptor projection.
TOY_PIN = "f0c314284dc84adf150c184d4170ee49e46689fb2f5f540fd888ea48ee990d26"
CLAUSE05_REGISTRATION = dict(
    provider_id="CLAUSE05",
    revision="PHASE04-1",
    rules=JsonPackRules(
        clause="5",
        requirement_patterns={"5.1": r"5\.1", "5.2": r"5\.2", "5.3": r"5\.3"},
        question_prefix="Q-C05",
        question_id_pattern=r"Q-C05-5\.[123]-[0-9]{3}",
        mapping_prefix="C05MAP",
        mapping_id_pattern=r"C05MAP-5\.[123]-[0-9]{3}-[A-Z]",
        artifact_id_pattern=r"S5-[0-9]{2}",
        question_counts={"5.1": 6, "5.2": 8, "5.3": 7},
        artifact_inventory=frozenset(f"S5-{index:02d}" for index in range(1, 16)),
    ),
)
TOY_REGISTRATION = dict(
    provider_id="SYNTHETIC-TOY",
    revision="PACK-1",
    rules=JsonPackRules(
        clause="9",
        requirement_patterns={"9.1": r"9\.1/REHEARSAL", "9.2": r"9\.2"},
        question_prefix="Q-TOY",
        question_id_pattern=r"Q-TOY-9\.[12]-[0-9]{3}",
        mapping_prefix="TOYMAP",
        mapping_id_pattern=r"TOYMAP-9\.[12]-[0-9]{3}-[A-Z]",
        artifact_id_pattern=r"TOY-[0-9]{2}",
    ),
)
RESOURCE = "Q-C05-5.1-004"
ANY_OF = "Q-C05-5.1-003"
CONDITIONAL = "Q-C05-5.2-006"


@pytest.fixture(scope="module")
def clause05_providers():
    return Clause05Provider(), JsonPackProvider(CLAUSE05_DIR, **CLAUSE05_REGISTRATION)


@pytest.fixture
def toy_copy(tmp_path):
    return copytree(TOY_DIR, tmp_path / "toy")


def test_clause05_descriptor_and_digest_report(clause05_providers):
    frozen, generic = clause05_providers
    spec = generic.spec
    assert len(spec.questions) == 21
    assert spec == frozen.spec
    assert spec.digest == frozen.spec.digest == CLAUSE05_PIN
    report = report_pack_digests(CLAUSE05_DIR, **CLAUSE05_REGISTRATION)
    assert report.provider_id == spec.provider_id
    assert report.revision == spec.revision
    assert report.question_bank_digest == spec.question_bank_digest
    assert report.configuration_digest == spec.configuration_digest
    assert report.coverage_digest == spec.coverage_digest
    assert report.descriptor_digest == CLAUSE05_PIN


def _evaluate_inputs(provider, question_id, decision_for, *, active=True):
    question = next(question for question in provider.spec.questions if question.question_id == question_id)
    mappings = build_mappings(ASSESSMENT_ID, question, TIMESTAMP, active=active)
    lifecycles, acceptances = [], []
    for mapping in mappings:
        state = decision_for(mapping["evidence_id"])
        if state in ("ACCEPTED", "REJECTED"):
            lifecycle, acceptance = _acceptance(mapping, state)
            lifecycles.append(lifecycle)
            acceptances.append(acceptance)
        elif state is not None:
            lifecycle = _lifecycle(mapping, state)
            if state == "INTEGRITY_VERIFIED":
                lifecycle = replace(lifecycle, sha256="a" * 64)
            lifecycles.append(lifecycle)
    return dict(
        assessment_id=ASSESSMENT_ID, question_id=question_id, evaluated_at=TIMESTAMP,
        mappings=mappings, lifecycles=lifecycles, acceptances=acceptances,
    )


def _assert_evaluation(providers, inputs, outcome):
    frozen, generic = providers
    actual = generic.evaluate(**inputs)
    assert actual == frozen.evaluate(**inputs)
    assert actual.outcome == outcome
    credited = tuple(sorted(row.acceptance_id for row in inputs["acceptances"]
                            if row.decision == "ACCEPTED" and row.question_id == inputs["question_id"]))
    assert actual.accepted_evidence_acceptance_ids == (credited if outcome == "SUPPORTED" else ())


@pytest.mark.parametrize("question_id", CLAUSE05_IDS)
@pytest.mark.parametrize(("state", "expected"), [
    pytest.param("ACCEPTED", "SUPPORTED", id="full-human-acceptance"),
    pytest.param("REJECTED", "UNSUPPORTED", id="all-rejected"),
    pytest.param("INTEGRITY_VERIFIED", "UNRESOLVED", id="hash-only"),
])
def test_clause05_every_question_evaluation(clause05_providers, question_id, state, expected):
    inputs = _evaluate_inputs(clause05_providers[0], question_id, lambda _: state)
    _assert_evaluation(clause05_providers, inputs, expected)


@pytest.mark.parametrize(("question_id", "accepted", "otherwise", "expected"), [
    pytest.param(RESOURCE, "EVD-S5-15", None, "UNRESOLVED", id="all-of-primary-only"),
    pytest.param(RESOURCE, "EVD-S5-05", "UNABLE_TO_ESTABLISH", "UNRESOLVED",
                 id="all-of-corroborating-only"),
    pytest.param(RESOURCE, "EVD-S5-15", "REJECTED", "UNSUPPORTED", id="all-of-mixed-decisions"),
    pytest.param(ANY_OF, "EVD-S5-05", "REJECTED", "SUPPORTED", id="any-of-mixed-decisions"),
    pytest.param(ANY_OF, None, "UNABLE_TO_ESTABLISH", "UNRESOLVED", id="any-of-failed-lifecycle"),
])
def test_clause05_partial_and_mixed_evaluation(clause05_providers, question_id, accepted, otherwise, expected):
    inputs = _evaluate_inputs(
        clause05_providers[0], question_id, lambda eid: "ACCEPTED" if eid == accepted else otherwise,
    )
    _assert_evaluation(clause05_providers, inputs, expected)


def test_clause05_inactive_conditional_mapping(clause05_providers):
    inputs = _evaluate_inputs(clause05_providers[0], CONDITIONAL, lambda _: None, active=False)
    _assert_evaluation(clause05_providers, inputs, "UNRESOLVED")


def test_clause05_acceptance_for_another_question_receives_no_credit(clause05_providers):
    provider = clause05_providers[0]
    inputs = _evaluate_inputs(provider, RESOURCE, lambda _: None)
    other = _evaluate_inputs(provider, ANY_OF, lambda eid: "ACCEPTED" if eid == "EVD-S5-05" else None)
    inputs["mappings"] += other["mappings"]
    inputs["lifecycles"] += other["lifecycles"]
    inputs["acceptances"] += other["acceptances"]
    _assert_evaluation(clause05_providers, inputs, "UNRESOLVED")


@pytest.mark.parametrize(("mutation", "error"), [
    ("scope", "[Rr]untime mapping"),
    ("unconfigured", "unconfigured evidence mapping"),
    ("duplicate_decision", "Multiple acceptance records"),
    ("inactive_mapping", "IN_SCOPE"),
])
def test_clause05_runtime_failures_match(clause05_providers, mutation, error):
    inputs = _evaluate_inputs(clause05_providers[0], CONDITIONAL, lambda _: "ACCEPTED")
    mapping, = inputs["mappings"]
    acceptance, = inputs["acceptances"]
    if mutation == "scope":
        inputs.update(mappings=[dict(mapping, requirement_ref="5.1")], lifecycles=[], acceptances=[])
    elif mutation == "unconfigured":
        inputs.update(mappings=[dict(mapping, mapping_id="MAP-UNKNOWN")], lifecycles=[], acceptances=[])
    elif mutation == "duplicate_decision":
        inputs["acceptances"].append(replace(acceptance, acceptance_id="ACC-SECOND-DECISION"))
    else:
        inputs["mappings"] = [dict(mapping, mapping_status="PROPOSED")]
    for provider in clause05_providers:
        with pytest.raises(SharedKernelError, match=error):
            provider.evaluate(**inputs)


@pytest.mark.parametrize(("condition", "expected", "reject"), [
    ("APPLICABLE", "SUPPORTED", None),
    ("NOT_APPLICABLE", "NOT_APPLICABLE", RESOURCE),
    ("UNDETERMINED", "UNRESOLVED", None),
])
def test_clause05_governed_workflow_parity(clause05_providers, tmp_path, condition, expected, reject):
    results = []
    for provider, dirname in zip(clause05_providers, ("frozen", "generic"), strict=True):
        root = tmp_path / dirname
        root.mkdir()
        demo = Demonstration(provider, root)
        demo.registry = ProviderRegistry([(provider, CLAUSE05_PIN)])
        demo.applicability(condition)
        active = [q for q in provider.spec.questions if not q.condition_id or condition == "APPLICABLE"]
        demo.evidence(active, reject=reject)
        result = demo.workflow().run(demo.req, now=NOW)
        assert result.state == "COMPLETED", result.reason
        atomic = {row["question_id"]: row for row in result.report["atomic"]}
        assert len(atomic) == 21
        assert atomic[CONDITIONAL]["outcome"] == expected
        if reject:
            assert result.report["requirements"]["5.1"] == "UNSUPPORTED"
            assert [row["question_id"] for row in result.report["findings"]] == [reject]
        results.append(result)
    assert results[0] == results[1]


def test_data_only_toy_pack_finishes_governed_workflow(tmp_path):
    provider = JsonPackProvider(TOY_DIR, **TOY_REGISTRATION)
    demo, workflow, destination = final_demo(tmp_path, provider)
    demo.registry = ProviderRegistry([(provider, TOY_PIN)])
    demo.applicability("APPLICABLE")
    demo.evidence(provider.spec.questions)
    result = workflow().run(demo.req, now=NOW)
    assert result.state == "COMPLETED", (result.reason, result.gate_results)
    assert result.publication_status == "VERIFIED_COMMITTED"
    assert result.report["report_state"]["status"] == "FINAL"
    assert result.report["requirements"] == {"9.1/REHEARSAL": "SUPPORTED", "9.2": "SUPPORTED"}
    assert {row["question_id"]: len(row["accepted_evidence_acceptance_ids"])
            for row in result.report["atomic"]} == {"Q-TOY-9.1-001": 2, "Q-TOY-9.2-001": 1}
    assert read_bundle(destination)["report.json"]["requirements"] == result.report["requirements"]


@pytest.mark.parametrize(("filename", "path", "value", "code"), [
    pytest.param("questions.json", ("questions", 1, "question_id"), "Q-TOY-9.1-001",
                 "duplicate_pack_question_id", id="duplicate-question"),
    pytest.param("evidence_map.json", ("mappings", 0, "evidence_id"), "TOY-99",
                 "unknown_pack_artifact", id="unknown-evidence"),
    pytest.param("evidence_map.json", ("mappings", 0, "question_id"), "Q-TOY-9.1-999",
                 "unknown_pack_question", id="missing-question"),
    pytest.param("evidence_map.json", ("mappings", 0, "combination_rule"), "MAJORITY",
                 "invalid_pack_combination_rule", id="bad-combination-rule"),
    pytest.param("questions.json", ("questions", 0, "question_id"), "Q-TOY-9.1-01",
                 "invalid_pack_question_id", id="bad-id-pattern"),
    pytest.param("evidence_map.json", ("mappings", 0, "extra"), True,
                 "invalid_pack_object_fields", id="extra-field"),
    pytest.param("questions.json", ("questions", 0, "human_acceptance_required"), False,
                 "invalid_pack_question", id="acceptance-disabled"),
    pytest.param("evidence_map.json", ("mappings", 2, "applicability_condition"), " ",
                 "invalid_pack_mapping", id="blank-condition"),
])
def test_invalid_pack_rows_fail_closed(toy_copy, filename, path, value, code):
    source = toy_copy / filename
    document = json.loads(source.read_bytes())
    row = document
    for part in path[:-1]:
        row = row[part]
    row[path[-1]] = value
    source.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(WorkflowError) as error:
        JsonPackProvider(toy_copy, **TOY_REGISTRATION)
    assert error.value.code == code
    assert error.value.path[:2] == path[:2]


@pytest.mark.parametrize("filename", ["questions.json", "evidence_map.json"])
def test_missing_pack_file_fails_closed(toy_copy, filename):
    (toy_copy / filename).unlink()
    with pytest.raises(WorkflowError, match="unreadable_pack_file") as error:
        JsonPackProvider(toy_copy, **TOY_REGISTRATION)
    assert error.value.path == (filename,)


@pytest.mark.parametrize(("content", "code"), [
    (b'{"clause":', "invalid_json"),
    (b'{"clause":"9","clause":"9"}', "duplicate_json_key"),
])
def test_invalid_json_fails_closed(toy_copy, content, code):
    (toy_copy / "questions.json").write_bytes(content)
    with pytest.raises(WorkflowError, match=code) as error:
        JsonPackProvider(toy_copy, **TOY_REGISTRATION)
    assert error.value.path[0] == "questions.json"


def test_pin_ignores_formatting_and_rejects_condition_tampering(toy_copy):
    source = toy_copy / "evidence_map.json"
    evidence = json.loads(source.read_bytes())
    source.write_text(json.dumps(evidence, indent=2, sort_keys=True), encoding="utf-8")
    original = JsonPackProvider(toy_copy, **TOY_REGISTRATION)
    ProviderRegistry([(original, TOY_PIN)])

    evidence["mappings"][2]["applicability_condition"] = "Synthetic condition changed."
    source.write_text(json.dumps(evidence), encoding="utf-8")
    changed = JsonPackProvider(toy_copy, **TOY_REGISTRATION)
    assert original.spec.digest == TOY_PIN
    assert changed.spec.question_bank_digest == original.spec.question_bank_digest
    assert changed.spec.questions[1].condition_digest != original.spec.questions[1].condition_digest
    with pytest.raises(WorkflowError, match="untrusted_provider"):
        ProviderRegistry([(changed, TOY_PIN)])
