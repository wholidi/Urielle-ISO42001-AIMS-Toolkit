# Understanding the Clause 05 assessment

Clause 05 is about how an organization leads and takes responsibility for
its AI management system, or AIMS. The toolkit turns that subject into
specific questions about what leaders decided, how the policy was put into
practice, and who was given authority to act. This guide follows those
questions from the evidence people submit to the outcome the software
records. The two demonstrations use synthetic data from one common source
and describe a fictional organization.

## What Clause 05 asks for

**5.1 Leadership and commitment.** Look for management decisions that connect
the AIMS to the organization's direction and day-to-day work. Examples
include putting an AI risk check into a release process, making staff or
time available, communicating what people should do, and following up on
problems. A plan or a statement of support is useful context. Records of
decisions and action show what leaders actually did.

**5.2 AI policy.** Look for a policy suited to the organization, with clear
commitments and a basis for setting objectives. The toolkit also asks about
formal approval, communication, review, and application of that policy in
work. It checks whether the policy was made available externally if that
condition applies. A copy of a policy can show what it says. Different
evidence may be needed to show who approved it or how people used it.

**5.3 Roles, responsibilities, and authorities.** Look for clear assignments
of work and decision-making authority. Consider who oversees the AIMS,
who can act, and who reports its performance to top management. A role
register can show the assignment. An account of a completed briefing can
show that reporting took place.

## How the toolkit breaks down the assessment

The Clause 05 [question bank](../../agentic_assessment/clause05/questions.json)
contains 21 required questions. There are six for 5.1, eight for 5.2, and
seven for 5.3. Each asks about one claim. The
[evidence map](../../agentic_assessment/clause05/evidence_map.json) contains
46 links between questions and 15 source artifacts. A source artifact is a
named type of record, such as a policy or meeting minutes. One source can
play different roles for different questions. An acceptance applies to the
question and evidence link it names. The `Q-C05` codes identify toolkit
questions. The `S5` labels identify sources of evidence.

Three rules explain how the toolkit combines evidence for a question.

| Rule | What it means | Example from the question bank and evidence map |
| --- | --- | --- |
| `ALL_OF` | Every required evidence link needs its own acceptance. | For leadership resource allocation (`Q-C05-5.1-004`), the rule requires both the allocation record and corroborating leadership minutes. |
| `ANY_OF` | One accepted alternative can be sufficient. | For integration into ordinary business processes (`Q-C05-5.1-003`), the accepted S5-05 leadership minutes record that release intake now requires an AIMS check. This is one of the alternatives in the map. |
| `CONDITIONAL` | An explicit applicability decision determines whether the evidence requirement is in scope. If it applies, the evidence still needs acceptance for the question. | For external policy availability (`Q-C05-5.2-006`), COMPLETE records that a fictional external policy request channel makes the question applicable. Its accepted S5-09 record shows the policy was retrievable. INCOMPLETE leaves applicability undecided, so the question stays unresolved. |

The software also combines the individual outcomes for each subclause.
An unsupported required question makes its subclause unsupported. If
there are unresolved questions and none is unsupported, the subclause
remains unresolved. With complete coverage and at least one applicable
question, the subclause is supported when all applicable questions are
supported. The report retains the individual outcomes, so a reader can see
any unresolved questions even when the grouped result is already unsupported.

## From a template to usable evidence

A template shows what someone could record. A blank allocation form can
identify fields for resources, dates and decision makers, but it contains
no allocation decision. Filling in a form can produce useful evidence if
the entries document a relevant action. The review still needs to
establish what the entries mean for the particular question.

The software checks submitted files against the assessment's evidence
manifest, which is a list of files and their declared digital fingerprints.
A matching fingerprint establishes that the file bytes match what was
declared. The content review addresses what the record actually says.
Acceptance then determines whether that content can be used to support a
particular claim. A readable file, matching fingerprint, or reference to
another record supplies no acceptance decision on its own.

## Who makes each decision

An authorized person approves the **assessment plan** and its scope.
An authorized person records **applicability** for a conditional question,
with a reason tied to that scope. A **content reviewer** examines the
specific submitted record against the question it addresses. A separate
**evidence acceptor** decides whether that reviewed item can count for the
question. A finding reviewer records a **disposition**, meaning the decision
on how to handle the finding after the assessment has identified it.

The software checks permissions, links decisions to the specific question
or finding, verifies file integrity, applies the evidence rules, and
produces the outcomes and report. It keeps the decision records with the
workflow history and checks whether the report is eligible to be finished.
The supplied scenario decisions are read from the packs. A missing decision
remains missing.

Evidence acceptance and finding disposition answer different questions.
Acceptance asks whether a specific item can establish part of the
assessment claim. Disposition asks what to do with the finding that follows
from the outcome. A reviewer can accept a finding that policy approval was
unsupported, for example. That records a decision on the finding and
preserves the assessment outcome.

## Three worked examples

The following examples use synthetic evidence and fictional decision
records from the same source. The
[scenario decision table](../../scenarios/clause05/README.md) shows which
decisions each pack supplies.

### 5.1 Did leadership allocate resources?

`Q-C05-5.1-004` asks whether there is an established leadership decision
to provide resources for the AIMS. S5-15 is the completed allocation
record. It records a four-hour trial support block and a test environment
for routing escalation review, along with the scope and follow-up. S5-05
is the leadership minutes, which record the support allocation and refer
to the completed record.

Both packs supply a content review and a separate acceptance for each of
these two items on this question. The completed allocation establishes the
decision and the minutes corroborate it. Since the question uses
`ALL_OF`, both acceptances are required. The result is **SUPPORTED** in
both packs. The adversarial test that removes the S5-15 acceptance while
keeping its matching review leaves the question **UNRESOLVED**.

### 5.2 Did top management formally approve the AI policy?

`Q-C05-5.2-003` asks whether formal approval of the policy can be
established. S5-01 supplies the controlled policy text for revision 03.
S5-06 supplies the routing record, which shows the revision was sent for
proposed approval with the formal decision still absent.

Both items have a recorded content review. The decision records accept
S5-01 for identifying the policy and explicitly reject S5-06 as evidence
of formal approval. Under `ALL_OF`, the rejected required item makes the
question **UNSUPPORTED**. Both packs separately accept the resulting
finding because the proposal lacks a recorded approval.

COMPLETE can still be **FINAL**. Every applicable question has a resolved
outcome, the finding has an authorized disposition, the finalization
checks pass, and the software verifies the published bundle by reading it
back. The question stays unsupported. FINAL means workflow completion only.

### 5.3 Did performance reporting actually happen?

`Q-C05-5.3-006` asks whether an AIMS performance briefing took place.
S5-14 is the reporting schedule, which identifies the audience and cadence.
S5-11 is the role register, which identifies who is responsible for
reporting. COMPLETE also provides S5-05 minutes that record delivery of the
January trial performance report to the designated executive and the
follow-up discussed at the briefing.

COMPLETE provides a review and acceptance for each of the three items
on this question. Together they establish the reporting arrangement,
assigned reporter, and completed briefing. All three are required, and
the outcome is **SUPPORTED**. INCOMPLETE also accepts the schedule and role
register for this question. Its version of the minutes mentions reporting
at a later meeting and provides no completed briefing. It supplies no
review or acceptance of those minutes for this question. The result is
**UNRESOLVED**, and the report remains DRAFT.

## Reading the outcomes and report states

| State | How to read it |
| --- | --- |
| **SUPPORTED** | The question's rule is satisfied by accepted evidence for that claim and scope. |
| **UNSUPPORTED** | The recorded decisions establish that the question's evidence rule was not met. A required item explicitly rejected under `ALL_OF` is one example. |
| **UNRESOLVED** | A decision, required item, or applicability determination is still missing or insufficient to settle the question. |
| **NOT_APPLICABLE** | A valid, explicit human decision records that the condition for a question falls outside the assessment scope. The question stays visible and supplies no evidence credit. |
| **DRAFT** | An assembled report is still provisional. Unresolved questions and pending findings can prevent finalization. |
| **FINAL** | The report passed the workflow's finalization checks and publication was verified. FINAL means workflow completion only. |

Read each of these labels within its assessment scope and alongside the
underlying evidence and decisions. Their reach is limited to the claims
evaluated and the progress of that workflow. Judgments about the organization
as a whole require separate work.

## Run the demonstrations on Windows

Start in the repository root with Python and the dependencies described in
the [MVP installation instructions](../../README.md#clean-clone-installation).
Use PowerShell and a fresh local temporary output directory. If the name
below is already in use, choose another unused name.

```powershell
$scenarioOutput = Join-Path $env:TEMP "urielle-clause05-understanding"
Push-Location MVP_1
try {
    python -m scripts.run_clause05_portfolio_scenarios --output-root "$scenarioOutput" --verify-portfolio
} finally {
    Pop-Location
}
```

The runner executes both packs and compares the resulting summaries with
the copies in the repository. Expect these two lines.

```text
SCN-C05-01-COMPLETE COMPLETED / FINAL
SCN-C05-02-INCOMPLETE BLOCKED / DRAFT
```

COMPLETE writes a published bundle and a receipt. INCOMPLETE writes DRAFT
diagnostics and has three unresolved questions. The policy-content evidence
has a review without acceptance, the external availability question lacks an
applicability decision, and actual performance reporting is unestablished.
The [portfolio results](../../reports/portfolio/clause05/README.md) describe
the files and how the comparison works. The `--verify-portfolio` option
requires a repository checkout because the comparison summaries are absent
from the wheel. With an installed wheel, supply an explicit `--output-root`
and omit the comparison option.

## Limitations and the evidence inventory

The evidence, request records, and authority records in the demonstrations
are synthetic and come from one common source. They show only the
`CONTROLLED_DEMONSTRATION` mode, in which the software exercises the
checks against fictional data. They do not demonstrate independent human
authority. Independent review of Phase 06 was recorded as none. Verified
publication works on Windows only.

The [baseline evidence inventory](../baseline/toolkit_release_0_2_clause05_inventory.md)
records a mismatch between the Clause 05 register and the repository
templates for S5-02 through S5-05.

| Identifier | Description in the register | Template in the repository |
| --- | --- | --- |
| S5-02 | AIMS objectives register | AI risk register |
| S5-03 | Management-review minutes | Impact assessment and data protection impact assessment |
| S5-04 | Resource-approval record | Third-party model risk assessment |
| S5-05 | Leadership-communication record | Internal-audit review record with management-review material |

The synthetic packs use S5-02 for a release review, S5-03 for a service
risk decision, and S5-04 for a change record. The repository templates
for those identifiers are an AI risk register, an impact assessment
(DPIA), and a third-party model risk assessment, respectively. Both
scenarios accept the S5-05 leadership minutes for the two questions that
use these records, so their `ANY_OF` outcomes can be supported by S5-05
alone. The scenario record-type mismatch remains a limitation for
correction in a later release.

A real submission should use the record type named by the identifier.
Review its contents and use the configured evidence link for the specific
claim. The discrepancy in the source inventory remains recorded.
