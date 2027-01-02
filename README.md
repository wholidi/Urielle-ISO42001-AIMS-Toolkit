# Urielle ISO/IEC 42001 AIMS Toolkit

Open-source ISO/IEC 42001:2023 Artificial Intelligence Management System (AIMS) toolkit built using the Urielle-NCAOS governance architecture as a practical implementation and audit-readiness case study.

---

## Overview

Many ISO 42001 resources explain the standard.

This repository focuses on something different:

**How to translate ISO 42001 requirements into auditable governance artifacts.**

The toolkit combines:

- ISO 42001 implementation templates
- Auditor-oriented workbooks
- Evidence mapping
- Governance documentation examples
- Practical implementation guidance
- A governed, executable Clause 04 assessment MVP and Clause 05 assessment workflow

The objective is to help practitioners understand not only **what documents to create**, but also **how an auditor evaluates them**.

---

## Current toolkit coverage

### Clause 4 — Context of the Organization

Included templates:

| Template | Purpose |
|-----------|----------|
| 4.1_Context_Register.xlsx | Internal and external issues affecting the AIMS |
| 4.2_Stakeholder_Register.xlsx | Interested parties and their requirements |
| 4.3_Scope_Statement.xlsx | AIMS boundaries and applicability |
| 4.4_AIMS_Process_Map.xlsx | Key AIMS processes and interactions |

Each workbook contains:

- Plain-English interpretation of ISO requirements
- Audit questions
- Evidence requests
- Evidence mapping guidance
- Improvement recommendations

### Clause 5 — Leadership

ISO/IEC 42001:2023 defines requirements for establishing, implementing,
maintaining and continually improving an Artificial Intelligence Management
System (AIMS). Clause 5 addresses leadership and organizational accountability.

| Requirement | Assessment focus |
|---|---|
| 5.1 Leadership and commitment | Alignment of the AI policy and objectives with strategy, integration into business processes, resources, and continual improvement. |
| 5.2 AI policy | Documented AI policy, objectives, commitments to applicable requirements and continual improvement, and communication. |
| 5.3 Roles, responsibilities and authorities | Assigned and communicated responsibilities for AIMS conformance and reporting AIMS performance to top management. |

- [Leadership register](05_Leadership/5_Leadership_Clause_Register.xlsx)
- [Section 5 evidence templates](Evidence_Repository/Section_5/)
- [Executable Clause 05 workflow and implementation guide](MVP_1/README.md#clause-05--leadership-governed-assessment)
- [Clause 05 understanding guide](MVP_1/docs/understanding/toolkit_release_0_2_clause05_understanding.md)

The governed Clause 05 workflow covers 21 atomic questions, 46 evidence
mappings and 15 source artifacts. The owner accepted Phases 05 and 06.
The owner accepted Phase 07. On 2026-12-28, Toolkit Release 0.2 was
approved with a recorded exception. Approval takes effect on merge with
GitHub Actions green on Python 3.11, 3.12 and 3.13.
See the [Release 0.2 closure record](MVP_1/docs/implementation/toolkit_release_0_2_closure.md).

### Clause 6 — Planning

The Clause 06 pack includes a [planning register](06_Planning/6_Planning_Clause_Register.xlsx),
evidence templates, a question bank, an evidence map, and
[two synthetic scenarios](MVP_1/reports/portfolio/clause06/README.md).
The owner has yet to pin the pack or compare its requirement statements with
ISO/IEC 42001. FINAL means workflow completion only.
See the [Clause 06 pack guide](MVP_1/README.md#clause-06--planning-pack).

---

## Methodology

The toolkit follows an auditor-oriented approach:

```text
Requirement
    ↓
Audit Question
    ↓
Evidence Request
    ↓
Evidence Mapping
    ↓
Assessment
```

The goal is not simply to create documentation.

The goal is to demonstrate evidence that an auditor can verify.

---

## Urielle Evidence Reference Toolkit (ERT)

This toolkit references the Urielle Evidence Reference Toolkit (ERT), a structured evidence architecture used to organize governance artifacts.

### ERT Structure

| Section | Focus Area |
|----------|----------|
| S1 | System Identity & Accountability |
| S2 | Training & Validation |
| S3 | Runtime Monitoring |
| S4 | Incident & Change Management |
| S5 | Governance & Accountability |
| S6 | Transparency & Explainability |

The ERT provides traceability between:

- ISO 42001 requirements
- Audit questions
- Governance controls
- Evidence artifacts

---

## Repository Structure

The repository root includes `04_Context/`, `05_Leadership/`, `06_Planning/`,
`Evidence_Repository/`, and `MVP_1/`. Roadmap directories include `07_Support/`
through `10_Improvement/`, `Annex_A/` through `Annex_D/`, and `Reference/`.

```text
04_Context/
05_Leadership/
06_Planning/
Evidence_Repository/

MVP_1/
├── agentic_assessment/
├── clause_04_context/
├── governance/
├── reports/
│   ├── evidence/
│   └── portfolio/
├── scenarios/
├── scripts/
└── tests/
```

`04_Context/`, `05_Leadership/`, and `06_Planning/` hold the current manual toolkit material.
`MVP_1/` is the separate executable assessment pilot described below.

---

## MVP_1 — Governed Clause 04 and Clause 05 assessments

Alongside the template-based AIMS framework above, `MVP_1/` is a separate, executable pilot showing how a governed agentic assessment workflow can be layered on top of the frozen deterministic ISO/IEC 42001 Clause 04 implementation without replacing its scoring authority.

### Toolkit Release 0.2 — Clause 05 phases 01–07

| Phase | Delivered capability |
|---|---|
| 01 — Baseline and governance alignment | Protect Clause 04 behavior and align governance and artifact inventory. |
| 02 — Clause-neutral contracts | Standardize assessment, evidence acceptance, finding and report records. |
| 03 — Shared governed kernel | Verify linked records and evidence lifecycle; derive deterministic outcomes and findings. |
| 04 — Deterministic Clause 05 assessment | Evaluate 21 questions across 5.1–5.3 with explicit evidence rules and aggregation. |
| 05 — Governed assessment workflow | Orchestrate independently authorized decisions, evidence integrity, traceability, 14 finalization gates and verified publication. |
| 06 — Portfolio scenarios and validation | Replay two Clause 05 scenarios using synthetic records from one common source and verify their reproducible results. |
| 07 — Understanding and closure | Document the Clause 05 assessment and record the owner's release decision and open exception. |

Phase 05 was merged through [PR #25](https://github.com/wholidi/Urielle-ISO42001-AIMS-Toolkit/pull/25)
on 23 December 2026 and accepted and closed by the owner on 27 December 2026.
Independent review: none recorded. The recorded validation includes 735 local
Windows regression passes and successful [Windows CI](https://github.com/wholidi/Urielle-ISO42001-AIMS-Toolkit/actions/runs/51347719053)
on Python 3.11, 3.12 and 3.13.

The workflow is a controlled demonstration. Production trust deployment,
durable cross-process authorization consumption and cross-platform publication
are not established. A FINAL report indicates governed assessment completion,
not conformity or certification. Python package version remains `0.4.0`.

See the [Phase 05 closure record](MVP_1/docs/implementation/toolkit_release_0_2_phase_5_closure.md)
and [MVP_1 README](MVP_1/README.md) for implementation details.

### 2026-12-28 Phase 06 acceptance

The owner accepted Phase 06 on 2026-12-28. Independent review: none recorded.
Phase 07 and overall Toolkit Release 0.2 approval remain outstanding.
See the [Phase 06 validation record](MVP_1/docs/implementation/toolkit_release_0_2_phase_6_validation.md).

### 2026-12-28 Phase 07 acceptance and release decision

The owner accepted Phase 07 on 2026-12-28. Independent review: none recorded.
M0 and overall Toolkit Release 0.2 were approved with a recorded exception
by the owner on 2026-12-28. The
[Release 0.2 closure record](MVP_1/docs/implementation/toolkit_release_0_2_closure.md)
documents the open exception and the merge condition.

### Historical Toolkit Release 0.2 checkpoint (8 December 2026)

Phases 01–04 are approved. Phase 04 was merged through PR #22 after human
approval on 9 October 2026. Its Clause 05 layer has 21 mandatory questions,
46 mappings, and 15 source artifacts. The Clause 04 authoritative engine
remains frozen. Phases 05–07 and overall Release 0.2 approval are outstanding.
Option B, a clause-neutral human applicability decision record, is approved
for design only; implementation remains pending. See
[`ADR-0006`](MVP_1/docs/architecture/ADR-0006-governed-applicability.md).

The design principle is:

> **Deterministic control first, agentic assistance second, human accountability always.**

Phase 3.2 adds three reproducible portfolio scenarios showing a complete
evidence path, an incomplete path that remains draft, and an explicitly
human-reviewed path. See `MVP_1/README.md` for the execution command and
artifact locations.

### Clause 04 end-to-end workflow

```text
SequentialSupervisor
        ↓
Clause04Adapter
        ↓
EvidenceAssessor
        ↓
EvidenceDecision
        ↓
FindingGenerator
        ↓
Human Review
        ↓
ReportGenerator
        ↓
Auditable Clause 04 Report
```

| Phase | Status | Delivers |
|---|---|---|
| Phase 0 | Complete | Frozen deterministic Clause 04 baseline (`clause_04_context/`): rule-based scoring, gap detection, readiness calculation, evidence records, and report generation. |
| Phase 1 | Complete | Schema-validated governed data contracts for assessment plans, evidence decisions, findings, and execution events. |
| Phase 2 | Complete | Deterministic, fail-closed governance enforcement (`governance/`): component registry, default-deny permission matrix, human-approval rules, startup validation, and model-use controls. |
| Phase 3 | **Complete** | Governed runtime orchestration: schema validation, sequential supervisor, Clause 04 adapter, evidence assessment, finding generation, explicit human-review integration, report generation, end-to-end workflow integration, and acceptance evidence generation. |

### Clause 04 Phase 3 validation

Phase 3 has been validated at both regression and end-to-end levels:

- **232 full regression tests passed**
- **9 end-to-end Agentic Clause 04 tests passed**
- **7/7 declared workflow stages completed**
- **16 execution events recorded in the acceptance run**
- Deterministic Clause 04 readiness score preserved at **100.0%**
- **4 governed evidence decisions** generated
- **0 findings** and **0 pending findings** for the validated evidence set
- Final report status: **FINAL**
- No LLM or external model is used in the governed assessment path

The acceptance run demonstrated:

```text
Assessment: CLAUSE04-DEMO-001
Run: RUN-CLAUSE04-DEMO-001
Workflow State: COMPLETED
Report Status: FINAL
Readiness Score: 100.0%
Evidence Decisions: 4
Findings: 0
Pending Findings: 0
```

### Acceptance Evidence

The demo runner can persist human-readable and machine-readable evidence under:

```text
MVP_1/reports/evidence/agentic_clause04/
├── CLAUSE04-DEMO-001_FINAL.md
├── CLAUSE04-DEMO-001_execution_events.json
└── CLAUSE04-DEMO-001_acceptance_summary.json
```

The Markdown report records the assessment outcome. The execution-event JSON preserves the governed workflow trace. The acceptance summary provides a compact machine-readable closure record.

The readiness score remains owned by the frozen deterministic Clause 04 engine. The agentic layer does not recalculate the score, make certification decisions, invent human approval, or give an LLM enforcement authority.

Architecture decisions and phase-by-phase implementation records are documented under `MVP_1/docs/`:

- `docs/architecture/ADR-0001-sequential-supervisor.md`
- `docs/architecture/ADR-0002-deterministic-governance-layer.md`
- `docs/implementation/`
- `MVP_1/CHANGELOG.md` and `MVP_1/VERSION.md`

Clean-clone installation, test, and acceptance-demo commands are documented in
[`MVP_1/README.md`](MVP_1/README.md). Automated validation runs on Python 3.11,
3.12, and 3.13 through GitHub Actions (Windows runners for Phase 05 publication).

---

## Roadmap

### Agentic Assessment MVP

- [x] Governed data contracts
- [x] Deterministic governance enforcement
- [x] Sequential supervisor
- [x] Clause 04 adapter
- [x] Evidence assessor
- [x] Finding generator
- [x] Human-review integration
- [x] Report generator
- [x] End-to-end Clause 04 workflow
- [x] Acceptance evidence generation
- [x] Clause 05 deterministic assessment (Toolkit Release 0.2 Phase 04)
- [x] Governed Clause 05 workflow (Toolkit Release 0.2 Phase 05)
- [x] Clause 05 portfolio scenarios and validation (Toolkit Release 0.2 Phase 06)
- [x] Clause 05 understanding guide and closure record (Toolkit Release 0.2 Phase 07)

### Version 0.1
- Clause 4 Context Toolkit

### Version 0.2
- Clause 5 Leadership
- AI Policy
- Roles & Responsibilities

### Version 0.3
- AI Risk Register
- AI Impact Assessment
- Statement of Applicability

### Version 0.4
- Clause 7 Support
- Resource Register
- Competency Matrix
- Communication Plan

### Version 0.5
- Clause 8 Operation
- AI Lifecycle Management
- Third-Party Governance

### Version 1.0
- Complete ISO/IEC 42001 Readiness Toolkit
- ERT Mapping Matrix
- Auditor Workbook
- Governance Implementation Guide

---

## Intended Audience

This repository is intended for:

- AI Governance Professionals
- ISO 42001 Implementers
- Internal Auditors
- AI Risk Managers
- Responsible AI Teams
- AI Assurance Practitioners
- Consultants supporting AI governance programs

---

## Case Study

The examples in this repository are based on lessons learned while mapping the **Urielle-NCAOS Governance Architecture** to ISO/IEC 42001 requirements.

The purpose of the case study is educational and focuses on demonstrating:

- Governance traceability
- Evidence mapping
- Audit readiness
- Responsible AI practices

No confidential customer information is included.

---

## Contributing

Suggestions, feedback, and improvements are welcome.

If you identify gaps, ambiguities, or opportunities to improve the toolkit, please open an Issue or Pull Request.

---

## Disclaimer

This repository is provided for educational, implementation, and readiness assessment purposes only.

It is not an official interpretation of ISO/IEC 42001 and does not replace:

- The official ISO standard
- Accredited certification body guidance
- Professional legal or regulatory advice

Users should validate all content against their own organizational requirements and applicable regulations.

---

## About Urielle AI

Urielle AI focuses on:

- Responsible AI
- AI Governance
- AI Assurance
- AI Auditability
- ISO/IEC 42001 Readiness

Our vision is to help organizations build trustworthy, transparent, and auditable AI systems.
