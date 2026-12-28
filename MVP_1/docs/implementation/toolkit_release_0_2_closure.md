# Toolkit Release 0.2 closure record

## 2026-12-28 owner decisions

- Phase 07 accepted by the owner on 2026-12-28.
- M0 and overall Toolkit Release 0.2 were approved with a recorded exception
  by the owner on 2026-12-28.
- Independent review of Phases 05, 06 and 07: none recorded.

The owner recorded this written exception on 2026-12-28.

> The M0 gate requires "independent finding closure verified". No independent check
> of the F01-F04 closure was made. The owner knows this item is not met and approves M0 with it
> recorded as an open exception.

The approval takes effect when the pull request carrying this record is merged with GitHub Actions green on Python 3.11, 3.12 and 3.13.

## What Release 0.2 delivered

| Phase | Delivery | Pull request or repository record |
| --- | --- | --- |
| 01 | Established the Clause 05 baseline, recorded the source-artifact inventory, and set the Clause 04 compatibility boundary. | PR #19, `db5fc22` |
| 02 | Defined clause-neutral v2 contracts for assessment plans, evidence, decisions, findings, and reports. | PR #20, `32861cf` |
| 03 | Added the shared governed kernel for evidence integrity, acceptance, assessment outcomes, findings, and report state. | PR #21, `111cf69` |
| 04 | Added the deterministic Clause 05 bank of 21 questions, 46 evidence mappings, and 15 source artifacts, with explicit rules for combining evidence and aggregating results. | PR #22, `a561e7d`. PR #24, `be5a738`, reconciled the baseline and applicability design. |
| 05 | Added the reusable governed workflow and Clause 05 provider, including authorized applicability decisions, evidence review and acceptance, finding disposition, finalization gates, and verified local publication. | PR #25, `3c34f15`. PR #27, `b63ac9e`, recorded [Phase 05 closure](toolkit_release_0_2_phase_5_closure.md). |
| 06 | Added two Clause 05 portfolio scenarios using synthetic records from one common source, with reproducible summaries, focused adversarial fixtures, wheel verification, and Windows CI. | PR #29, `672c316`. See [Phase 06 validation](toolkit_release_0_2_phase_6_validation.md). |
| 07 | Recorded the Phase 06 and G0 decisions, explained the Clause 04 demo difference, and added the [Clause 05 understanding guide](../understanding/toolkit_release_0_2_clause05_understanding.md) and this closure record. | Phase 07 commits `3f88828`, `c6ae779`, and `fa367da` precede this record. The available Git history has no Phase 07 pull request number. |

The generic JSON-pack provider was merged in PR #26 at `7c42d1a`. It
satisfies a separate common-rules requirement outside the W1C gate. The
Python package version is `0.4.0`.

## M0 acceptance gate

Item wording comes from master plan section 5, W1C, as recorded in the
[Phase 06 validation table](toolkit_release_0_2_phase_6_validation.md#m0-acceptance-gate).

| Item | Final status | Evidence and outstanding conditions |
| --- | --- | --- |
| "G0 and independent finding closure verified" | **G0 approved. Independent finding closure NOT MET.** | The owner approved G0 on 2026-12-28, after the W1 work in Phases 05 and 06. The dated Phase 06 acceptance entry records that decision. No independent check of F01–F04 was made. Independent finding closure remains an open exception. |
| "21 configured questions governed" | EVIDENCED BY PHASE 06 | `test_complete_finishes_and_publishes` and `test_fixture_f_only_missing_applicability_is_unresolved` exercise all 21 questions, including the conditional question. |
| "5.1–5.3 aggregation correct" | EVIDENCED BY PHASE 06 | The two checked-in summaries record outcomes for all three subclauses. The Phase 06 replay test and fresh P07-C comparison matched those summaries. |
| "human acceptance and finding disposition distinct" | EVIDENCED EARLIER | `test_governed_clause05_complete_draft_with_disposition` and `test_disposition_required_for_unsupported_and_checkpoint_replay` exercise distinct decisions. Phase 06 fixtures a–c corroborate the distinction. |
| "report gates fail closed" | EVIDENCED BY PHASE 06 | `test_fixture_b_omit_finding_disposition` and `test_fixture_f_only_missing_applicability_is_unresolved` check the exact failed gates, DRAFT status, and absence of a publication receipt. |
| "both scenarios and focused adversarial fixtures reproducible" | EVIDENCED BY PHASE 06 | The same-root replay matched all 14 named runtime files byte for byte. Fixtures a–h passed in the recorded suites, and the fresh P07-C run matched both committed summaries. |
| "Clause 4 untouched" | EVIDENCED BY PHASE 06 | The protected inventories matched byte for byte, and all 24 regenerated Clause 04 portfolio artifacts matched the tracked files. P07-C independently rechecked the 243 protected hashes. The historical governed-demo difference is recorded below. |
| "all existing and new tests and CI green" | OPEN FOR FINAL CI | The P07-C Windows suite passed 864 tests. The owner showed all six GitHub Actions checks passing for PR #29. The pull request carrying this closure record still requires green checks on Python 3.11, 3.12 and 3.13. |
| "documentation and owner sign-off complete" | DOCUMENTED AND OWNER SIGN-OFF RECORDED | The Phase 07 guide and closure record are complete. The owner accepted Phase 07 on 2026-12-28. M0 and overall Toolkit Release 0.2 were approved with a recorded exception on that date. The approval takes effect on the merge condition stated above. |

## P07-C verification

- Windows with Python 3.11.3 ran
  `python -m pytest MVP_1/tests -q -p no:cacheprovider`. All 864 tests
  passed with one existing warning for the unpinned Clause 05 pack.
- All 243 protected checkout SHA-256 hashes matched the
  [before inventory](../validation/phase06_protected_inventory_before.txt).
- From a fresh temporary output root, `--verify-portfolio` matched both
  committed Clause 05 summaries. The two scenarios use synthetic records
  from one common source. COMPLETE reached `COMPLETED / FINAL` with a
  publication receipt. INCOMPLETE reached `BLOCKED / DRAFT` with diagnostics.
  FINAL means workflow completion only.

## Limitations carried forward

- The historical S0-F04 standalone comparison and the historical S2
  legacy-append compatibility probe remain recorded as FAIL. The earlier
  archive and TLS failures, dependency and event equivalence limitations,
  historical objectives, and cross-platform execution limitations remain
  recorded in the [Phase 05 closure](toolkit_release_0_2_phase_5_closure.md).
- Fresh governed Clause 04 demo runs at `b63ac9e` and in S4 produced DRAFT
  with four pending findings. The tracked August 26 historical output
  records FINAL. P07-A reproduced the switch at `5fe8aa0`, which added
  evidence-integrity checks that require accepted evidence. The demo
  supplies no evidence manifest or reviews, so its references cannot
  establish accepted evidence. The demo and historical output were preserved.
- The Clause 05 pack still produces an unpinned-pack warning.
- The Clause 05 register descriptions for S5-02 through S5-05 still differ
  from the repository template identities.
  See the [baseline inventory](../baseline/toolkit_release_0_2_clause05_inventory.md#confirmed-traceability-mismatch).
- The synthetic scenarios use S5-02 for a release review, S5-03 for a
  service risk decision, and S5-04 for a change record. The corresponding
  template types are an AI risk register, an impact assessment (DPIA),
  and a third-party model risk assessment. No outcome depends on those
  records. Both affected questions, `Q-C05-5.1-003` and `Q-C05-5.2-008`,
  use `ANY_OF`, and both scenarios accept the S5-05 leadership minutes
  for each question. The scenario record-type mismatch is carried forward
  for correction in a later release.
- Publication works on Windows only. On Python 3.13, the publication code
  emits a `PurePath.is_reserved()` deprecation warning. The
  `--verify-portfolio` option requires a checkout because the committed
  comparison summaries are absent from the wheel.
- The scenario evidence, requests, and authority records are synthetic and
  share one common source. They exercise `CONTROLLED_DEMONSTRATION` and
  do not demonstrate independent human authority.
