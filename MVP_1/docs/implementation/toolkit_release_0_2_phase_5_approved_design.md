# Toolkit Release 0.2 Phase 05 approved design

**IE-W03 | URI-R02-G05-C1-S1-001 | S1/P05.2E**

The owner explicitly accepted URI-R02-P05-NCS-01 revision 1.0-proposed, sections 2–8, in the S1 continuation. The A and P markers below preserve decision provenance. The accepted sections govern S1. Implementation evidence is subject to independent review. S2–S6 require separate authorization.

JSON text validation can detect duplicate keys before object construction. The mapping API can only check keys still present when it is called.

## 1. Authority, evidence and boundaries

Repository `D:\Projects\Urielle-ISO42001-AIMS-Toolkit`; Python project `MVP_1`; baseline `be5a738990ee6aea7f98774fa3e75828bbbb32dc`; tree `b729995c1367f2fb882e7420db35ed7240e521d2`; package 0.4.0. Authorization URI-R02-G05-C1-S1-001 (2026-12-15), A01–A05 approved. Branch `feature/toolkit-0.2-phase-05-governed-workflow` only after successful reconciliation and preflight.

Sources: uploaded S1 ZIP `urielle-s1-verification-a5762a8eee174ad5a61fe71b74440eba.zip`, especially `s1-implementation-evidence.md`, sections Specification reconciliation and Consolidated clarification required; `canonicalization-vectors.json`; prior S1 authorization and P05 Codex Prompts v2; S0 `report.md` and `portfolio-reconciliation.json`; prior P05.2D decision register. Pinned repository references: [human approval rules](https://github.com/wholidi/Urielle-ISO42001-AIMS-Toolkit/blob/be5a738990ee6aea7f98774fa3e75828bbbb32dc/MVP_1/governance/human_approval_rules.yaml), [v2 requirement assessment](https://github.com/wholidi/Urielle-ISO42001-AIMS-Toolkit/blob/be5a738990ee6aea7f98774fa3e75828bbbb32dc/MVP_1/agentic_assessment/schemas/v2/requirement_assessment.schema.json), [kernel validation](https://github.com/wholidi/Urielle-ISO42001-AIMS-Toolkit/blob/be5a738990ee6aea7f98774fa3e75828bbbb32dc/MVP_1/agentic_assessment/shared_kernel/validation.py). ADR-0003–0006 and W1/W1A retain their authority; actual W1/W1A tables were not found by Codex. Do not claim independent reconstruction of missing source text.

Evidence: S1 report records main and origin/main unchanged, 325 tree entries (66 directories, 259 files), 259 matching hashes, zero-byte candidate diff, no branch or candidate; six literal digest checks PASS. Candidate tests/build NOT RUN. S0 closed with accepted limitations: 402/402, three portfolio matches, normalized frozen assessment fingerprint PASS, original preservation PASS; standalone historical comparison FAIL remains FAIL (S0-F04 accepted). Preserve old archive and TLS failures. Historical CI dependency byte equivalence and normalized event equivalence not established; ignored files/Git metadata not covered; cross-platform replay not done; review did not reproduce raw Windows execution. Preserve S0 workspace read-only.

**Status convention:** A = previously established requirement (from supplied authorization/decision continuity); P = proposed normative resolution requiring acceptance of this supplement. All exact types, enums, cardinalities, relationships, framing and examples below are P unless explicitly marked A. Existing vocabulary reused from source does not mean its assignment to a new field was previously approved. No implied change to existing contracts. If an actual authoritative source conflicts, STOP and report only that conflict. This supplement, once accepted, controls the specified S1 gaps, not future runtime policy.

### 1.1 Decision continuity (A)

| ID | Preserved decision |
|---|---|

| AD05-01 | Separate generic workflow |

| AD05-02 | Preserve shared kernel and Clause 05 deterministic layer |

| AD05-03 | External human authority |

| AD05-04 | Independent additive contracts and validator |

| AD05-05 | All valid N/A aggregate N/A |

| AD05-06 | No applicable mandatory question blocks FINAL |

| AD05-07 | Immutable linear supersession and stale invalidation |

| AD05-08 | External exact coverage/finalization guard |

| AD05-09 | Exact approved plan revision |

| AD05-10 | Companion trace, frozen events |

| AD05-11 | Deterministic only |

| AD05-12 | Explicit DENY cannot be overridden |

| DD05-01 | Controlled provider without approval authority |

| DD05-02 | Seven execution states and checkpoint reconstruction |

| DD05-03 | Additive contracts, amended to six |

| DD05-04 | Logical/revision identity separate |

| DD05-05 | Linear applicability supersession without favorable fallback |

| DD05-06 | Independent authority snapshot and trusted intake |

| DD05-07 | Preserve HAR-001–006; later add HAR-007–010 |

| DD05-08 | Separate decisions and policy-defined independence |

| DD05-09 | Subject-bound idempotent authorization consumption |

| DD05-10 | Strict additive authorization gateway |

| DD05-11 | Fourteen finalization gates |

| DD05-12 | Companion trace and frozen event compatibility |

| DD05-13 | Controlled publication and historical revisions |

| DD05-14 | Protected paths |

| DD05-15 | Conservative invalidation and replay |

| DD05-16 | Prospective DD-APP01–20; no historical APP-T equivalence claim |

| ND05-01 | Independent pinned trust root |

| ND05-02 | Two assurance classifications |

| ND05-03 | Standalone WC06 |

| ND05-04 | UR-C14N-1 |

| ND05-05 | Independent human plan approval |

| ND05-06 | Separate operation permission and human approval |

| ND05-07 | Conservative checkpoint reconstruction |

| ND05-08 | Candidate trace and postcommit verification separate |

| ND05-09 | Controlled local filesystem publication |

| ND05-10 | Prospective supersession of unavailable historical APP-T objectives |

### 1.2 Exact allowlist (A)

14 additions only:
```
MVP_1/agentic_assessment/generic_workflow/__init__.py
MVP_1/agentic_assessment/generic_workflow/records.py
MVP_1/agentic_assessment/generic_workflow/validation.py
MVP_1/agentic_assessment/generic_workflow/canonicalization.py
MVP_1/agentic_assessment/schemas/workflow/plan_approval_binding.schema.json
MVP_1/agentic_assessment/schemas/workflow/human_authorization_record.schema.json
MVP_1/agentic_assessment/schemas/workflow/applicability_decision_record.schema.json
MVP_1/agentic_assessment/schemas/workflow/workflow_trace.schema.json
MVP_1/agentic_assessment/schemas/workflow/finalization_record.schema.json
MVP_1/agentic_assessment/schemas/workflow/authority_snapshot.schema.json
MVP_1/tests/test_generic_workflow_contracts.py
MVP_1/tests/test_generic_workflow_canonicalization.py
MVP_1/tests/test_generic_workflow_revision.py
MVP_1/docs/implementation/toolkit_release_0_2_phase_5_approved_design.md
```
`__init__.py` corrects the pasted `init.py` typo; no extra file. Only existing file exception `MVP_1/pyproject.toml`, package-data inclusion only. No dependency/version changes. All 258 other existing tracked files protected, including v1/v2 schemas, legacy validator, kernel, C04, C05, governance Python/YAML, existing tests, historical evidence, CI, changelog/version. No runtime services or governance registration. No push/merge/fetch/rebase/reset/clean/tag, no unrelated writes. Stage named paths only. Local commits allowed. External S1 evidence only; no alteration of S0 workspace. No new dependency download without separate approval.

## 2. NCS-01A — common type system and validation (P unless A)

All six field inventories and closed Draft 2020-12 objects, version 1.0.0, ID/digest/revision/timestamp format are A. Every named property is required, including nullable ones; no defaults or omitted properties. All nested objects closed. No additional fields. JSON types are strict: boolean is not integer; null is not absent. Use local `$defs` only, six exact contract names (`workflow.plan_approval_binding`, `workflow.human_authorization_record`, `workflow.applicability_decision_record`, `workflow.workflow_trace`, `workflow.finalization_record`, `workflow.authority_snapshot`); no remote retrieval or arbitrary paths. Schema validity and pure semantic checks are distinct; validation success means record shape/local consistency only, not trust or permission.

| Alias | Exact type/constraint |
|---|---|
| V | string const `1.0.0` |
| ID | string 1–160 ASCII `[A-Za-z0-9_.:-]` only; full match (reject trailing newline) |
| D | string exactly 64 lowercase hex characters; full match |
| RID | ID, for links; when generated by section 6, exactly `REV-` plus lowercase SHA-256 |
| REF | nonempty Unicode scalar string with at least one non-whitespace character; no normalization, no dereferencing, no max beyond implementation resource limits (not a semantic restriction) |
| TEXT | same constraints as REF; human rationale/reason |
| T | string `YYYY-MM-DDTHH:MM:SS.ffffffZ` ASCII, Gregorian year 0001–9999, valid date/time, hours 00–23, seconds 00–59, no leap seconds or offsets; no conversion during validation |
| REV | integer 1..2147483647 |
| N | integer 0..9223372036854775807 |
| POS | integer 1..9223372036854775807 |
| B | boolean |
| E(name) | exactly the listed case-sensitive strings in section 3 |
| ? | required but permits JSON null |
| SET(type,min) | array of indicated type, minimum min, no normative maximum unless explicit; reject duplicates by exact scalar or designated key; canonical sort section 5 |
| LIST(type,min) | ordered array, minimum min, no normative maximum unless explicit |

Whitespace for REF/TEXT means Unicode White_Space property (U+0009–000D, 0020, 0085, 00A0, 1680, 2000–200A, 2028, 2029, 202F, 205F, 3000); no trimming. Reject unpaired surrogates throughout. Empty arrays permitted only where min=0. JSON parser rejects duplicate keys before mapping construction; reject floats including integral-looking `1.0`, NaN/Infinity, out-of-range integers. Mapping API cannot detect keys lost before invocation; document that boundary. Date validation must be semantic, not regex alone. Use deterministic error codes/path ordering; no automatic repair. Resource failures fail closed. References may point to external evidence but no access is implied.

## 3. NCS-01B — exact controlled vocabularies

| Enum | Values |
|---|---|
| assurance (A) | CONTROLLED_DEMONSTRATION, CONTROLLED_EXTERNAL_AUTHORITY |
| decision (P) | APPROVED, DENIED |
| subject (A) | ASSESSMENT_PLAN, APPLICABILITY_DECISION, EVIDENCE_CONTENT_REVIEW, EVIDENCE_ACCEPTANCE, FINDING_DISPOSITION |
| applicability (A) | APPLICABLE, NOT_APPLICABLE, UNDETERMINED |
| state (A) | CREATED, RUNNING, WAITING_FOR_HUMAN, BLOCKED, VALIDATION_FAILED, FAILED, COMPLETED |
| entry_status (A) | STARTED, SUCCEEDED, BLOCKED, FAILED, AWAITING_HUMAN |
| outcome (P; matches frozen v2 vocabulary) | SUPPORTED, UNSUPPORTED, UNRESOLVED, NOT_APPLICABLE |
| gate_status (A) | PASS, FAIL, NOT_ESTABLISHED |
| eligibility (A) | ELIGIBLE, NOT_ELIGIBLE |
| principal_type (A) | HUMAN |
| principal_status (A) | ACTIVE, INACTIVE |
| scope (A) | ASSESSMENT, PROVIDER |
| target (A) | PRINCIPAL, ROLE_ASSIGNMENT, AUTHORIZATION |
| role (P; existing roles) | AIMS_OWNER, AI_GOVERNANCE_LEAD, EVIDENCE_OWNER, INDEPENDENT_REVIEWER |
| stage (P) | S01, S02, S03, S04, S05, S06, S07, S08, S09, S10, S11, S12, S13, S14 |
| gate (A) | FG01, FG02, FG03, FG04, FG05, FG06, FG07, FG08, FG09, FG10, FG11, FG12, FG13, FG14 |
| trace_event (P; approved families plus generic stage entry) | GOVERNANCE_VALIDATED, PROVIDER_VALIDATED, PLAN_APPROVAL_VALIDATED, AUTHORIZATION_VALIDATED, AUTHORIZATION_DENIED, APPLICABILITY_RESOLVED, DECISION_SUPERSEDED, COVERAGE_VALIDATED, RECORD_REVISION_BOUND, REQUIREMENT_AGGREGATED, FINALIZATION_EVALUATED, EXECUTION_STATE_CHANGED, OUTPUT_COMMITTED, STAGE_EXECUTION |
| record_type (P) | ASSESSMENT_PLAN, PLAN_APPROVAL_BINDING, HUMAN_AUTHORIZATION_RECORD, APPLICABILITY_DECISION_RECORD, AUTHORITY_SNAPSHOT, EVIDENCE_MANIFEST, EVIDENCE_MAPPING, EVIDENCE_LIFECYCLE_RECORD, EVIDENCE_ACCEPTANCE_RECORD, REQUIREMENT_ASSESSMENT, FINDING, REPORT_STATE, EXECUTION_EVENT, WORKFLOW_TRACE, FINALIZATION_RECORD |

Reason codes are ID values, not a fixed enum (P); meaning and registry enforcement deferred. OUTPUT_COMMITTED is reserved for future postcommit evidence; candidate traces must not claim successful publication. S1 defines vocabulary only, no producer. Stage names follow S01 governance, S02 provider, S03 plan, S04 applicability, S05 mappings, S06 integrity, S07 content review, S08 acceptance, S09 atomic assessment, S10 aggregation, S11 findings, S12 dispositions, S13 finalization, S14 output. No transition engine in S1.

### 3.1 Action/rule vocabulary

Existing HAR-001–006 names and actions are verified in pinned YAML. HAR-007–010 names from approved design; no YAML edits. Proposed structural assignment below; HAR-006 is reserved legacy vocabulary only, **not a valid generic authorization action**. WC02 action enum is nine actions (all rows except HAR-006); WC06 independence action enum same nine. WC02 approval_rule_id is the corresponding nine exact HAR IDs. No override action in either new contract. Do not alter legacy HAR-006. Runtime policy enforcement remains S2.

| Rule | Action | Subject | Minimum for APPROVED (S1 structural) | Later eligible roles (not S1 trust) |
|---|---|---|---:|---|
| HAR-001 | ACCEPT_ASSESSMENT_FINDING | FINDING_DISPOSITION | 1 | AI_GOVERNANCE_LEAD, INDEPENDENT_REVIEWER |
| HAR-002 | MODIFY_ASSESSMENT_FINDING | FINDING_DISPOSITION | 1 | AI_GOVERNANCE_LEAD, INDEPENDENT_REVIEWER |
| HAR-003 | REJECT_ASSESSMENT_FINDING | FINDING_DISPOSITION | 1 | AI_GOVERNANCE_LEAD, INDEPENDENT_REVIEWER |
| HAR-004 | CONFIRM_NOT_APPLICABLE | APPLICABILITY_DECISION | 1 | AIMS_OWNER, AI_GOVERNANCE_LEAD |
| HAR-005 | APPROVE_EVIDENCE_DECISION | EVIDENCE_ACCEPTANCE | 1 | EVIDENCE_OWNER, AI_GOVERNANCE_LEAD |
| HAR-006 | OVERRIDE_POLICY_DECISION | excluded | — | legacy only |
| HAR-007 | APPROVE_ASSESSMENT_PLAN | ASSESSMENT_PLAN | 1 | AIMS_OWNER, AI_GOVERNANCE_LEAD |
| HAR-008 | CONFIRM_APPLICABLE | APPLICABILITY_DECISION | 1 | AIMS_OWNER, AI_GOVERNANCE_LEAD |
| HAR-009 | RECORD_UNDETERMINED_APPLICABILITY | APPLICABILITY_DECISION | 1 | AIMS_OWNER, AI_GOVERNANCE_LEAD |
| HAR-010 | RECORD_EVIDENCE_CONTENT_REVIEW | EVIDENCE_CONTENT_REVIEW | 1 | EVIDENCE_OWNER, AI_GOVERNANCE_LEAD |

DENIED record also requires at least one human assertion entry; entries in a DENIED record document the denial, not positive approval. No per-entry decision field. This is a proposed representational convention, not a runtime authorization rule.

## 4. NCS-01B — complete contract tables

All inventories below A; field-specific constraints P. Unless marked `?`, null is invalid. All tables exhaust the fields. Nested row types refer to closed objects defined immediately below. Schema-level checks enforce types/cardinalities; cross-field, keyed uniqueness and digest checks are pure semantic validation. `validate_structure` and `validate_local` (names illustrative, not mandatory API) must be distinguishable; complete validation requires both. Record-local checks do not load other records or resolve authority. Where external data is needed, return no assertion of verified relationship; S2–S5 own those checks. Derived digest verification is explicit, with the preimage or dependency inputs supplied, not silently inferred.

### 4.1 WC01 — plan_approval_binding

| Field | Type |
|---|---|
| `schema_version` | V |
| `plan_revision_id` | RID |
| `assessment_id` | ID |
| `revision` | REV |
| `plan_digest` | D |
| `provider_id` | ID |
| `provider_revision` | ID |
| `question_bank_digest` | D |
| `configuration_digest` | D |
| `context_revision_id` | RID |
| `context_digest` | D |
| `mandatory_coverage_digest` | D |
| `authorization_record_id` | ID |
| `approved_at` | T |
| `supersedes_plan_revision_id` | RID? |

**Pure semantic checks:** Revision 1 requires null predecessor; higher revision requires nonnull predecessor distinct from current plan_revision_id. No numeric revision gap check without predecessor record. `plan_digest` binds DP02 subject; compare using section 6; do not treat authorization ID or timestamp as proof of approval. Plan revision identity is computed from subject, not authorization, to avoid circularity (section 6).

### 4.2 WC02 — human_authorization_record

| Field | Type |
|---|---|
| `schema_version` | V |
| `authorization_record_id` | ID |
| `authority_snapshot_id` | ID |
| `assessment_id` | ID |
| `action` | E(action) |
| `approval_rule_id` | E(rule) |
| `subject_type` | E(subject) |
| `subject_id` | ID |
| `subject_revision_id` | RID |
| `subject_digest` | D |
| `decision` | E(decision) |
| `originator_principal_id` | ID? |
| `approvals` | SET(approval,1) |
| `issued_at` | T |
| `valid_until` | T? |
| `source_record_ref` | REF |
| `supersedes_authorization_id` | ID? |

**Nested `approval`**

| Field | Type |
|---|---|
| `principal_id` | ID |
| `role_assignment_id` | ID |
| `approved_at` | T |
| `rationale` | TEXT |
| `basis_refs` | SET(REF,1) |

**Pure semantic checks:** Action/rule/subject tuple must match section 3.1. Unique principal_id and unique role_assignment_id among approvals; all approved_at <= issued_at; valid_until null or > issued_at. Supersedes authorization cannot equal own ID. Null originator permitted only for deterministic subjects lacking human originator (external condition, not locally provable); ASSESSMENT_PLAN requires nonnull originator and no approval principal equal to originator. Other independence policy deferred. No authority lookup, consumption, revocation or expiry relative to current clock. DENIED never conveys permission.

### 4.3 WC03 — applicability_decision_record

| Field | Type |
|---|---|
| `schema_version` | V |
| `decision_id` | ID |
| `decision_revision_id` | RID |
| `revision` | REV |
| `assessment_id` | ID |
| `approved_plan_revision_id` | RID |
| `requirement_ref` | REF |
| `question_id` | ID |
| `question_bank_digest` | D |
| `configuration_digest` | D |
| `context_revision_id` | RID |
| `context_digest` | D |
| `condition_id` | ID |
| `condition_digest` | D |
| `decision` | E(applicability) |
| `human_decision_maker_id` | ID |
| `authorization_record_id` | ID |
| `decided_at` | T |
| `rationale` | TEXT |
| `basis_refs` | SET(REF,1) |
| `supersedes_revision_id` | RID? |

**Pure semantic checks:** Revision/predecessor same rule as WC01 using decision_revision_id. Unique basis_refs. Scope, configured conditional identity and maker/rationale/time/basis match to actual authorization deferred; digest binding defined in section 6. No inference of applicability.

### 4.4 WC04 — workflow_trace

| Field | Type |
|---|---|
| `schema_version` | V |
| `trace_id` | ID |
| `assessment_id` | ID |
| `run_id` | ID |
| `execution_revision_id` | RID |
| `approved_plan_revision_id` | RID? |
| `provider_snapshot_digest` | D? |
| `governance_snapshot_digest` | D? |
| `authority_snapshot_id` | ID? |
| `assurance_classification` | E(assurance) |
| `entries` | LIST(entry,0) |
| `record_revisions` | SET(record_revision,0) |
| `requirement_summaries` | SET(requirement_summary,0) |
| `execution_state` | E(state) |
| `trace_digest` | D |

**Nested `entry`**

| Field | Type |
|---|---|
| `entry_id` | ID |
| `sequence` | POS |
| `stage_id` | E(stage) |
| `component_id` | ID |
| `event_type` | E(trace_event) |
| `status` | E(entry_status) |
| `occurred_at` | T |
| `subject_revision_id` | RID? |
| `authorization_record_id` | ID? |
| `v2_event_id` | ID? |
| `reason_code` | ID? |
| `result_digest` | D? |

**Nested `record_revision`**

| Field | Type |
|---|---|
| `record_type` | E(record_type) |
| `logical_record_id` | ID |
| `record_revision_id` | RID |
| `content_digest` | D |
| `dependency_revision_ids` | SET(RID,0) |
| `supersedes_record_revision_id` | RID? |

**Nested `requirement_summary`**

| Field | Type |
|---|---|
| `requirement_ref` | REF |
| `outcome` | E(outcome) |
| `expected_question_ids` | SET(ID,1) |
| `assessment_revision_ids` | SET(RID,0) |
| `missing_question_ids` | SET(ID,0) |
| `unresolved_question_ids` | SET(ID,0) |

**Pure semantic checks:** Entry IDs unique; sequence exactly 1..len(entries) in listed order; timestamps nondecreasing. Nullable links indicate not applicable/not yet established; do not infer missing links. BLOCKED/FAILED entries require reason_code, other statuses allow null or ID. Each record_revision_id unique; predecessor if present differs from own ID and appears in dependency_revision_ids; no self dependency; detect cycles among supplied record revisions, external links not assumed resolved. Multiple revisions of same logical ID allowed; same record type/logical ID predecessor if present in supplied records, at most one successor per predecessor within that identity. No favorable fallback or current-head selection in S1. Requirement references unique; missing/unresolved sets disjoint subsets of expected; assessment_revision_ids unique but do not infer question mapping from counts. SUPPORTED/NOT_APPLICABLE summaries cannot have missing/unresolved IDs; UNSUPPORTED may have them (precedence). CREATED trace may be empty; no runtime state transition checks. Verify trace_digest against DP05. Null bindings can be represented in incomplete traces; runtime completeness deferred.

### 4.5 WC05 — finalization_record

| Field | Type |
|---|---|
| `schema_version` | V |
| `finalization_record_id` | ID |
| `assessment_id` | ID |
| `execution_revision_id` | RID |
| `approved_plan_revision_id` | RID |
| `record_set_digest` | D |
| `trace_prefix_digest` | D |
| `mandatory_question_count` | N |
| `assessed_question_count` | N |
| `applicable_question_count` | N |
| `not_applicable_question_count` | N |
| `unresolved_question_count` | N |
| `unsupported_question_count` | N |
| `required_finding_count` | N |
| `disposed_finding_count` | N |
| `gate_results` | SET(gate_result,14), max 14 |
| `eligibility` | E(eligibility) |
| `evaluated_at` | T |

**Nested `gate_result`**

| Field | Type |
|---|---|
| `gate_id` | E(gate) |
| `status` | E(gate_status) |
| `reason_code` | ID? |
| `basis_revision_ids` | SET(RID,0) |

**Pure semantic checks:** Gate set must contain exactly one of each FG01–FG14. PASS reason_code null; FAIL/NOT_ESTABLISHED reason_code nonnull. PASS requires at least one basis revision ID; others may have empty basis. All counters nonnegative. assessed <= mandatory; applicable + not_applicable <= mandatory; not_applicable <= assessed; unsupported <= applicable and <= assessed; unresolved <= mandatory; disposed <= required. Counts describe current mandatory set: applicable = established applicable, N/A = valid N/A, unresolved = missing or unresolved outcomes (including missing applicability); overlap applicable/unresolved allowed. ELIGIBLE iff all gates PASS; additionally requires mandatory > 0, applicable > 0, assessed = mandatory = applicable + not_applicable, unresolved = 0, disposed = required. If all gates PASS but these conditions fail, reject record as contradictory, not silently rewrite. Unsupported outcomes may be eligible with disposed findings. These checks do not establish actual gate truth. FG14 is precommit output authorization/readiness; postcommit publication verification separate, no cycle.

### 4.6 WC06 — authority_snapshot

| Field | Type |
|---|---|
| `schema_version` | V |
| `authority_snapshot_id` | ID |
| `authority_registry_id` | ID |
| `revision` | REV |
| `issued_at` | T |
| `effective_from` | T |
| `effective_until` | T? |
| `assurance_classification` | E(assurance) |
| `principals` | SET(principal,0) |
| `role_assignments` | SET(role_assignment,0) |
| `revocations` | SET(revocation,0) |
| `independence_rules` | SET(independence_rule,0) |
| `source_reference` | REF |
| `supersedes_snapshot_id` | ID? |
| `snapshot_digest` | D |

**Nested `principal`**

| Field | Type |
|---|---|
| `principal_id` | ID |
| `principal_type` | E(principal_type) |
| `external_identity_ref` | REF |
| `status` | E(principal_status) |

**Nested `role_assignment`**

| Field | Type |
|---|---|
| `assignment_id` | ID |
| `principal_id` | ID |
| `role` | E(role) |
| `scope_type` | E(scope) |
| `scope_id` | ID |
| `effective_from` | T |
| `effective_until` | T? |

**Nested `revocation`**

| Field | Type |
|---|---|
| `revocation_id` | ID |
| `target_type` | E(target) |
| `target_id` | ID |
| `effective_at` | T |
| `reason` | TEXT |
| `source_reference` | REF |

**Nested `independence_rule`**

| Field | Type |
|---|---|
| `rule_id` | ID |
| `action` | E(action) |
| `distinct_from_originator` | B |
| `distinct_from_content_reviewer` | B |
| `distinct_from_evidence_acceptor` | B |
| `distinct_approvers_required` | B const true |

**Pure semantic checks:** Revision/predecessor same as WC01 using authority_snapshot_id. issued_at <= effective_from (prospective snapshot); effective_until null or > effective_from. Role assignment interval within snapshot interval: assignment start >= snapshot start, assignment end > own start if nonnull; if snapshot end nonnull, assignment end required and <= snapshot end. Unique principal_id and external_identity_ref; unique assignment_id; unique (principal_id,role,scope_type,scope_id,effective_from); unique revocation_id; unique rule_id and action. Assignments reference a principal present in snapshot (active status checked later); revocation PRINCIPAL/ROLE_ASSIGNMENT targets may reference historical records not present; AUTHORIZATION targets external. Revocation effective_at may predate snapshot (carry-forward), no clock check. Empty collections valid, convey no authority. Boolean distinct_approvers_required fixed true, not count; minimum count from policy. Verify snapshot_digest DP04. Full trust, current validity, revocation and historical supersession checks deferred.

### 4.7 Gate meanings (A; FG14 clarification P)

FG01 pinned governance; FG02 exact approved plan; FG03 exact nonempty mandatory coverage; FG04 unique atomic records; FG05 valid applicability; FG06 active approved mappings; FG07 credited evidence provenance and authorized acceptance; FG08 no missing/unresolved mandatory questions; FG09 at least one applicable mandatory question; FG10 exact required findings; FG11 authorized dispositions; FG12 current revisions; FG13 consistent trace; FG14 authorized output destination and precommit readiness. Actual atomic publication and readback are separately required for recognition of authoritative FINAL, not encoded as already achieved by precommit FG14. S5 implements checks; S1 validates only the record assertions and consistency.

## 5. NCS-01C — UR-C14N-1 canonical byte encoding

A: compact sorted-key UTF-8 no BOM/newline, no Unicode normalization, signed64 integers, no floats, reject duplicate keys/surrogates, preserve ordered arrays, explicitly designated unordered arrays only. P: exact escape and sort rules below. Do not use RFC8785. Reject non-JSON host values (tuple/set/bytes/date/object, non-string keys); no implicit serialization. UTF-8 decoding strict, BOM rejected. JSON input may have ordinary JSON whitespace; canonical output has none. Escape quotation mark and reverse solidus, use `\b`, `\t`, `\n`, `\f`, `\r` for corresponding control characters, other U+0000..001F as lowercase `\u00xx`; do not escape slash or non-ASCII scalar values (including U+2028/2029). Integers decimal shortest representation, zero `0` (JSON `-0` parses as zero); true/false/null lowercase. Sort keys and string values by Unicode code point, no locale. Canonical timestamp validation applies to typed T fields, not arbitrary strings. No timestamp normalization within an approved record. No trailing newline.

Contract-aware canonicalization first validates the relevant structural shape and collection keys (for projections, validate projection input fields rather than requiring derived output fields). Sort a detached copy; never mutate input. Do not treat a generic JSON array as unordered. For raw generic canonicalization no field-based sorting unless explicit contract/projection profile supplied. All other arrays, especially WC04.entries, preserve order. Reject duplicates before sorting. For arrays of objects use designated key and reject duplicate keys even if objects differ. Additional uniqueness constraints section 4 still apply. Paths below are relative to the original record, `[]` means each array element. Projections inherit rules for included fields.

| Contract | Path | Sort/unique key |
|---|---|---|
| WC02 | approvals | principal_id |
| WC02 | approvals[].basis_refs | scalar |
| WC03 | basis_refs | scalar |
| WC04 | record_revisions | record_revision_id |
| WC04 | record_revisions[].dependency_revision_ids | scalar |
| WC04 | requirement_summaries | requirement_ref |
| WC04 | requirement_summaries[].expected_question_ids | scalar |
| WC04 | requirement_summaries[].assessment_revision_ids | scalar |
| WC04 | requirement_summaries[].missing_question_ids | scalar |
| WC04 | requirement_summaries[].unresolved_question_ids | scalar |
| WC05 | gate_results | gate_id |
| WC05 | gate_results[].basis_revision_ids | scalar |
| WC06 | principals | principal_id |
| WC06 | role_assignments | assignment_id |
| WC06 | revocations | revocation_id |
| WC06 | independence_rules | rule_id |
| Revision preimage | dependencies | scalar |

## 6. NCS-01D/E — exact digest and revision framing

### 6.1 Digest domains and preimages (P except established exclusions/purposes)

Define `H(bytes)` = lowercase SHA-256 hex, `C(value)` = canonical bytes as section 5, with contract-aware sorting where declared. For DP02/03/04/05/10 digest framing is `H(C({"profile":"UR-C14N-1","domain":<domain>,"payload":<projected object>}))`; no concatenation, prefix, BOM or newline. Domain exact ASCII strings below. DP08 raw bytes, no envelope. DP01 legacy boundary, no new digest algorithm for frozen records. All included fields are exact original names and values; no aliases; exclusions only as listed. Projection operations must accept pre-identity inputs or extract from a validated full record without requiring its own digest to compute. Never hash a placeholder derived ID. Validate supplied digest by comparing recomputation; shape validity alone is not integrity.

| DP | Scope | Domain and exact projection |
|---|---|---|
| DP01 | S1 compatibility only | Preserve frozen v2 record and existing identity functions verbatim; do not implement a new hash for arbitrary v2 records. Existing v2 `canonical_identifier` is not UR-C14N-1. Future wrapper digest of frozen records requires separately specified compatible input, especially numeric/timestamp semantics. |
| DP02 | S1 | `PLAN_APPROVAL_SUBJECT`: WC01 all fields except plan_revision_id, plan_digest, authorization_record_id, approved_at. `plan_digest` stores result. It is binding of plan scope and supplied digests, not a hash of a separately unspecified plan object. |
| DP03 | S1 | `APPLICABILITY_SUBJECT`: WC03 all fields except decision_revision_id, authorization_record_id. Includes decided_at, maker, rationale, basis and predecessor. Result is subject digest, not a stored WC03 field. |
| DP04 | S1 | `AUTHORITY_SNAPSHOT`: WC06 all fields except snapshot_digest. authority_snapshot_id is externally allocated, not the digest of this preimage. |
| DP05 | S1 | `WORKFLOW_TRACE`: WC04 all fields except trace_digest. trace_id and execution_revision_id are supplied independently of this digest. |
| DP06 | Deferred S5 | Candidate trace prefix before finalization; no implementation or exact runtime boundary assertion in S1. |
| DP07 | Deferred S5 | Current record inventory (type/logical/revision/digest; excludes finalization/report/publication); no S1 producer. |
| DP08 | S1 primitive | H(original file bytes), no conversion, metadata or framing. No evidence discovery or acceptance service. |
| DP09 | Deferred S5 | Publication manifest excluding own digest; no seventh contract or receipt implementation. |
| DP10 | S1 | `WORKFLOW_RECORD_CONTENT`: payload exactly {"record_type": type, "record": projected object}; record-specific projections in 6.2. |

DP02 and DP03 are **subject** identities used before authorization. DP10 is **record content** identity for the completed record and may include the authorization reference. Keep separate; do not attempt to make a subject identity depend on the authorization that approves it. DP04/05 stored digest checks use complete projected objects; no digest check for supplied external scope hashes without their source inputs. DP06/07/09 exact runtime selection/representation intentionally deferred, not implied implemented.

### 6.2 DP10 record-specific projection

| Record type | Record payload (complete WC record minus exclusions) |
|---|---|
| PLAN_APPROVAL_BINDING | Exclude plan_revision_id (subject revision); retain plan_digest, authorization_record_id, approved_at and all other fields. |
| HUMAN_AUTHORIZATION_RECORD | All WC02 fields; authorization_record_id externally allocated before hashing, not derived from DP10. |
| APPLICABILITY_DECISION_RECORD | Exclude decision_revision_id (subject revision); retain authorization_record_id and all other fields. |
| AUTHORITY_SNAPSHOT | Exclude snapshot_digest (verified separately); retain external authority_snapshot_id. |
| WORKFLOW_TRACE | Exclude trace_digest (verified separately); retain trace_id and execution_revision_id. |
| FINALIZATION_RECORD | All WC05 fields; finalization_record_id externally allocated. |

Other record_type values are representable in trace metadata for future integration; DP10 for those frozen v2 types is NOT implemented in S1. No generic fallback that hashes unknown record types. Outer companion revision IDs are never placed back into the record being hashed. External allocated IDs must not be defined as a function of the digest they participate in. If an external source cannot establish this, no identity claim.

### 6.3 Revision identity algorithm

For either a subject revision or a governed record revision, preimage is exactly:

```json
{"profile":"UR-C14N-1","domain":"WORKFLOW_RECORD_REVISION","record_type":"APPLICABILITY_DECISION_RECORD","logical_id":"DEC-001","content_digest":"<64 lowercase hex>","dependencies":["REV-A","REV-B"]}
```

Sort dependencies by scalar Unicode order; reject duplicates in caller-supplied list. Encode with C, output `REV-` + H(C(preimage)). Two subject domains use record_type `ASSESSMENT_PLAN` for WC01 subject and `APPLICABILITY_DECISION` for WC03 subject (reserved additional **revision-preimage-only** type, not WC04.record_type). DP10 companion revisions use the six exact record_type values in 6.2. No other type accepted by S1 identity helper. This distinction prevents collisions between subject and governed content revisions. `logical_id` ID; WC01 subject logical_id = assessment_id; WC03 subject logical_id = decision_id. For companion records logical IDs below. `plan_revision_id` and `decision_revision_id` must equal generated subject revision when verified. All stored/link RID fields permit opaque historical ID references; generated outputs use the exact REV- format. No rewriting historical IDs.

### 6.4 Dependency membership and direction

Membership means exact IDs, not digests; null omitted, set constructed from field values (same ID in multiple legitimate fields appears once in derived union). Caller-supplied dependency list must be unique and equal this derived set where derivable; don't silently deduplicate caller input. For the two subject revisions derive directly. Provider revision is declared ID identifying configuration revision, not necessarily a generated RID; included as dependency identifier. Hash fields already in content must not be added as fake revision IDs. Predecessor is bound both as content and dependency. External identity and currentness not established by hashing.

| Revision | Logical ID | Exact dependencies for S1 identity fixtures/helpers |
|---|---|---|
| WC01 subject | assessment_id | provider_revision, context_revision_id, supersedes_plan_revision_id if nonnull |
| WC03 subject | decision_id | approved_plan_revision_id, context_revision_id, supersedes_revision_id if nonnull |
| WC01 DP10 companion | assessment_id | plan_revision_id, authorization_record_id |
| WC02 DP10 companion | authorization_record_id | subject_revision_id, authority_snapshot_id, supersedes_authorization_id if nonnull |
| WC03 DP10 companion | decision_id | decision_revision_id, authorization_record_id |
| WC06 DP10 companion | authority_registry_id | supersedes_snapshot_id if nonnull |
| WC04 DP10 companion | trace_id | execution_revision_id; nonnull approved_plan_revision_id and authority_snapshot_id; every record_revisions[].record_revision_id; nonnull entries[].subject_revision_id and authorization_record_id; all requirement_summaries[].assessment_revision_ids |
| WC05 DP10 companion | finalization_record_id | execution_revision_id, approved_plan_revision_id, union of gate_results[].basis_revision_ids |

Some dependencies in this foundation are opaque IDs of immutable external records (e.g., authorization_record_id, authority_snapshot_id), not proven revision IDs. They are allowed in this preimage as exact immutable record references, never as proof of currentness. Runtime must resolve these references to their independently verified immutable records; S1 does not claim cross-record invalidation is complete. Changing opaque content without changing its identifier is not detectable by this dependency list alone; subject_digest, DP10 record content and future verified current revision inventory are required. WC04 trace and WC05 finalization companion revisions must not be included in their own candidate inventory or dependency chain; no self or downstream references. The future runtime determines actual graph membership and rejects stale/missing/cyclic dependencies. S1 pure graph checks only on supplied metadata and explicitly supplied IDs, no traversal of filesystem/authority. For standalone revision helper reject self when expected output appears among dependencies; for supplied graph reject cycles and same-record forks; absence of external dependency is not graph verification PASS. No requirement to compute a fixed point.

## 7. Known-answer fixtures and verification

The following values are computed independently using Python hashlib over literal UTF-8 bytes, not a candidate implementation. CV01–06 also appear in the uploaded report (Windows .NET SHA-256 PASS). New vectors are proposed test fixtures, not executed candidate tests. For framed vectors, the exact canonical preimage is printed; do not use implementation-under-test to calculate expected digests. Independently compare canonical bytes AND digest. Synthetic data only. Projection vectors exercise preimage extraction; full valid-record fixtures must additionally include derived fields and valid cross-field values. No authorization is implied by them.

| Vector | Canonical bytes (hex) | SHA-256 |
|---|---|---|
| CV01 | `7b7d` | `44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a` |
| CV02 | `7b2261223a312c2262223a327d` | `43258cff783fe7036d8a43033f830adfc60ec037382473548ac742b888292777` |
| CV03 | `7b2274657874223a22636166c3a9227d` | `fddf2a5f8e88ebba1f1d753f3f1007780a7cf5af7e7ec350f8fb8af70fdc53d6` |
| CV04 | `7b2274657874223a2263616665cc81227d` | `747fa934aa290c52fbc6bfd5a6b1e87253d651728f7a68c7ddb79f1ec750358d` |
| CV05 | `7b22696473223a5b2241222c2242225d7d` | `c35364d227c1f3e1f976fa5077dce6d38fc3ab5f2be293485aab529f950dba9c` |
| CV06 | `7b226174223a22323032362d31322d31315431343a35313a30302e3030303030305a227d` | `1129f251f22000891c6f00f184c09d6ba28eb6221c91b4d9213d035da7063839` |

### NCS-DP02

Canonical preimage (UTF-8, no final newline):
```json
{"domain":"PLAN_APPROVAL_SUBJECT","payload":{"assessment_id":"ASM-001","configuration_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_revision_id":"CTX-1","mandatory_coverage_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","provider_id":"PACK-001","provider_revision":"PROV-1","question_bank_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","revision":1,"schema_version":"1.0.0","supersedes_plan_revision_id":null},"profile":"UR-C14N-1"}
```
Expected SHA-256: `4f02e68f396ad996d0388b50f272d650c8cec98f0eed55214572089eefd15c44`

### NCS-DP03

Canonical preimage (UTF-8, no final newline):
```json
{"domain":"APPLICABILITY_SUBJECT","payload":{"approved_plan_revision_id":"PLAN-1","assessment_id":"ASM-001","basis_refs":["A","B"],"condition_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","condition_id":"COND-1","configuration_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_revision_id":"CTX-1","decided_at":"2026-12-15T14:00:00.000000Z","decision":"NOT_APPLICABLE","decision_id":"DEC-001","human_decision_maker_id":"HUM-1","question_bank_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","question_id":"Q-001","rationale":"Synthetic basis","requirement_ref":"5.2","revision":1,"schema_version":"1.0.0","supersedes_revision_id":null},"profile":"UR-C14N-1"}
```
Expected SHA-256: `adefe3ea04a6b84686fdbbaf2fec7211e6121f04457804b9612948a9d51d0af2`

### NCS-DP04

Canonical preimage (UTF-8, no final newline):
```json
{"domain":"AUTHORITY_SNAPSHOT","payload":{"assurance_classification":"CONTROLLED_DEMONSTRATION","authority_registry_id":"REG-1","authority_snapshot_id":"AUTH-SNAP-1","effective_from":"2026-12-15T14:00:00.000000Z","effective_until":null,"independence_rules":[],"issued_at":"2026-12-15T14:00:00.000000Z","principals":[],"revision":1,"revocations":[],"role_assignments":[],"schema_version":"1.0.0","source_reference":"synthetic","supersedes_snapshot_id":null},"profile":"UR-C14N-1"}
```
Expected SHA-256: `8787d3f9d54a118bff316b6d5516c10acb5c81dd1c2e313e36a17ca34b0c882c`

### NCS-DP05

Canonical preimage (UTF-8, no final newline):
```json
{"domain":"WORKFLOW_TRACE","payload":{"approved_plan_revision_id":null,"assessment_id":"ASM-001","assurance_classification":"CONTROLLED_DEMONSTRATION","authority_snapshot_id":null,"entries":[],"execution_revision_id":"EXEC-1","execution_state":"CREATED","governance_snapshot_digest":null,"provider_snapshot_digest":null,"record_revisions":[],"requirement_summaries":[],"run_id":"RUN-1","schema_version":"1.0.0","trace_id":"TRACE-1"},"profile":"UR-C14N-1"}
```
Expected SHA-256: `619cda28d095bf97006766c9b41cf443c05e2a50f856a93f84f2294ed0e6373e`

### NCS-R01

Canonical preimage (UTF-8, no final newline):
```json
{"content_digest":"4f02e68f396ad996d0388b50f272d650c8cec98f0eed55214572089eefd15c44","dependencies":["CTX-1","PROV-1"],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"ASM-001","profile":"UR-C14N-1","record_type":"ASSESSMENT_PLAN"}
```
Expected SHA-256: `0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0`

Expected revision ID: `REV-0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0`

### NCS-R02

Canonical preimage (UTF-8, no final newline):
```json
{"content_digest":"adefe3ea04a6b84686fdbbaf2fec7211e6121f04457804b9612948a9d51d0af2","dependencies":["CTX-1","PLAN-1"],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"DEC-001","profile":"UR-C14N-1","record_type":"APPLICABILITY_DECISION"}
```
Expected SHA-256: `cbd7591b294cd16e88e6b372210f12729270a88a3a97d22532d18fa3d9f614d0`

Expected revision ID: `REV-cbd7591b294cd16e88e6b372210f12729270a88a3a97d22532d18fa3d9f614d0`

### NCS-DP10-PLAN_APPROVAL_BINDING

Canonical preimage (UTF-8, no final newline):
```json
{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"approved_at":"2026-12-15T14:00:00.000000Z","assessment_id":"ASM-001","authorization_record_id":"AUTH-1","configuration_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_revision_id":"CTX-1","mandatory_coverage_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","plan_digest":"4f02e68f396ad996d0388b50f272d650c8cec98f0eed55214572089eefd15c44","provider_id":"PACK-001","provider_revision":"PROV-1","question_bank_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","revision":1,"schema_version":"1.0.0","supersedes_plan_revision_id":null},"record_type":"PLAN_APPROVAL_BINDING"},"profile":"UR-C14N-1"}
```
Expected SHA-256: `9e468339501b61d839a7f4a10698b59f75439eb157e6099cfcfdb21326fe9ee5`

### NCS-REV-PLAN_APPROVAL_BINDING

Canonical preimage (UTF-8, no final newline):
```json
{"content_digest":"9e468339501b61d839a7f4a10698b59f75439eb157e6099cfcfdb21326fe9ee5","dependencies":["AUTH-1","REV-0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0"],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"ASM-001","profile":"UR-C14N-1","record_type":"PLAN_APPROVAL_BINDING"}
```
Expected SHA-256: `60748e1ce6c107fad1c88df83b1171f7815cf54660fd4fcfdcc8c3d594e41d6e`

Expected revision ID: `REV-60748e1ce6c107fad1c88df83b1171f7815cf54660fd4fcfdcc8c3d594e41d6e`

### NCS-DP10-HUMAN_AUTHORIZATION_RECORD

Canonical preimage (UTF-8, no final newline):
```json
{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"action":"APPROVE_ASSESSMENT_PLAN","approval_rule_id":"HAR-007","approvals":[{"approved_at":"2026-12-15T14:00:00.000000Z","basis_refs":["A"],"principal_id":"HUM-1","rationale":"Synthetic assertion","role_assignment_id":"ASSIGN-1"}],"assessment_id":"ASM-001","authority_snapshot_id":"AUTH-SNAP-1","authorization_record_id":"AUTH-1","decision":"APPROVED","issued_at":"2026-12-15T14:00:00.000000Z","originator_principal_id":"HUM-0","schema_version":"1.0.0","source_record_ref":"synthetic","subject_digest":"4f02e68f396ad996d0388b50f272d650c8cec98f0eed55214572089eefd15c44","subject_id":"ASM-001","subject_revision_id":"REV-0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0","subject_type":"ASSESSMENT_PLAN","supersedes_authorization_id":null,"valid_until":null},"record_type":"HUMAN_AUTHORIZATION_RECORD"},"profile":"UR-C14N-1"}
```
Expected SHA-256: `59811e16c11b6b71593583cae0ab17fd4c173dac7e0e2817d63515361937885d`

### NCS-REV-HUMAN_AUTHORIZATION_RECORD

Canonical preimage (UTF-8, no final newline):
```json
{"content_digest":"59811e16c11b6b71593583cae0ab17fd4c173dac7e0e2817d63515361937885d","dependencies":["AUTH-SNAP-1","REV-0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0"],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"AUTH-1","profile":"UR-C14N-1","record_type":"HUMAN_AUTHORIZATION_RECORD"}
```
Expected SHA-256: `248ec84e66c1fbea9beba10cf98dc07e09be7fd6dd816adfd7ec76633d6454de`

Expected revision ID: `REV-248ec84e66c1fbea9beba10cf98dc07e09be7fd6dd816adfd7ec76633d6454de`

### NCS-DP10-APPLICABILITY_DECISION_RECORD

Canonical preimage (UTF-8, no final newline):
```json
{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"approved_plan_revision_id":"PLAN-1","assessment_id":"ASM-001","authorization_record_id":"AUTH-2","basis_refs":["A","B"],"condition_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","condition_id":"COND-1","configuration_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","context_revision_id":"CTX-1","decided_at":"2026-12-15T14:00:00.000000Z","decision":"NOT_APPLICABLE","decision_id":"DEC-001","human_decision_maker_id":"HUM-1","question_bank_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","question_id":"Q-001","rationale":"Synthetic basis","requirement_ref":"5.2","revision":1,"schema_version":"1.0.0","supersedes_revision_id":null},"record_type":"APPLICABILITY_DECISION_RECORD"},"profile":"UR-C14N-1"}
```
Expected SHA-256: `23eaa1cabde80764eefd8ae664b3a4474c43edd1f6981f6a957f8ca124f94d57`

### NCS-REV-APPLICABILITY_DECISION_RECORD

Canonical preimage (UTF-8, no final newline):
```json
{"content_digest":"23eaa1cabde80764eefd8ae664b3a4474c43edd1f6981f6a957f8ca124f94d57","dependencies":["AUTH-2","REV-cbd7591b294cd16e88e6b372210f12729270a88a3a97d22532d18fa3d9f614d0"],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"DEC-001","profile":"UR-C14N-1","record_type":"APPLICABILITY_DECISION_RECORD"}
```
Expected SHA-256: `5531988cfd57e1d102cdb95533636c29e85dbf19c3f5edcde6b7f09d453dfadf`

Expected revision ID: `REV-5531988cfd57e1d102cdb95533636c29e85dbf19c3f5edcde6b7f09d453dfadf`

### NCS-DP10-AUTHORITY_SNAPSHOT

Canonical preimage (UTF-8, no final newline):
```json
{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"assurance_classification":"CONTROLLED_DEMONSTRATION","authority_registry_id":"REG-1","authority_snapshot_id":"AUTH-SNAP-1","effective_from":"2026-12-15T14:00:00.000000Z","effective_until":null,"independence_rules":[],"issued_at":"2026-12-15T14:00:00.000000Z","principals":[],"revision":1,"revocations":[],"role_assignments":[],"schema_version":"1.0.0","source_reference":"synthetic","supersedes_snapshot_id":null},"record_type":"AUTHORITY_SNAPSHOT"},"profile":"UR-C14N-1"}
```
Expected SHA-256: `57e4bbf9dfc7bcf5c087089bf50345383bae96d3d25b59a82790e931b4067817`

### NCS-REV-AUTHORITY_SNAPSHOT

Canonical preimage (UTF-8, no final newline):
```json
{"content_digest":"57e4bbf9dfc7bcf5c087089bf50345383bae96d3d25b59a82790e931b4067817","dependencies":[],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"REG-1","profile":"UR-C14N-1","record_type":"AUTHORITY_SNAPSHOT"}
```
Expected SHA-256: `47f74f5874329be0f947e5321669919099080cb643d257fa08e4601f7f84fded`

Expected revision ID: `REV-47f74f5874329be0f947e5321669919099080cb643d257fa08e4601f7f84fded`

### NCS-DP10-WORKFLOW_TRACE

Canonical preimage (UTF-8, no final newline):
```json
{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"approved_plan_revision_id":null,"assessment_id":"ASM-001","assurance_classification":"CONTROLLED_DEMONSTRATION","authority_snapshot_id":null,"entries":[],"execution_revision_id":"EXEC-1","execution_state":"CREATED","governance_snapshot_digest":null,"provider_snapshot_digest":null,"record_revisions":[],"requirement_summaries":[],"run_id":"RUN-1","schema_version":"1.0.0","trace_id":"TRACE-1"},"record_type":"WORKFLOW_TRACE"},"profile":"UR-C14N-1"}
```
Expected SHA-256: `58cdccc5a025585dcef7e0db1aef3aaadcb6af9ddc01dbf957bc7a628465e434`

### NCS-REV-WORKFLOW_TRACE

Canonical preimage (UTF-8, no final newline):
```json
{"content_digest":"58cdccc5a025585dcef7e0db1aef3aaadcb6af9ddc01dbf957bc7a628465e434","dependencies":["EXEC-1"],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"TRACE-1","profile":"UR-C14N-1","record_type":"WORKFLOW_TRACE"}
```
Expected SHA-256: `47be10e388cd0368658e6a66952b2d4c0cc2ef076be417dfcd0358c73c99c8ec`

Expected revision ID: `REV-47be10e388cd0368658e6a66952b2d4c0cc2ef076be417dfcd0358c73c99c8ec`

### NCS-DP10-FINALIZATION_RECORD

Canonical preimage (UTF-8, no final newline):
```json
{"domain":"WORKFLOW_RECORD_CONTENT","payload":{"record":{"applicable_question_count":0,"approved_plan_revision_id":"REV-0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0","assessed_question_count":0,"assessment_id":"ASM-001","disposed_finding_count":0,"eligibility":"NOT_ELIGIBLE","evaluated_at":"2026-12-15T14:00:00.000000Z","execution_revision_id":"EXEC-1","finalization_record_id":"FIN-1","gate_results":[{"basis_revision_ids":[],"gate_id":"FG01","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG02","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG03","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG04","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG05","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG06","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG07","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG08","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG09","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG10","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG11","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG12","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG13","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"},{"basis_revision_ids":[],"gate_id":"FG14","reason_code":"NO_EVIDENCE","status":"NOT_ESTABLISHED"}],"mandatory_question_count":0,"not_applicable_question_count":0,"record_set_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","required_finding_count":0,"schema_version":"1.0.0","trace_prefix_digest":"aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa","unresolved_question_count":0,"unsupported_question_count":0},"record_type":"FINALIZATION_RECORD"},"profile":"UR-C14N-1"}
```
Expected SHA-256: `d844b74593db4d821a71680698ddedf8bb9c56e20960efef4bffa5c7c03cd92c`

### NCS-REV-FINALIZATION_RECORD

Canonical preimage (UTF-8, no final newline):
```json
{"content_digest":"d844b74593db4d821a71680698ddedf8bb9c56e20960efef4bffa5c7c03cd92c","dependencies":["EXEC-1","REV-0a75ebfa76eedab5e620f59e3ea93e2a12ea0558010342fbaeffb038447476c0"],"domain":"WORKFLOW_RECORD_REVISION","logical_id":"FIN-1","profile":"UR-C14N-1","record_type":"FINALIZATION_RECORD"}
```
Expected SHA-256: `0db814a28845086c4ca393f681bcf294e0c9370f78704baa671fc749953da60e`

Expected revision ID: `REV-0db814a28845086c4ca393f681bcf294e0c9370f78704baa671fc749953da60e`

### NCS-DP08

Canonical preimage (UTF-8, no final newline):
```text
410d0a420a
```
DP08 above is hex of raw bytes, not JSON.
Expected SHA-256: `4251f6fcb362ff199d419e7f08a23653701a09b70b08c10d3d0ed4ed2dbd5b92`

### 7.1 Fixture reconstruction and adversarial objectives

For DP02 full WC01 add `plan_revision_id` = NCS-R01 output, `plan_digest` = NCS-DP02 hash, authorization_record_id AUTH-1 and approved_at T. For DP03 full WC03 add decision_revision_id = NCS-R02 output, authorization_record_id AUTH-2. For DP04/05 full WC06/WC04 add snapshot_digest/trace_digest respectively from vector. WC02 and WC05 complete records appear within DP10 vectors. These are independent record fixtures, not a linked assessment; opaque references need not resolve in S1. DP10 record payload for WC01/WC03 omits subject revision only; companion output never substitutes for subject ID. Test projection extraction from reconstructed records. Also exercise nonempty WC06 principal/assignment/revocation/rule objects and WC04 entries/record_revisions/requirement_summaries (synthetic IDs, valid intervals, contiguous sequences). Generate valid fixtures with all keys; derive negatives by single mutation. For every required field in every nested/top-level object remove it; reject extra field, wrong type, null where not permitted; test all enum values and unknown value, boundaries and malformed Unicode/date/digest/ID. Reject role/action override, mismatched action/rule/subject, empty approvals, duplicate principal or assignment, expired-before-issued window, plan self approval, first revision with predecessor, later missing predecessor, self link, duplicate gates, gate eligibility contradiction, counter overflow, invalid intervals, duplicate identity keys, cyclic trace dependencies, trace sequence gaps, missing/unresolved IDs outside expected, and unknown contract/schema resolution. Verify invalid record is never auto repaired. Do not claim external authorization.

Canonical negatives: duplicate JSON keys including escaped-equivalent keys, BOM, malformed UTF-8, unpaired surrogates, floats incl 1.0, NaN/Infinity, signed64 overflow, invalid calendar/time, non-string keys, unsupported host types; verify integer extrema and bool distinct, controls and slash escape rules, Unicode composed/decomposed difference, ordered array reversal changes bytes, permutations of every designated set preserve bytes, duplicates rejected (including differing objects sharing key), no input mutation. For DP08 compare LF vs CRLF bytes; different hashes. For each projection mutate one included field (changes digest) and excluded field (no change); use valid projected data, test no hidden key removal. For revision: permutations of dependencies stable; duplicate caller entries rejected; changed domain/type/logical/content/dependency membership changes ID; unknown type rejected; self/cycle rejected with supplied graph; external references not claimed resolved. Verify DP10 never hashes derived companion ID. Validate frozen v2 unchanged, don't retrofit UR-C14N-1. CV07–18 historical objectives remain unverified; new tests are named NCS vectors, no claimed equivalence.

## 8. Gap closure and acceptance mapping

| Report gap | Resolution | Test evidence required |
|---|---|---|
| WC01 provider revision, refs, predecessor, linkage | 2, 4.1, 6 | field matrix, lineage, DP02/R01 |
| WC02 vocabulary, nullable fields, approvals | 2, 3.1, 4.2 | tuple/interval/uniqueness, denial, DP10 |
| WC03 basis/predecessor/dependencies | 4.3, 5, 6 | basis, local lineage, DP03/R02 |
| WC04 enums, links, sequence, identities | 3, 4.4, 5, 6 | nested trace fixtures, DP05 |
| WC05 counts/gates/basis | 4.5, 4.7 | exact gate coverage and contradictions |
| WC06 roles/actions/boolean/interval/refs/keys | 3, 4.6, 5 | snapshot nested tests, DP04 |
| Canonical arrays | 5 | permutation and duplicate tests |
| Exact projections/framing/dependencies | 6, 7 | literal known-answer bytes/hashes and negative tests |
| DP01/06/07/09 boundaries | 6.1 | preserve legacy; verify absence of runtime implementation |

S1-AC01 six closed schemas; AC02 structural/pure semantic checks; AC03 CV01–06 and NCS canonical tests; AC04 digest and identity fixtures; AC05 all 402 original test identities and new tests pass unchanged, no skip/xfail/xpass; AC06 exact allowlist and all protected bytes; AC07 actual candidate wheel/install all six schemas and existing schema bytes; AC08 no runtime scope expansion. Tests only three approved test modules, inline fixtures. No new files in repository beyond allowlist. Use separate external S1 workspace and candidate environment; preserve S0. Candidate import origins verified; capture full test IDs and logs; use existing verified dependencies and local artifacts only; STOP if additional acquisition required. No build/test writes to original protected files. Full candidate diff, commit/tree, package hash, inventory, command logs and criterion outcomes in one external report. No acceptance based on test count alone. Existing regression failure or schema guard conflict is STOP, not permission to edit existing tests. Routine corrections in allowed files before final verification permitted.
