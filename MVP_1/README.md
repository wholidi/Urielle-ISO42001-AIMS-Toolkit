# MVP_1 — Governed Clause 04 and Clause 05 Assessments

`MVP_1` is the executable part of the Urielle ISO/IEC 42001 AIMS Toolkit. It
combines a frozen deterministic Clause 04 readiness engine with governed
orchestration, evidence decisions, finding generation, explicit human review,
and auditable report generation. It also includes the clause-neutral governed
Clause 05 assessment workflow accepted at Toolkit Release 0.2 Phase 05.

The implementation is an audit-readiness and portfolio demonstration. It does
not provide certification, make certification decisions, or replace qualified
human review.

For a phase-by-phase explanation of why each layer exists, start with the
[`docs/phases/` understanding guide](docs/phases/README.md).

Toolkit Release 0.2 Phase 2 adds clause-neutral `2.0.0` data contracts under
`agentic_assessment/schemas/v2/`. See the
[`controlled-vocabulary guide`](docs/implementation/toolkit_release_0_2_phase_2_controlled_vocabulary.md).

Toolkit Release 0.2 Phase 3 adds a clause-neutral shared governed kernel under
`agentic_assessment/shared_kernel/`. It validates linked v2 records, preserves
question-specific human acceptance, derives deterministic findings and report
state, and leaves the Clause 04 runtime unchanged. See
[`ADR-0004`](docs/architecture/ADR-0004-shared-governed-kernel.md) and the
[`Phase 3 implementation guide`](docs/implementation/toolkit_release_0_2_phase_3_shared_kernel.md).

Toolkit Release 0.2 Phase 4 adds the deterministic Clause 05 question bank,
evidence map, adapter, and aggregation library. It contains 21 mandatory
questions, 46 mappings, and 15 source artifacts. Phase 04 was approved on
9 October 2026 and merged through PR #22. Its approved candidate is
`759e2542b61dcdcbbde6a0094f65534cb870c445`. See
[`ADR-0005`](docs/architecture/ADR-0005-clause05-deterministic-layer.md).
The governed Clause 05 runtime workflow was pending at the Phase 04 checkpoint.

At the 8 December 2026 checkpoint, Phases 01–04 were approved and Phase 05
implementation was pending. Phase 05 now implements governed applicability
under the approved design, including
[ADR-0006](docs/architecture/ADR-0006-governed-applicability.md).

## Clause 05 — Leadership governed assessment

Start with the [Clause 05 understanding guide](docs/understanding/toolkit_release_0_2_clause05_understanding.md).

ISO/IEC 42001:2023 defines requirements for an Artificial Intelligence
Management System (AIMS). Clause 05 addresses leadership and accountability:

| Subclause | Assessment focus | Questions |
|---|---|---:|
| 5.1 Leadership and commitment | Strategy, integration with business operations, resources and continual improvement | 6 |
| 5.2 AI policy | Documented policy, objectives, commitments and communication | 8 |
| 5.3 Roles, responsibilities and authorities | Assigned authority for AIMS conformance and performance reporting to top management | 7 |

The deterministic Clause 05 provider contains 21 mandatory questions,
46 mappings and 15 source artifacts. The
[leadership register](../05_Leadership/5_Leadership_Clause_Register.xlsx)
and [Section 5 evidence templates](../Evidence_Repository/Section_5/) provide
manual toolkit material.

### Toolkit Release 0.2: phases 01–07

| Phase | Function | Implementation record |
|---|---|---|
| 01 — Baseline and governance alignment | Protect Clause 04 compatibility; align governance and source-artifact inventory. | [Changelog](CHANGELOG.md) |
| 02 — Clause-neutral contracts | Define closed v2 records for assessment planning, evidence, human acceptance, requirements, findings and reports. | [Controlled vocabulary](docs/implementation/toolkit_release_0_2_phase_2_controlled_vocabulary.md) |
| 03 — Shared governed kernel | Validate evidence integrity/lifecycle and linked acceptance; derive deterministic requirements, findings and report states. | [Shared kernel](docs/implementation/toolkit_release_0_2_phase_3_shared_kernel.md) |
| 04 — Deterministic assessment layer | Apply explicit ALL_OF, ANY_OF and conditional evidence rules and aggregate Clause 05 requirements. | [Deterministic layer](docs/implementation/toolkit_release_0_2_phase_4_clause05_deterministic.md) |
| 05 — Governed assessment workflow | Orchestrate independent authorization, applicability, evidence review, acceptance, finding disposition and controlled publication. | [Phase 05 closure](docs/implementation/toolkit_release_0_2_phase_5_closure.md) |
| 06 — Portfolio scenarios and validation | Replay two Clause 05 scenarios using synthetic records from one common source and verify their reproducible results. | [Phase 06 validation](docs/implementation/toolkit_release_0_2_phase_6_validation.md) |
| 07 — Understanding and closure | Explain the Clause 05 assessment and record the owner's release decision, evidence, and open exception. | [Release 0.2 closure record](docs/implementation/toolkit_release_0_2_closure.md) |

### Governed workflow (high level)

```mermaid
flowchart TD
    A[Approved plan and provider] --> B[Authorization and applicability]
    B --> C[Evidence mapping and integrity]
    C --> D[Human review and question-specific acceptance]
    D --> E[Deterministic assessment and requirement aggregation]
    E --> F[Findings and human disposition]
    F --> G[DRAFT report and immutable trace]
    G --> H{14 finalization gates pass?}
    H -->|No| I[Blocked / DRAFT]
    H -->|Yes| J[Controlled local publication]
    J --> K{Verified readback and receipt?}
    K -->|No| I
    K -->|Yes| L[FINAL - workflow completion only]
```

The reusable workflow (`agentic_assessment/generic_workflow/`) separates operation
permission from independently supplied human authorization, binds current
record revisions and trace, and recognizes authoritative FINAL only after
verified readback. The Clause 05 provider is under
`agentic_assessment/clause05/` and a two-question synthetic provider has
demonstrated reuse of the same workflow engine. The frozen Clause 04 engine
and its scoring authority remain unchanged.

### Phase 05 acceptance and verification

- Implementation merged via [PR #25](https://github.com/wholidi/Urielle-ISO42001-AIMS-Toolkit/pull/25)
  on 23 December 2026.
- Owner accepted and closed Phase 05 on 27 December 2026. Independent review:
  none recorded.
- 735 local Windows regression tests passed (pytest 8.4.2), preserving all
  402 original test identities and 40 legacy DENY probe outcomes.
- [Windows GitHub Actions validation](https://github.com/wholidi/Urielle-ISO42001-AIMS-Toolkit/actions/runs/51347719053)
  succeeded on Python 3.11, 3.12 and 3.13 after CI was aligned with the verified
  Windows local publication mechanism.
- Controlled demonstration cases covered completed Clause 05 FINAL, blocked
  Clause 05 DRAFT, and a synthetic provider FINAL.

These are historical verification results, not new regression results for this
README update. Historical S0-F04 and S2 legacy-append FAIL dispositions remain
recorded. Authority is limited to CONTROLLED_DEMONSTRATION: production trust
deployment, durable cross-process authorization consumption and cross-platform
publication are not established. A FINAL report means workflow completion
(WORKFLOW_STATE_ONLY), not conformity, certification or independent audit assurance.

### 2026-12-28 Phase 06 acceptance

The owner accepted Phase 06 on 2026-12-28. Independent review: none recorded.
Phase 07 and overall Toolkit Release 0.2 approval remain outstanding.
See the [Phase 06 validation record](docs/implementation/toolkit_release_0_2_phase_6_validation.md).

Python package version remains `0.4.0`; the roadmap release label and package
version are separate. See the [Phase 05 approved design](docs/implementation/toolkit_release_0_2_phase_5_approved_design.md)
and [closure record](docs/implementation/toolkit_release_0_2_phase_5_closure.md).

### 2026-12-28 Phase 07 acceptance and release decision

The owner accepted Phase 07 on 2026-12-28. Independent review: none recorded.
M0 and overall Toolkit Release 0.2 were approved with a recorded exception
by the owner on 2026-12-28. Approval takes effect on merge with GitHub Actions
green on Python 3.11, 3.12 and 3.13.
See the [Release 0.2 closure record](docs/implementation/toolkit_release_0_2_closure.md).

## Clause 06 — Planning pack

The Clause 06 JSON pack in `agentic_assessment/packs/clause06/` provides 58
questions and 81 evidence mappings. The
[two synthetic scenarios](scenarios/clause06/README.md) exercise the governed
workflow and have [checked-in results](reports/portfolio/clause06/README.md).
The owner has yet to pin the pack or compare its requirement statements with
ISO/IEC 42001. FINAL means workflow completion only.

The [planning register](../06_Planning/6_Planning_Clause_Register.xlsx)
and [Section 5 evidence templates](../Evidence_Repository/Section_5/) provide
manual toolkit material. See the [statement-to-question traceability table](../requirements/clause06_traceability.md).

## Requirements

- Python 3.11 or newer
- `pip`
- Windows local filesystem for verified Phase 05 publication; cross-platform publication is not established.

## Clean-clone installation

From the repository root:

```bash
python -m venv .venv
```

Activate the environment.

Windows Git Bash:

```bash
source .venv/Scripts/activate
```

Linux or macOS:

```bash
source .venv/bin/activate
```

Install the executable MVP and its test dependencies:

```bash
python -m pip install --upgrade pip
python -m pip install -e "./MVP_1[dev]"
```

## Validation

The recorded local regression on 7 December 2026 passed 402 tests with Python
3.12.0. GitHub Actions run `37914097029` succeeded on Python 3.11, 3.12, and
3.13. These are prior validation records, not new results from this
documentation reconciliation.

Run the complete test suite from the repository root on Windows:

```bash
python -m pytest MVP_1/tests
```

Run the governed Clause 04 acceptance demonstration:

```bash
python -m scripts.run_agentic_clause04_demo
```

A fresh run produces DRAFT with four pending findings. The tracked FINAL report
is historical and dates to 2026-08-26. Evidence integrity was added on
2026-09-09 in `5fe8aa0`. The demo supplies no evidence manifest or reviews, so
its references cannot establish accepted evidence. Running the demo rewrites
the tracked execution-event log and acceptance summary and creates a DRAFT
report under `MVP_1/reports/evidence/agentic_clause04/`. Use a scratch copy
to preserve those tracked files in your checkout.

## Portfolio scenarios

Phases 3.2 and 4 provide three persistent Clause 04 demonstrations:

| Scenario | Evidence state | Human disposition | Report |
|---|---|---|---|
| `SCN-01-COMPLETE` | Integrity verified and human accepted | No findings require disposition | `FINAL` |
| `SCN-02-INCOMPLETE` | Missing, file-present, and unable to establish | Two findings remain pending | `DRAFT` |
| `SCN-03-REVIEWED` | Content reviewed and rejected | Finding reviews are separately resolved | `FINAL` |

Run all scenarios from the repository root in PowerShell:

```powershell
.\.venv\Scripts\python.exe -m scripts.run_clause04_portfolio_scenarios
```

The scenario definitions are stored in `MVP_1/scenarios/clause04/`. Generated
portfolio artifacts are stored in
`MVP_1/reports/portfolio/clause04/<scenario-id>/`. Each scenario persists its
input, evidence integrity records, evidence decisions, findings, human-review records, execution events,
acceptance summary, and governed Markdown report.

Scenario timestamps are fixed test metadata. Production components retain UTC
wall-clock timestamps unless a clock is explicitly supplied. This makes the
portfolio artifacts byte-for-byte reproducible without changing normal runtime
behavior or Clause 04 scoring.

## Design boundaries

- The frozen deterministic Clause 04 engine remains the readiness-scoring
  authority.
- The agentic workflow does not recalculate readiness.
- Invalid workflow and human-review inputs fail closed.
- Human dispositions are externally supplied and are never invented.
- No LLM or external model participates in the governed acceptance path.
- A reference, present file, or matching hash cannot by itself establish content sufficiency.
- A Clause 05 `FINAL` report requires eligible assessment records, authorized
  dispositions, all finalization gates and verified publication. A Clause 04
  `FINAL` report requires no generated finding to remain pending. Neither is a
  certification or conformity decision.
