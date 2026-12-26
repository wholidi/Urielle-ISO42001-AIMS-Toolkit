"""Load deterministic JSON pairs from an explicitly selected pack directory.

Production packs use agentic_assessment/packs/<pack-key>/ for questions.json
and evidence_map.json. The caller supplies registration rules and independently
held pins to the appropriate provider and registry interfaces.
"""

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from agentic_assessment.shared_kernel.records import RequirementAssessment
from agentic_assessment.shared_kernel.requirements import evaluate_requirement
from agentic_assessment.shared_kernel.validation import (
    SharedKernelError,
    as_contract,
    canonical_identifier,
    require_contract,
)

from .authority_intake import _is_id
from .canonicalization import WorkflowError, parse_json
from .json_pack_validation import JsonPackRules, validate_json_pack
from .provider import ProviderSpec, Question, descriptor_digest


def _load_json(pack_dir: Path, filename: str):
    try:
        data = (pack_dir / filename).read_bytes()
    except OSError as error:
        raise WorkflowError("unreadable_pack_file", (filename,)) from error
    try:
        return parse_json(data)
    except WorkflowError as error:
        raise WorkflowError(error.code, (filename, *error.path)) from error
    except RecursionError as error:
        raise WorkflowError("invalid_json", (filename,)) from error


class JsonPackProvider:
    """Evaluate a validated snapshot through the shared governed provider protocol."""

    def __init__(self, pack_dir: str | Path, *, provider_id: str, revision: str, rules: JsonPackRules):
        if not _is_id(provider_id) or not _is_id(revision):
            raise WorkflowError("invalid_provider")
        directory = Path(pack_dir)
        self._bank = _load_json(directory, "questions.json")
        self._map = _load_json(directory, "evidence_map.json")
        validate_json_pack(self._bank, self._map, rules)

        rows_by_question = defaultdict(list)
        for row in self._map["mappings"]:
            rows_by_question[row["question_id"]].append(row)
        questions = []
        for row in self._bank["questions"]:
            qid = row["question_id"]
            mappings = rows_by_question[qid]
            conditional = row["applicability"] == "CONDITIONAL"
            questions.append(Question(
                question_id=qid,
                requirement_ref=row["requirement_ref"],
                evidence_ids=tuple(sorted(f"EVD-{mapping['evidence_id']}" for mapping in mappings)),
                condition_id=f"COND:{qid}" if conditional else None,
                condition_digest=descriptor_digest(sorted(mappings, key=lambda item: item["mapping_id"]))
                if conditional else None,
            ))
        self._spec = ProviderSpec(
            provider_id, revision, descriptor_digest(self._bank),
            descriptor_digest(self._map), tuple(questions),
        )

    @property
    def spec(self) -> ProviderSpec:
        try:
            bank_digest = descriptor_digest(self._bank)
            map_digest = descriptor_digest(self._map)
        except (WorkflowError, RecursionError) as error:
            raise WorkflowError("provider_configuration_changed") from error
        if (bank_digest != self._spec.question_bank_digest
                or map_digest != self._spec.configuration_digest):
            raise WorkflowError("provider_configuration_changed")
        return self._spec

    def evaluate(
        self,
        *,
        assessment_id: str,
        question_id: str,
        mappings: Sequence[Any],
        lifecycles: Sequence[Any],
        acceptances: Sequence[Any],
        evaluated_at: str,
    ) -> RequirementAssessment:
        question = next((row for row in self.spec.questions if row.question_id == question_id), None)
        if question is None:
            raise WorkflowError("unknown_pack_question", ("question_id",))
        requirement_ref = question.requirement_ref
        rule = next(row["combination_rule"] for row in self._map["mappings"]
                    if row["question_id"] == question_id)

        # Use the same record snapshots for kernel validation and combination.
        mapping_records = [as_contract(item) for item in mappings]
        acceptance_records = [as_contract(item) for item in acceptances]
        kernel_result = evaluate_requirement(
            assessment_id=assessment_id, requirement_ref=requirement_ref, question_id=question_id,
            mappings=mapping_records, lifecycles=lifecycles, acceptances=acceptance_records,
            evaluated_at=evaluated_at,
        )
        scope = (assessment_id, question_id, requirement_ref)
        expected = {
            canonical_identifier("MAP", *scope, evidence_id): evidence_id
            for evidence_id in question.evidence_ids
        }
        in_scope = set()
        for record in mapping_records:
            mid = record["mapping_id"]
            record_scope = (record["assessment_id"], record["question_id"], record["requirement_ref"])
            if mid in expected:
                if record_scope != scope or record["evidence_id"] != expected[mid]:
                    raise SharedKernelError("Runtime mapping does not match its configured identity.")
                if record["mapping_status"] == "IN_SCOPE":
                    in_scope.add(mid)
            elif record_scope == scope:
                raise SharedKernelError("Evaluation received an unconfigured evidence mapping.")

        decisions = {}
        for record in acceptance_records:
            mid = record["mapping_id"]
            if mid not in expected:
                continue
            if mid not in in_scope:
                raise SharedKernelError("Acceptance requires a configured IN_SCOPE mapping.")
            if mid in decisions:
                raise SharedKernelError("Multiple acceptance records for one mapping are prohibited.")
            decisions[mid] = record["decision"]
        return _combine(kernel_result, rule, expected.keys(), decisions)


def _combine(kernel_result, rule, expected_ids, decisions):
    accepted = {mid for mid, decision in decisions.items() if decision == "ACCEPTED"}
    rejected = {mid for mid, decision in decisions.items() if decision == "REJECTED"}
    if rule == "ALL_OF":
        supported = expected_ids == accepted
        unsupported = bool(rejected)
        rationale = (
            "At least one required ALL_OF evidence mapping was explicitly rejected."
            if unsupported else
            "Not all required ALL_OF evidence mappings have explicit human acceptance."
        )
    else:
        supported = bool(accepted)
        unsupported = expected_ids == rejected
        if rule == "ANY_OF":
            rationale = (
                "All configured in-scope evidence mappings were explicitly rejected."
                if unsupported else
                "No configured ANY_OF evidence mapping has explicit human acceptance."
            )
        else:
            rationale = (
                "All configured in-scope conditional evidence mappings were explicitly rejected."
                if unsupported else
                "Conditional applicability or question-specific human acceptance is not established."
            )
    if supported:
        if kernel_result.outcome != "SUPPORTED":
            raise SharedKernelError("Kernel result conflicts with configured acceptance state.")
        return kernel_result
    result = replace(
        kernel_result,
        outcome="UNSUPPORTED" if unsupported else "UNRESOLVED",
        accepted_evidence_acceptance_ids=(),
        rationale=rationale,
    )
    require_contract("requirement_assessment", result)
    return result


@dataclass(frozen=True)
class JsonPackDigestReport:
    provider_id: str
    revision: str
    question_bank_digest: str
    configuration_digest: str
    coverage_digest: str
    descriptor_digest: str


def report_pack_digests(
    pack_dir: str | Path, *, provider_id: str, revision: str, rules: JsonPackRules,
) -> JsonPackDigestReport:
    """Compute digests for independent review."""
    spec = JsonPackProvider(pack_dir, provider_id=provider_id, revision=revision, rules=rules).spec
    return JsonPackDigestReport(
        spec.provider_id, spec.revision, spec.question_bank_digest,
        spec.configuration_digest, spec.coverage_digest, spec.digest,
    )
