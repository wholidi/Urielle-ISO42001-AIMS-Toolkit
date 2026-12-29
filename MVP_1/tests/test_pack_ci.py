"""Integrity and evidence inventory checks for production assessment packs."""

import json
import re
import warnings
from pathlib import Path

import pytest

from agentic_assessment.clause05.validation import validate_clause05_configuration
from agentic_assessment.generic_workflow.canonicalization import WorkflowError, parse_json
from agentic_assessment.generic_workflow.json_pack_provider import JsonPackProvider
from agentic_assessment.generic_workflow.json_pack_validation import JsonPackRules, validate_json_pack
from agentic_assessment.generic_workflow.provider import ProviderRegistry
from test_json_pack_provider import CLAUSE05_REGISTRATION

REPO = Path(__file__).resolve().parents[2]
PACK_FILES = {"questions.json", "evidence_map.json"}
PACK_KEY = re.compile(r"clause[0-9]{2}")
ARTIFACT_ID = r"S[1-6]-[0-9]{2}"
TEMPLATE_NAME = re.compile(rf"({ARTIFACT_ID})(?:_|\.)")

# 00_Common_Rules.md section 7. Clause 05 uses its frozen inventory.
RESERVED = {
    "clause04": (),
    "clause05": ((5, 1, 15),),
    "clause06": ((5, 16, 27), (4, 1, 4)),
    "clause07": ((5, 28, 39),),
    "clause08": ((2, 1, 4), (3, 1, 3), (4, 5, 7)),
    "clause09": ((3, 4, 6), (5, 40, 46)),
    "clause10": ((4, 8, 12),),
}

# Only the owner approves entries in this table.
SHARED = {
    "clause06": {
        "S5-02": "clause05",
        "S5-05": "clause05",
        "S5-10": "clause05",
        "S5-11": "clause05",
        "S5-15": "clause05",
    },
}


def _read_json(path):
    try:
        return parse_json(path.read_bytes())
    except (OSError, WorkflowError) as error:
        raise AssertionError(f"{path}: {error}") from error


def _discover(assessment_root):
    legacy = assessment_root / "clause05"
    pack_root = assessment_root / "packs"
    packs = {"clause05": legacy}
    assert legacy.is_dir(), f"Legacy pack is missing: {legacy}"
    if pack_root.exists():
        assert pack_root.is_dir(), f"Pack root must be a directory: {pack_root}"
        for directory in sorted(pack_root.iterdir()):
            if directory.is_dir():
                key = directory.name
                assert PACK_KEY.fullmatch(key), f"Invalid pack directory name: {directory}"
                assert key not in packs, f"{key} already has a legacy pack location"
                packs[key] = directory
    return packs


def _read_pins(pack_root, pack_keys):
    path = pack_root / "pins.json"
    if not path.exists():
        return {}
    pins = _read_json(path)
    assert isinstance(pins, dict), f"{path} must be an object keyed by pack directory name"
    assert pins.keys() <= pack_keys, f"Pin records for unknown packs: {sorted(pins.keys() - pack_keys)}"
    for key, pin in pins.items():
        assert isinstance(pin, dict) and pin.keys() == {"provider_id", "revision", "descriptor_digest"}, (
            f"{key}: pin requires provider_id, revision and descriptor_digest"
        )
        digest = pin["descriptor_digest"]
        assert isinstance(digest, str) and re.fullmatch(r"[0-9a-f]{64}", digest), (
            f"{key}: descriptor_digest must be 64 lowercase hexadecimal characters"
        )
    return pins


def _numeric_rules(key, bank):
    clause = str(int(key.removeprefix("clause")))
    subclause = rf"{clause}(?:\.[0-9]+)+"
    questions = bank.get("questions") if isinstance(bank, dict) else None
    patterns = {}
    if isinstance(questions, list):
        for row in questions:
            ref = row.get("clause_ref") if isinstance(row, dict) else None
            if isinstance(ref, str) and re.fullmatch(subclause, ref):
                patterns[ref] = rf"{re.escape(ref)}(?:\.[0-9]+)*(?:/[A-Z0-9._-]+)?"
    prefix = f"C{key[-2:]}"
    assert patterns, f"{key}: no question has a valid subclause for clause {clause}"
    return JsonPackRules(
        clause=clause,
        requirement_patterns=patterns,
        question_prefix=f"Q-{prefix}",
        question_id_pattern=rf"Q-{prefix}-{subclause}-[0-9]{{3}}",
        mapping_prefix=f"{prefix}MAP",
        mapping_id_pattern=rf"{prefix}MAP-{subclause}-[0-9]{{3}}-[A-Z]",
        artifact_id_pattern=ARTIFACT_ID,
    )


def _read_pack(key, directory):
    if key == "clause05":
        assert not (directory / "pins.json").exists(), "clause05: pins belong outside the pack"
    else:
        contents = {item.name for item in directory.iterdir()}
        assert contents == PACK_FILES, (
            f"{key}: pack must contain only {sorted(PACK_FILES)}; "
            f"missing {sorted(PACK_FILES - contents)}, unexpected {sorted(contents - PACK_FILES)}"
        )
    bank = _read_json(directory / "questions.json")
    evidence = _read_json(directory / "evidence_map.json")
    if key == "clause05":
        rules = CLAUSE05_REGISTRATION["rules"]
        validate_clause05_configuration(bank, evidence)
    else:
        rules = _numeric_rules(key, bank)
    try:
        validate_json_pack(bank, evidence, rules)
    except WorkflowError as error:
        raise AssertionError(f"{key}: {error}") from error
    return rules, set(evidence["artifact_catalog"]), {row["evidence_id"] for row in evidence["mappings"]}


def _check_packs(assessment_root, evidence_root):
    packs = _discover(assessment_root)
    pins = _read_pins(assessment_root / "packs", packs.keys())
    assert evidence_root.is_dir(), f"Evidence repository is missing: {evidence_root}"
    artifacts = set()
    for path in evidence_root.rglob("*"):
        match = TEMPLATE_NAME.match(path.name)
        if match and path.is_file() and path.resolve().is_relative_to(evidence_root.resolve()):
            artifacts.add(match[1])

    blocks = {
        key: {f"S{section}-{index:02}" for section, first, last in ranges
              for index in range(first, last + 1)}
        for key, ranges in RESERVED.items()
    }
    owners = {}
    registrations = []
    for key, directory in packs.items():
        rules, catalog, mapped = _read_pack(key, directory)
        shared = SHARED.get(key, {})
        for evidence_id, owner in shared.items():
            assert owner != key and evidence_id in blocks.get(owner, ()), (
                f"{key}: shared evidence ID {evidence_id} must be in the reserved block "
                f"of a different pack, but names {owner}"
            )
        owned_catalog = catalog - shared.keys()
        for evidence_id in sorted(owned_catalog):
            assert evidence_id not in owners, (
                f"{evidence_id}: appears in both {owners.get(evidence_id)} and {key}"
            )
            owners[evidence_id] = key
        assert key in blocks, f"{key}: no reserved evidence block in 00_Common_Rules.md section 7"
        block = blocks[key]
        assert owned_catalog <= block, f"{key}: IDs outside its reserved block: {sorted(owned_catalog - block)}"
        assert mapped <= artifacts, f"{key}: mapped IDs with no evidence file: {sorted(mapped - artifacts)}"
        unused = (catalog | (artifacts & block)) - mapped
        assert not unused, f"{key}: evidence IDs with no mapping: {sorted(unused)}"
        if key in pins:
            pin = pins[key]
            provider = JsonPackProvider(directory, provider_id=pin["provider_id"],
                                        revision=pin["revision"], rules=rules)
            registrations.append((provider, pin["descriptor_digest"]))
    ProviderRegistry(registrations)
    return tuple(sorted(packs.keys() - pins.keys()))


def test_production_packs_pass_integrity_checks():
    unpinned = _check_packs(REPO / "MVP_1" / "agentic_assessment", REPO / "Evidence_Repository")
    if unpinned:
        warnings.warn(f"Unpinned packs (integrity checks passed): {', '.join(unpinned)}",
                      pytest.PytestWarning, stacklevel=1)


@pytest.fixture
def synthetic_inventory(tmp_path):
    assessment = tmp_path / "agentic_assessment"
    legacy = assessment / "clause05"
    pack = assessment / "packs" / "clause06"
    pack.mkdir(parents=True)
    legacy.mkdir()
    for filename in PACK_FILES:
        (legacy / filename).write_bytes(
            (REPO / "MVP_1" / "agentic_assessment" / "clause05" / filename).read_bytes()
        )
    (pack / "questions.json").write_text(json.dumps(dict(
        schema_version="1.0.0", clause="6", source="Synthetic test fixture", questions=[dict(
            question_id="Q-C06-6.1.2-001", clause_ref="6.1.2", requirement_ref="6.1.2/TOY",
            question_text="Is the synthetic event recorded?", mandatory=True,
            human_acceptance_required=True, applicability="APPLICABLE",
        )],
    )), encoding="utf-8")
    (pack / "evidence_map.json").write_text(json.dumps(dict(
        schema_version="1.0.0", clause="6", artifact_catalog=["S5-16"], mappings=[dict(
            mapping_id="C06MAP-6.1.2-001-A", question_id="Q-C06-6.1.2-001", clause_ref="6.1.2",
            evidence_id="S5-16", evidence_role="PRIMARY", combination_rule="ALL_OF",
            claim_supported="Synthetic event record.", human_acceptance_required=True,
        )],
    )), encoding="utf-8")
    evidence = tmp_path / "Evidence_Repository"
    evidence.mkdir()
    for index in range(1, 17):
        (evidence / f"S5-{index:02}_Synthetic.txt").touch()
    return assessment, pack, evidence


def test_healthy_unpinned_pack_is_discovered(synthetic_inventory):
    assessment, _, evidence = synthetic_inventory
    assert _check_packs(assessment, evidence) == ("clause05", "clause06")


@pytest.mark.parametrize(("change", "message"), [
    ("missing_artifact", "mapped IDs with no evidence file"),
    ("unused_template", "evidence IDs with no mapping"),
    ("pin_inside", "pack must contain only"),
    ("outside_block", "IDs outside its reserved block"),
    ("duplicate_across_packs", "appears in both clause05 and clause06"),
])
def test_pack_inventory_rejects_invalid_content(synthetic_inventory, change, message):
    assessment, pack, evidence = synthetic_inventory
    if change == "missing_artifact":
        (evidence / "S5-16_Synthetic.txt").unlink()
    elif change == "unused_template":
        (evidence / "S5-17_Synthetic.txt").touch()
    elif change == "pin_inside":
        (pack / "pins.json").write_text("{}", encoding="utf-8")
    else:
        path = pack / "evidence_map.json"
        new_id = "S5-28" if change == "outside_block" else "S5-01"
        path.write_text(path.read_text(encoding="utf-8").replace("S5-16", new_id), encoding="utf-8")
    with pytest.raises(AssertionError, match=message):
        _check_packs(assessment, evidence)


@pytest.mark.parametrize("evidence_id", ["S5-02", "S5-03"])
def test_pack_reuse_requires_owner_approval(synthetic_inventory, evidence_id):
    assessment, pack, evidence = synthetic_inventory
    path = pack / "evidence_map.json"
    evidence_map = json.loads(path.read_text(encoding="utf-8"))
    evidence_map["artifact_catalog"].append(evidence_id)
    evidence_map["mappings"].append(dict(
        evidence_map["mappings"][0], mapping_id="C06MAP-6.1.2-001-B", evidence_id=evidence_id,
    ))
    path.write_text(json.dumps(evidence_map), encoding="utf-8")

    if evidence_id == "S5-02":
        assert _check_packs(assessment, evidence) == ("clause05", "clause06")
    else:
        with pytest.raises(AssertionError, match="appears in both clause05 and clause06"):
            _check_packs(assessment, evidence)


def test_shared_evidence_id_must_be_in_owner_block(synthetic_inventory, monkeypatch):
    assessment, _, evidence = synthetic_inventory
    monkeypatch.setitem(SHARED, "clause06", {**SHARED["clause06"], "S5-16": "clause05"})
    with pytest.raises(AssertionError, match="clause06: shared evidence ID S5-16 .* clause05"):
        _check_packs(assessment, evidence)
