# MVP_1 — Governed Agentic Clause 04 Assessment

`MVP_1` is the executable part of the Urielle ISO/IEC 42001 AIMS Toolkit. It
combines a frozen deterministic Clause 04 readiness engine with governed
orchestration, evidence decisions, finding generation, explicit human review,
and auditable report generation.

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

As of 8 December 2026, Phases 01–04 are approved; Phases 05–07 and overall
Toolkit Release 0.2 approval remain outstanding. Option B, a clause-neutral
human applicability decision record, is approved for design only. Its
implementation is pending; see
[`ADR-0006`](docs/architecture/ADR-0006-governed-applicability.md). The Python
package remains at `0.4.0`.

## 2026-12-27 Phase 05 acceptance

The owner accepted and closed Toolkit Release 0.2 Phase 05, which added the
governed Clause 05 workflow.
Independent review: none recorded.
Phases 06 and 07 and overall Toolkit Release 0.2 approval remain outstanding.
See the
[Phase 05 closure record](docs/implementation/toolkit_release_0_2_phase_5_closure.md).

## Requirements

- Python 3.11 or newer
- `pip`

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

Run the complete test suite from the repository root:

```bash
python -m pytest MVP_1/tests
```

Run the governed Clause 04 acceptance demonstration:

```bash
python -m scripts.run_agentic_clause04_demo
```

The demonstration writes its report, execution-event log, and acceptance
summary to `MVP_1/reports/evidence/agentic_clause04/`.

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
- A `FINAL` report means no generated finding remains pending; it is not a
  certification or conformity decision.
