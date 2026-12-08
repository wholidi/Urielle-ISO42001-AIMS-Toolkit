# ADR-0005: Clause 05 deterministic assessment layer

- Status: Proposed implementation checkpoint for Toolkit Release 0.2 Step 4
- Baseline: `111cf69c74107c08933f9feaa9b1dc856fee3e8e`
- Scope: Clause 05 deterministic configuration, adapter, validation and aggregation only

## Decision

Clause 05 knowledge is represented as a version-controlled atomic question bank and explicit
source-artifact evidence map. The Clause 05 adapter translates that configuration into the frozen
clause-neutral v2 evidence-mapping contract and delegates linked-record validation and baseline
question evaluation to the P03 shared governed kernel.

P04 then applies only the Clause-05-specific evidence-combination semantics declared in the map:

- `ALL_OF`: every configured in-scope mapping requires explicit human acceptance; any explicit
  rejection is `UNSUPPORTED`; missing or unreviewed required evidence is `UNRESOLVED`.
- `ANY_OF`: one configured human-accepted mapping can support the question; the question is
  `UNSUPPORTED` only when all configured in-scope alternatives are explicitly rejected; otherwise
  it remains `UNRESOLVED`.
- `CONDITIONAL`: the question remains `UNRESOLVED` unless the conditional mapping is placed
  in scope and receives question-specific human acceptance/rejection. P04 does not infer
  applicability on behalf of a human reviewer.

Clause-level aggregation is fail-closed:
- all mandatory atomic questions SUPPORTED -> SUPPORTED;
- any mandatory atomic question UNSUPPORTED -> UNSUPPORTED;
- otherwise -> UNRESOLVED.

No numeric readiness score is introduced. No file presence, integrity result, policy existence,
role title, RACI entry, schedule, confidence value or model output can create authoritative support.
Human question-specific acceptance remains a prerequisite through the P03 kernel.

## Authorized S5-15 inventory exception

On 2026-10-09, the human owner authorized a narrow exception to the Phase 04 protected-source
boundary for F02. The approved Clause 05 inventory is extended from S5-01–S5-14 to S5-01–S5-15 by
adding only `Evidence_Repository/Section_5/S5-15_AIMS_Resource_Allocation_Decision_Record_Template.docx`.
All S5-01–S5-14 files and identities remain unchanged.

S5-15 is a blank, explicitly uncompleted record template, not evidence of an actual decision. For
`Q-C05-5.1-004`, it is PRIMARY authoritative resource-decision evidence and S5-05 remains
CORROBORATING management-review evidence. The two mappings use `ALL_OF`; both must have completed
engagement content and explicit question-specific human acceptance. Neither source can support the
question alone, and no template presence, filename, hash, role title, blank field, or automated
output can substitute for a human-accepted resource-allocation decision.

This exception does not alter the frozen v2 contracts, P03 shared kernel, other protected source
artifacts, governance configuration, permissions, model-use controls, or later phase boundaries.
F02 remains ACTION OPEN until independent verification and the human owner's closure decision.

## Phase boundary

Step 4 adds no supervisor, runtime workflow, governance registration, permission expansion,
portfolio scenario, release tag, model-use authority, autonomous decision authority or certification
conclusion. Those remain outside P04.

## Closure addendum — 2026-12-08

The proposed checkpoint above is retained as the historical design record.
Phase 04 was subsequently approved by the human owner on 2026-10-09. Approved
candidate `759e2542b61dcdcbbde6a0094f65534cb870c445` was merged through
PR #22. The issued historical audit workbook records E01–E04 ACCEPTED,
T01–T04 PASS, and F01–F04 CLOSED / ACCEPTED. Thus the earlier F02 ACTION OPEN
statement documents the pre-closure state, not the current disposition.

The approved implementation has 21 mandatory Clause 05 questions, 46 mappings,
and 15 source artifacts. The Clause 04 authoritative engine remains frozen;
v1/v2 contracts, the P03 shared kernel, and existing Phase 04 behavior retain
their approved boundaries. This addendum does not erase the original
limitations or turn a historical audit disposition into a new independent
audit result. Phases 05–07 and overall Release 0.2 approval remain outstanding.
Conditional applicability is still unresolved by Phase 04 unless an explicit
caller decision places the mapping in scope; Phase 04 does not create a
governed human applicability decision record. ADR-0006 records the later
design approval for that record. Its implementation is pending.
