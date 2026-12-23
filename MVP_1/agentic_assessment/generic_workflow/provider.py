"""Controlled registry of deterministic, clause-neutral assessment providers."""

from dataclasses import asdict, dataclass
from typing import Protocol

from agentic_assessment.shared_kernel.validation import canonical_identifier, require_contract

from .authority_intake import _is_digest, _is_id
from .canonicalization import WorkflowError, canonical_bytes
from .records import raw_digest


def descriptor_digest(value):
    """Hash a Session B descriptor, separate from frozen v2 record identity."""
    return raw_digest(canonical_bytes(value))


@dataclass(frozen=True)
class Question:
    question_id: str
    requirement_ref: str
    evidence_ids: tuple[str, ...]
    condition_id: str | None = None
    condition_digest: str | None = None


@dataclass(frozen=True)
class ProviderSpec:
    provider_id: str
    revision: str
    question_bank_digest: str
    configuration_digest: str
    questions: tuple[Question, ...]

    @property
    def coverage_digest(self):
        return descriptor_digest(sorted(question.question_id for question in self.questions))

    @property
    def digest(self):
        descriptor = asdict(self)
        descriptor["questions"] = [
            {**asdict(question), "evidence_ids": sorted(question.evidence_ids)}
            for question in sorted(self.questions, key=lambda row: row.question_id)
        ]
        return descriptor_digest(descriptor)


class Provider(Protocol):
    """Trusted deterministic pack. Human authorization belongs to the workflow."""

    @property
    def spec(self) -> ProviderSpec: ...

    def evaluate(self, *, assessment_id, question_id, mappings, lifecycles,
                 acceptances, evaluated_at): ...


def _validate(spec):
    if (type(spec) is not ProviderSpec or not _is_id(spec.provider_id) or not _is_id(spec.revision)
            or not _is_digest(spec.question_bank_digest) or not _is_digest(spec.configuration_digest)
            or type(spec.questions) is not tuple or not spec.questions):
        raise WorkflowError("invalid_provider")
    identifiers = set()
    for question in spec.questions:
        if (type(question) is not Question or not _is_id(question.question_id)
                or type(question.requirement_ref) is not str or not question.requirement_ref.strip()
                or type(question.evidence_ids) is not tuple or not question.evidence_ids
                or not all(_is_id(item) for item in question.evidence_ids)
                or len(set(question.evidence_ids)) != len(question.evidence_ids)
                or (question.condition_id is None) != (question.condition_digest is None)
                or (question.condition_id is not None and
                    (not _is_id(question.condition_id) or not _is_digest(question.condition_digest)))):
            raise WorkflowError("invalid_provider_question")
        if question.question_id in identifiers:
            raise WorkflowError("duplicate_provider_question")
        identifiers.add(question.question_id)


class ProviderRegistry:
    """Register trusted implementations with independently established descriptor pins."""

    def __init__(self, registrations):
        self._providers = {}
        for provider, expected_digest in registrations:
            spec = provider.spec
            _validate(spec)
            if spec.provider_id in self._providers:
                raise WorkflowError("duplicate_provider")
            if not _is_digest(expected_digest) or spec.digest != expected_digest:
                raise WorkflowError("untrusted_provider")
            self._providers[spec.provider_id] = (provider, spec, expected_digest)

    def select(self, provider_id, revision):
        selection = self._providers.get(provider_id)
        if selection is None:
            raise WorkflowError("unknown_provider")
        provider, spec, expected = selection
        if spec.revision != revision or provider.spec != spec or spec.digest != expected:
            raise WorkflowError("provider_revision_mismatch")
        return provider, spec


def build_mappings(assessment_id, question, created_at, *, active):
    """Use the shared frozen mapping identity and exact configured evidence coverage."""
    return tuple(require_contract("evidence_mapping", {
        "schema_version": "2.0.0",
        "mapping_id": canonical_identifier(
            "MAP", assessment_id, question.question_id, question.requirement_ref, evidence_id,
        ),
        "assessment_id": assessment_id,
        "question_id": question.question_id,
        "requirement_ref": question.requirement_ref,
        "evidence_id": evidence_id,
        "mapping_status": "IN_SCOPE" if active else "PROPOSED",
        "created_at": created_at,
    }) for evidence_id in sorted(question.evidence_ids))
