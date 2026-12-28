# Toolkit Release 0.2 Phase 06 validation

Phase 06 is a candidate for owner acceptance. Phase 07 and overall Toolkit
Release 0.2 approval remain outstanding.

## Regression suite

The S3 baseline at `aaee11c` passed 863 tests locally on Windows with
Python 3.11.3. The owner reported that GitHub Actions passed on Python 3.11,
3.12, and 3.13 for that commit. S4 adds one test that isolates missing
applicability from all other unresolved outcomes.

The S4 suites ran on Windows with
`python -m pytest MVP_1/tests -q -p no:cacheprovider`.

| Local Python | Result |
| --- | --- |
| 3.11.3 | 864 passed, 1 warning |
| 3.12 | Local run unavailable. No Python 3.12 installation was found. |
| 3.13.11 | 864 passed, 934 warnings |

Both local runs reported the existing unpinned Clause 05 pack warning.
Python 3.13 also reported 933 instances of the `PurePath.is_reserved()`
deprecation in the publication code.

## Clause 05 portfolio and fixtures

The runner verified both committed summaries from a fresh Windows temporary
output root with `--verify-portfolio`. COMPLETE reached verified FINAL.
INCOMPLETE returned DRAFT with `Q-C05-5.2-002`, `Q-C05-5.2-006`, and
`Q-C05-5.3-006` unresolved.

| Fixture | Input change or control | Observed outcome and report | All failed gates or stop reason |
| --- | --- | --- | --- |
| a | COMPLETE keeps its reviewed S5-06 rejection and the accepted finding disposition. | Q-C05-5.2-003 and clause 5.2 stayed UNSUPPORTED. Publication was verified and the report was FINAL. | None. All 14 gates passed. |
| b | Remove the Q-C05-5.2-003 finding disposition and its authorization. | The question stayed UNSUPPORTED and the finding stayed pending. The report was DRAFT. | FG11 `finding_dispositions_missing` |
| c | Remove acceptance of S5-15 and keep its matching content review. | Q-C05-5.1-004 was UNRESOLVED. S5-15 received no credit and the report was DRAFT. | FG08 `unresolved_mandatory_questions`, FG11 `finding_dispositions_missing` |
| d | Use INCOMPLETE's question-specific S5-01 decisions. | S5-01 supported Q-C05-5.2-001. Q-C05-5.2-002 remained UNRESOLVED and the report was DRAFT. | FG05 `invalid_applicability`, FG08 `unresolved_mandatory_questions`, FG11 `finding_dispositions_missing` |
| d, substitution | Offer the existing Q-C05-5.2-001 acceptance under Q-C05-5.2-002. | The workflow refused the substitution before recording a report. | S08 `operational_subject_mismatch`. Gates were unevaluated. |
| e | Remove S5-05 and its decisions. Retain S5-14 and S5-11 for Q-C05-5.3-006. | The schedule and role evidence left actual reporting UNRESOLVED. The report was DRAFT. | FG08 `unresolved_mandatory_questions`, FG11 `finding_dispositions_missing` |
| f | Use INCOMPLETE with its applicability decision and head absent. | All 21 questions stayed in coverage. Q-C05-5.2-006 was UNRESOLVED and the report was DRAFT. | FG05 `invalid_applicability`, FG08 `unresolved_mandatory_questions`, FG11 `finding_dispositions_missing` |
| f, isolated | Remove only Q-C05-5.2-006 applicability, its bindings, and the S5-09 manifest item and decisions from COMPLETE. | All 21 questions stayed in coverage. Q-C05-5.2-006 was the only UNRESOLVED question and the report was DRAFT. | FG05 `invalid_applicability`, FG08 `unresolved_mandatory_questions`, FG11 `finding_dispositions_missing` |
| g | Change the content of S5-06 after declaring its hash. | The workflow refused the review before recording a report. | S07 `review_requires_verified_evidence`. Gates were unevaluated. |
| h, automated | Present an automated acceptor in a dedicated authority snapshot. | Authority snapshot validation refused the input. No report was written. | `schema_enum` on `principal_type`. Gates were unevaluated. |
| h, outside scope | Present a human acceptor whose effective assignment covers a different assessment. | The workflow recorded content review and refused acceptance. No report was written. | S08 `role_or_scope_mismatch`. Gates were unevaluated. |

## Reproducibility and packaging

S3 ran the CLI twice with `--verify-portfolio`, recreating the same absolute
scratch root between runs. All 14 named files matched byte for byte. The
replay test also verified exact readback of an installed bundle and refusal
of a conflicting bundle without changing its bytes. The summary projections
matched fresh runs at different roots.

S3 built the version 0.4.0 wheel and verified that it contained byte-identical
copies of both requests, both authority files, and all 16 evidence files.
The initial dependency install hit a certificate-chain error. Dependencies
were downloaded with system certificate verification and the wheel was
installed offline in a clean virtual environment outside the checkout. The
installed CLI reached verified FINAL for COMPLETE and DRAFT for INCOMPLETE
with an explicit runtime output root.

## Digest and protected-path checks

| Input | Confirmed digest | Independent verification |
| --- | --- | --- |
| Clause 05 provider descriptor | `70f73e6c9071099c7065cabf1df1281af9a5edd7727ea3ff0157752ed189bfe3` | Reconstructed from the committed question bank and evidence map with standard-library JSON and SHA-256. Matched the provider descriptor and the runner's literal pin. |
| S56 policy | `c2bd9022c23087d3406e4b0aa01a433cce370fb97e997e5b11458ff092fed954` | Hashed the committed Git blob and the checkout bytes with CRLF normalized to LF. Both matched the runner's literal pin. |

All 243 protected files matched their original checkout SHA-256 hashes. The
[before](../validation/phase06_protected_inventory_before.txt) and
[after](../validation/phase06_protected_inventory_after.txt) inventories
matched byte for byte.

## Clause 04 regression

The legacy demo, governed demo, and portfolio scenarios ran from scratch
copies. All 24 regenerated portfolio artifacts matched the tracked outputs
byte for byte. The legacy demo report matched its tracked content after
excluding the generated timestamp.

The governed demo completed as DRAFT with four pending findings at both the
pre-Phase-06 baseline `b63ac9e` and the S4 test commit `2517853`. The tracked
historical demo records FINAL with no pending findings. Across the two fresh
runs, the DRAFT reports and event streams matched after excluding timestamps
and event durations, and the acceptance summaries matched. The tracked
Clause 04 outputs were preserved.

## M0 acceptance gate

Source for the item wording is the master plan, section 5, W1C, a planning
document held outside the repository.

| item | status | evidence | what remains |
| --- | --- | --- | --- |
| "G0 and independent finding closure verified" | OPEN | — | Verify G0 approval and independent F01–F04 closure. The repository has no G0 approval record and cites F01–F04 closure from a workbook held outside it. |
| "21 configured questions governed" | EVIDENCED BY PHASE 06 | `test_complete_finishes_and_publishes` and `test_fixture_f_only_missing_applicability_is_unresolved` exercise all 21 configured questions, including conditional coverage. | — |
| "5.1–5.3 aggregation correct" | EVIDENCED BY PHASE 06 | Both checked-in `summary.json` files record all three clause outcomes. `test_same_root_replay_and_installed_bundle_conflict` verifies the summaries against fresh runs. | — |
| "human acceptance and finding disposition distinct" | EVIDENCED EARLIER | `test_governed_clause05_complete_draft_with_disposition` and `test_disposition_required_for_unsupported_and_checkpoint_replay` exercise the separate decisions. Phase 06 fixtures a–c corroborate the distinction. | — |
| "report gates fail closed" | EVIDENCED BY PHASE 06 | `test_fixture_b_omit_finding_disposition` and `test_fixture_f_only_missing_applicability_is_unresolved` assert the exact failed gates, DRAFT status, and absence of a publication receipt. | — |
| "both scenarios and focused adversarial fixtures reproducible" | EVIDENCED BY PHASE 06 | `test_same_root_replay_and_installed_bundle_conflict`, the named fixtures a–h in `test_clause05_portfolio_scenarios.py`, and the recorded S3 and S4 suite runs. | — |
| "Clause 4 untouched" | EVIDENCED BY PHASE 06 | The before and after protected inventories are byte-identical. The S4 regression matched all 24 tracked portfolio artifacts byte for byte. | See the governed-demo limitation below. |
| "all existing and new tests and CI green" | OPEN | — | GitHub Actions must pass on the final commit for Python 3.11, 3.12, and 3.13. |
| "documentation and owner sign-off complete" | OPEN | — | Complete the Phase 07 documents and obtain owner approval. |

The common rules separately require the generic JSON-pack provider. It was
merged in PR #26 at `7c42d1a` and is outside the W1C gate.

## 2026-12-28 owner acceptance

Phase 06 accepted by the owner on 2026-12-28.
Phase 06 independent review: none recorded.

PR #29 was merged as `672c316`. As shown by the owner, all six GitHub Actions
checks passed across push and pull request runs on Python 3.11, 3.12, and
3.13. The commit hashes from before the squash merge are on branch
`feature/toolkit-0.2-phase-06-scenarios`.

Changes since the S4 M0 record:

- "all existing and new tests and CI green": met for PR #29.
- G0 approved by the owner on 2026-12-28. The master plan placed G0 before
  W1. This approval was given after the W1 work (Phases 05 and 06) was done.
  Independent check of the F01-F04 closure: none made. The owner confirmed
  on 2026-12-28 that the only person named for it helped build or owns the
  toolkit. Independent finding closure stays OPEN.

## Scope and limitations

- The request and authority records are synthetic, come from one common
  source, and do not demonstrate independent human authority.
- FINAL means workflow completion only.
- Publication works on Windows only.
- `--verify-portfolio` requires a repository checkout because the summaries
  are absent from the wheel. Run the installed package with an explicit
  `--output-root`.
- The governed Clause 04 demo yields DRAFT with four pending findings on both
  `b63ac9e` and the S4 test commit `2517853`. The tracked historical output
  records FINAL. The demo and its tracked output were preserved.
- Independent review: none recorded.
