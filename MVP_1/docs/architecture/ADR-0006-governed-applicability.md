# ADR-0006: Governed human applicability decisions

- Status: **DESIGN APPROVED — IMPLEMENTATION PENDING**
- Decision recorded: 2026-12-08
- Scope: Clause-neutral applicability decision record for later Release 0.2 work
- Related decisions: ADR-0003, ADR-0004, ADR-0005

## Context

Phase 04 implements Clause 05 deterministic questions, evidence mappings,
adapter, and aggregation. A conditional mapping is proposed by default and
requires an explicit caller scope choice. Phase 04 does not record the human
authority, rationale, or trace linking that choice to a specific assessment.
All 21 configured Clause 05 questions remain mandatory, including the
conditional external-policy-availability question. A missing or unreviewed
applicability choice must not silently remove it from coverage.

## Decision: Option B

The owner approved a clause-neutral, human-authored applicability decision
record as the design for a future implementation. Each decision is bound to
the assessment identity and approved plan revision; requirement and question
identity; question-bank and configuration revision; relevant assessment
context or scope revision; and the configured conditional mapping or
condition. It identifies the human decision maker, decision time, disposition,
rationale, and evidence or policy basis. A stable decision identity and
explicit supersession history preserve every revision. Validation must reject
missing, ambiguous, conflicting, stale, or cross-assessment links. A relevant
context or scope change invalidates affected decisions or requires renewed
human review before they can contribute to assessment.

The controlled applicability decision states are `APPLICABLE`,
`NOT_APPLICABLE`, and `UNDETERMINED`. Missing information or `UNDETERMINED`
produces `UNRESOLVED` and prevents report finalization. A self-declared human
identity or authority field alone does not establish authorization; the
runtime authorization mechanism is subject to Phase 05 review.

The human may decide whether the condition is applicable for the stated
assessment scope. A deterministic component may validate, record,
and apply that decision; it may not infer applicability from a file, hash,
role, model output, or absent evidence. A reviewer must be able to revise a
decision through an explicit new record, with the prior record retained.
Question-specific evidence acceptance and finding disposition remain separate
human decisions. An applicability decision never accepts evidence or closes
a finding by itself.

## Coverage and aggregation design

- The complete configured mandatory-question set is always enumerated and
  validated. Every conditional question requires a linked, valid human
  applicability decision before its coverage can be resolved.
- If applicable, its mappings enter the normal governed evidence lifecycle.
  Support still requires question-specific human acceptance under the
  configured `ALL_OF`, `ANY_OF`, or `CONDITIONAL` rule. Rejection and missing
  review retain the Phase 04 fail-closed semantics.
- A valid `NOT_APPLICABLE` decision for a conditional question is represented
  by the existing frozen v2 `NOT_APPLICABLE` requirement-assessment outcome.
  It supplies mandatory-question coverage but no evidence sufficiency credit.
  The question is never silently omitted or reported as evidence-supported;
  the rationale and decision link appear in the assessment trace and report.
  Unconditional mandatory questions cannot be declared non-applicable through
  this mechanism. Unauthorized `NOT_APPLICABLE` is a validation failure.
- Deterministic aggregation checks the full mandatory-question set regardless
  of input order. If every applicable mandatory question is `SUPPORTED` and
  remaining conditional questions are validly `NOT_APPLICABLE`, the aggregate
  is `SUPPORTED`. Any mandatory `UNSUPPORTED` question makes the aggregate
  `UNSUPPORTED`. Missing or unresolved mandatory questions make the aggregate
  `UNRESOLVED` unless `UNSUPPORTED` takes precedence. Detailed implementation
  remains pending Phase 05 contract review.

## Report finalization design

Future report finalization must fail closed while any conditional mandatory
question has missing, invalid, disputed, or `UNDETERMINED` applicability
information, any applicable mandatory question is unresolved, or any generated
finding awaits human disposition. A valid `NOT_APPLICABLE` decision must remain
visible with its rationale and link. A `FINAL` report means the governed workflow is
complete; it does not assert
conformity, certification, or independent audit assurance. The current v2
report-state contract and Phase 04 library are unchanged by this ADR.

## Alternatives considered

| Option | Assessment |
|---|---|
| A: Retain unresolved behavior | Leaves conditional questions unresolved until a later design supplies a governed decision. |
| B: Separate clause-neutral human applicability decision record | Approved; links human decisions to assessment context and mandatory questions. |
| C: Redesign existing v2 contracts | Rejected for this design because it would disturb the frozen v2 contract boundary. |

Additional rejected alternatives are inference from evidence or policy
metadata and a hard-coded Clause 05 exception. Neither establishes reusable,
human-authorized applicability traceability.

## Implementation boundary and remaining limitations

This ADR approves design only. It adds no schema, code, governance permission,
workflow, scenario, template, or report behavior. Implementation needs a
separately reviewed contract and migration plan compatible with frozen v1/v2
contracts, authorization for any new runtime action, validation of linked
records, and tests for conflicts, coverage, aggregation, and report gates.
The frozen Clause 04 engine and existing Phase 04 behavior remain unchanged.
Phases 05–07 and overall Toolkit Release 0.2 approval remain outstanding.
No LLM or external model receives decision authority.

Annex A-specific control applicability and Statement of Applicability
functionality are deferred to W6. APP-T01–APP-T20 are proposed test objectives,
not implemented or executed tests.
