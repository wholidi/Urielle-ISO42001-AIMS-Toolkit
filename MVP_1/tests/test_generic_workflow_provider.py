"""Provider coverage, pinning and frozen adapter compatibility."""

from collections import Counter
from dataclasses import replace

import pytest

from agentic_assessment.clause05.adapter import build_evidence_mappings, evaluate_clause05_question
from agentic_assessment.generic_workflow.canonicalization import WorkflowError
from agentic_assessment.generic_workflow.clause05_provider import Clause05Provider
from agentic_assessment.generic_workflow.provider import ProviderRegistry, build_mappings


def test_clause05_full_coverage_and_frozen_adapter_compatibility():
    provider = Clause05Provider()
    spec = provider.spec
    assert Counter(q.requirement_ref for q in spec.questions) == {"5.1": 6, "5.2": 8, "5.3": 7}
    assert [q.question_id for q in spec.questions if q.condition_id] == ["Q-C05-5.2-006"]
    assessment_id, now = "ASM-S34", "2026-12-23T00:00:00.000000Z"
    actual = [row for q in spec.questions for row in
              build_mappings(assessment_id, q, now, active=q.condition_id is None)]
    original = build_evidence_mappings(assessment_id=assessment_id, created_at=now)
    assert sorted(actual, key=lambda row: row["mapping_id"]) == sorted(original, key=lambda row: row["mapping_id"])
    for question in spec.questions:
        kwargs = dict(assessment_id=assessment_id, question_id=question.question_id, mappings=actual,
                      lifecycles=[], acceptances=[], evaluated_at=now)
        assert provider.evaluate(**kwargs) == evaluate_clause05_question(**kwargs)


def test_registry_pins_complete_descriptor_and_exact_revision():
    provider = Clause05Provider()
    spec = provider.spec
    registry = ProviderRegistry([(provider, spec.digest)])
    assert registry.select(spec.provider_id, spec.revision) == (provider, spec)
    assert replace(spec, questions=tuple(reversed(spec.questions))).digest == spec.digest
    with pytest.raises(WorkflowError, match="unknown_provider"):
        registry.select("UNKNOWN", spec.revision)
    with pytest.raises(WorkflowError, match="provider_revision_mismatch"):
        registry.select(spec.provider_id, "OLD")
    with pytest.raises(WorkflowError, match="untrusted_provider"):
        ProviderRegistry([(provider, "0" * 64)])
    with pytest.raises(WorkflowError, match="duplicate_provider"):
        ProviderRegistry([(provider, spec.digest), (provider, spec.digest)])
    provider._bank["questions"].pop()
    with pytest.raises(WorkflowError, match="provider_configuration_changed"):
        registry.select(spec.provider_id, spec.revision)


def test_registry_rejects_duplicate_and_unbound_conditions():
    provider = Clause05Provider()
    spec = provider.spec
    provider._spec = replace(spec, questions=(spec.questions[0], spec.questions[0]))
    with pytest.raises(WorkflowError, match="duplicate_provider_question"):
        ProviderRegistry([(provider, spec.digest)])
    provider._spec = replace(spec, questions=(replace(spec.questions[0], condition_id="UNBOUND"),))
    with pytest.raises(WorkflowError, match="invalid_provider_question"):
        ProviderRegistry([(provider, spec.digest)])
