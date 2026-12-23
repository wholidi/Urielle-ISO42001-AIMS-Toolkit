"""Provider integration for the frozen deterministic Clause 05 pack."""

from agentic_assessment.clause05.adapter import evaluate_clause05_question, source_evidence_id
from agentic_assessment.clause05.config import load_evidence_map, load_question_bank
from agentic_assessment.clause05.validation import validate_clause05_configuration

from .canonicalization import WorkflowError
from .provider import ProviderSpec, Question, descriptor_digest


class Clause05Provider:
    """Load and pin the existing 21-question deterministic Clause 05 configuration."""

    def __init__(self):
        self._bank = load_question_bank()
        self._map = load_evidence_map()
        validate_clause05_configuration(self._bank, self._map)
        questions = []
        for question in self._bank["questions"]:
            qid = question["question_id"]
            rows = [row for row in self._map["mappings"] if row["question_id"] == qid]
            conditional = [row for row in rows if row["combination_rule"] == "CONDITIONAL"]
            questions.append(Question(
                qid, question["requirement_ref"],
                tuple(sorted(source_evidence_id(row["evidence_id"]) for row in rows)),
                f"COND:{qid}" if conditional else None,
                descriptor_digest(sorted(conditional, key=lambda row: row["mapping_id"]))
                if conditional else None,
            ))
        self._spec = ProviderSpec(
            "CLAUSE05", "PHASE04-1", descriptor_digest(self._bank),
            descriptor_digest(self._map), tuple(questions),
        )

    @property
    def spec(self):
        if (descriptor_digest(self._bank) != self._spec.question_bank_digest
                or descriptor_digest(self._map) != self._spec.configuration_digest):
            raise WorkflowError("provider_configuration_changed")
        return self._spec

    def evaluate(self, **inputs):
        return evaluate_clause05_question(
            **inputs, question_bank=self._bank, evidence_map=self._map,
        )
