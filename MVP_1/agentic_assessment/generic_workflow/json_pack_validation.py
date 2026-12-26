"""Structural and relationship validation for deterministic JSON packs."""

import re
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass

from .canonicalization import WorkflowError

# Match the identifier and reference constraints in the frozen v2 contracts.
_QUESTION_ID = re.compile(r"Q-[A-Z0-9][A-Z0-9._-]{2,95}")
_ARTIFACT_ID = re.compile(r"[A-Z0-9][A-Z0-9._-]{2,95}")  # Suffix of EVD-…
_REQUIREMENT_REF = re.compile(r"[0-9]+(?:\.[0-9]+)*(?:/[A-Z0-9._-]+)?")
_QUESTION_FIELDS = {
    "question_id", "clause_ref", "requirement_ref", "question_text", "mandatory",
    "applicability", "human_acceptance_required",
}
_MAPPING_FIELDS = {
    "mapping_id", "question_id", "clause_ref", "evidence_id", "evidence_role",
    "combination_rule", "claim_supported", "human_acceptance_required",
}


@dataclass(frozen=True)
class JsonPackRules:
    """Caller-owned registration rules.

    Requirement patterns are keyed by allowed subclause and matched in full.
    ID patterns are also matched in full. Prefixes exclude the separator before
    the subclause (for example, Q-C05 and C05MAP).
    """

    clause: str
    requirement_patterns: Mapping[str, str]
    question_prefix: str
    question_id_pattern: str
    mapping_prefix: str
    mapping_id_pattern: str
    artifact_id_pattern: str
    question_counts: Mapping[str, int] | None = None
    artifact_inventory: frozenset[str] | None = None


def _matches(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def _compile(pattern, field):
    if not _nonblank(pattern):
        raise WorkflowError("invalid_pack_pattern", (field,))
    try:
        return re.compile(pattern)
    except re.error as error:
        raise WorkflowError("invalid_pack_pattern", (field,)) from error


def _object(value, fields, path):
    if type(value) is not dict or value.keys() != fields:
        raise WorkflowError("invalid_pack_object_fields", path)


def _rows(value, field):
    if type(value) is not list or not value:
        raise WorkflowError("invalid_pack_list", (field,))
    return value


def validate_json_pack(question_bank, evidence_map, rules: JsonPackRules) -> None:
    """Validate a parsed JSON pair against trusted registration rules."""
    if (not isinstance(rules, JsonPackRules)
            or not all(map(_nonblank, (rules.clause, rules.question_prefix, rules.mapping_prefix)))
            or not isinstance(rules.requirement_patterns, Mapping)
            or not rules.requirement_patterns
            or not all(map(_nonblank, rules.requirement_patterns))):
        raise WorkflowError("invalid_pack_rules")
    requirements = {
        ref: _compile(pattern, "requirement_patterns")
        for ref, pattern in rules.requirement_patterns.items()
    }
    question_id_pattern = _compile(rules.question_id_pattern, "question_id_pattern")
    mapping_id_pattern = _compile(rules.mapping_id_pattern, "mapping_id_pattern")
    artifact_pattern = _compile(rules.artifact_id_pattern, "artifact_id_pattern")
    counts = rules.question_counts
    if counts is not None and (
        not isinstance(counts, Mapping) or not counts.keys() <= requirements.keys()
        or any(type(count) is not int or count <= 0 for count in counts.values())
    ):
        raise WorkflowError("invalid_pack_rules", ("question_counts",))
    inventory = rules.artifact_inventory
    if inventory is not None and (
        not isinstance(inventory, frozenset) or not inventory
        or not all(_matches(_ARTIFACT_ID, item) and _matches(artifact_pattern, item)
                   for item in inventory)
    ):
        raise WorkflowError("invalid_pack_rules", ("artifact_inventory",))

    _object(question_bank, {"schema_version", "clause", "source", "questions"}, ("questions.json",))
    _object(evidence_map, {"schema_version", "clause", "artifact_catalog", "mappings"},
            ("evidence_map.json",))
    for filename, document in (("questions.json", question_bank), ("evidence_map.json", evidence_map)):
        if document["schema_version"] != "1.0.0" or document["clause"] != rules.clause:
            raise WorkflowError("invalid_pack_version_or_clause", (filename,))
    if not _nonblank(question_bank["source"]):
        raise WorkflowError("invalid_pack_source", ("questions.json", "source"))

    questions = {}
    for index, question in enumerate(_rows(question_bank["questions"], "questions")):
        path = ("questions", index)
        _object(question, _QUESTION_FIELDS, path)
        qid, clause = question["question_id"], question["clause_ref"]
        if not _matches(_QUESTION_ID, qid) or not _matches(question_id_pattern, qid):
            raise WorkflowError("invalid_pack_question_id", (*path, "question_id"))
        if qid in questions:
            raise WorkflowError("duplicate_pack_question_id", (*path, "question_id"))
        stem, _, sequence = qid.rpartition("-")
        if not isinstance(clause, str) or clause not in requirements or (
            stem != f"{rules.question_prefix}-{clause}" or not sequence
        ):
            raise WorkflowError("invalid_pack_question_clause", (*path, "clause_ref"))
        ref = question["requirement_ref"]
        if not _matches(_REQUIREMENT_REF, ref) or not _matches(requirements[clause], ref):
            raise WorkflowError("invalid_pack_requirement_ref", (*path, "requirement_ref"))
        if (not _nonblank(question["question_text"]) or question["mandatory"] is not True
                or question["human_acceptance_required"] is not True
                or question["applicability"] not in ("APPLICABLE", "CONDITIONAL")):
            raise WorkflowError("invalid_pack_question", path)
        questions[qid] = question
    if counts is not None and Counter(q["clause_ref"] for q in questions.values()) != counts:
        raise WorkflowError("invalid_pack_question_distribution", ("questions",))

    catalog = set()
    for index, evidence_id in enumerate(_rows(evidence_map["artifact_catalog"], "artifact_catalog")):
        path = ("artifact_catalog", index)
        if not _matches(_ARTIFACT_ID, evidence_id) or not _matches(artifact_pattern, evidence_id):
            raise WorkflowError("invalid_pack_artifact_id", path)
        if evidence_id in catalog:
            raise WorkflowError("duplicate_pack_artifact_id", path)
        catalog.add(evidence_id)
    if inventory is not None and catalog != inventory:
        raise WorkflowError("invalid_pack_artifact_inventory", ("artifact_catalog",))

    mapping_ids, mapping_pairs = set(), set()
    rules_by_question = {}
    for index, mapping in enumerate(_rows(evidence_map["mappings"], "mappings")):
        path = ("mappings", index)
        if type(mapping) is not dict:
            raise WorkflowError("invalid_pack_object_fields", path)
        rule = mapping.get("combination_rule")
        if rule not in ("ALL_OF", "ANY_OF", "CONDITIONAL"):
            raise WorkflowError("invalid_pack_combination_rule", (*path, "combination_rule"))
        conditional = rule == "CONDITIONAL"
        fields = _MAPPING_FIELDS | {"applicability_condition"} if conditional else _MAPPING_FIELDS
        _object(mapping, fields, path)
        mid, qid, evidence_id = mapping["mapping_id"], mapping["question_id"], mapping["evidence_id"]
        if not _matches(mapping_id_pattern, mid):
            raise WorkflowError("invalid_pack_mapping_id", (*path, "mapping_id"))
        if mid in mapping_ids:
            raise WorkflowError("duplicate_pack_mapping_id", (*path, "mapping_id"))
        if not isinstance(qid, str) or qid not in questions:
            raise WorkflowError("unknown_pack_question", (*path, "question_id"))
        question = questions[qid]
        clause = question["clause_ref"]
        sequence = qid.rsplit("-", 1)[1]
        stem, _, suffix = mid.rpartition("-")
        if mapping["clause_ref"] != clause or stem != f"{rules.mapping_prefix}-{clause}-{sequence}" or not suffix:
            raise WorkflowError("invalid_pack_mapping_identity", path)
        if not isinstance(evidence_id, str) or evidence_id not in catalog:
            raise WorkflowError("unknown_pack_artifact", (*path, "evidence_id"))
        if (qid, evidence_id) in mapping_pairs:
            raise WorkflowError("duplicate_pack_question_artifact", path)
        if (mapping["evidence_role"] not in ("PRIMARY", "CORROBORATING", "CONDITIONAL")
                or mapping["human_acceptance_required"] is not True
                or not _nonblank(mapping["claim_supported"])
                or (conditional and not _nonblank(mapping["applicability_condition"]))):
            raise WorkflowError("invalid_pack_mapping", path)
        if conditional != (question["applicability"] == "CONDITIONAL"):
            raise WorkflowError("inconsistent_pack_applicability", path)
        if rules_by_question.setdefault(qid, rule) != rule:
            raise WorkflowError("inconsistent_pack_combination_rule", path)
        mapping_ids.add(mid)
        mapping_pairs.add((qid, evidence_id))
    missing = questions.keys() - rules_by_question.keys()
    if missing:
        raise WorkflowError("missing_pack_question_mapping", ("questions", min(missing)))
