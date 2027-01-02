# Clause 06 synthetic portfolio scenarios

All records in both scenarios are synthetic and come from a single source.
They do not show independent human authority. The scenarios use
CONTROLLED_DEMONSTRATION. FINAL means workflow completion only. The owner
has yet to compare the requirement statements with ISO/IEC 42001.

Both scenarios explicitly record approval of the assessment plan. Each
table row describes the decisions for that question. Accept and Reject
include an explicit content review. Review only has no acceptance decision.
An omitted artifact is absent from the manifest. A pending finding has no
disposition. Per-mapping rationales are in `decisions.json`.

From `MVP_1`, rebuild the request and authority files with
`python -m scripts.author_clause06_portfolio_scenarios`. Run both scenarios
with `python -m scripts.run_clause06_portfolio_scenarios --output-root <directory>`.

| Question | SCN-C06-01-COMPLETE | SCN-C06-02-INCOMPLETE |
| --- | --- | --- |
| Q-C06-6.1.1-001 | Accept S5-17 / SUPPORTED | Accept S5-17 / SUPPORTED |
| Q-C06-6.1.1-002 | Accept S5-17 / SUPPORTED | Accept S5-17 / SUPPORTED |
| Q-C06-6.1.1-003 | Accept S5-16, S5-17 / SUPPORTED | Accept S5-16, S5-17 / SUPPORTED |
| Q-C06-6.1.1-004 | Accept S5-17 / SUPPORTED | Accept S5-17 / SUPPORTED |
| Q-C06-6.1.1-005 | Accept S5-10, S5-17 / SUPPORTED | Accept S5-10, S5-17 / SUPPORTED |
| Q-C06-6.1.1-006 | Accept S5-17 / SUPPORTED | Accept S5-17 / SUPPORTED |
| Q-C06-6.1.1-007 | Accept S5-18 / SUPPORTED | Accept S5-18 / SUPPORTED |
| Q-C06-6.1.1-008 | Accept S5-02, S5-17 / SUPPORTED | Accept S5-02, S5-17 / SUPPORTED |
| Q-C06-6.1.1-009 | Accept S5-17 / SUPPORTED | Accept S5-17 / SUPPORTED |
| Q-C06-6.1.1-010 | Accept S5-17 / SUPPORTED | Accept S5-17 / SUPPORTED |
| Q-C06-6.1.2-001 | Accept S5-18, S5-19 / SUPPORTED | Accept S5-18 / Omitted S5-19 / Finding pending / UNRESOLVED |
| Q-C06-6.1.2-002 | Accept S5-18, S5-19 / SUPPORTED | Accept S5-18 / Omitted S5-19 / Finding pending / UNRESOLVED |
| Q-C06-6.1.2-003 | Accept S5-02, S5-18 / SUPPORTED | Accept S5-02, S5-18 / SUPPORTED |
| Q-C06-6.1.2-004 | Accept S5-02, S5-18 / SUPPORTED | Accept S5-02, S5-18 / SUPPORTED |
| Q-C06-6.1.2-005 | Accept S5-02, S5-19 / SUPPORTED | Accept S5-02 / Omitted S5-19 / Finding pending / UNRESOLVED |
| Q-C06-6.1.2-006 | Accept S5-18 / SUPPORTED | Accept S5-18 / SUPPORTED |
| Q-C06-6.1.2-007 | Accept S5-18 / SUPPORTED | Accept S5-18 / SUPPORTED |
| Q-C06-6.1.2-008 | Accept S5-02, S5-18 / SUPPORTED | Accept S5-02, S5-18 / SUPPORTED |
| Q-C06-6.1.2-009 | Accept S5-02, S5-18 / SUPPORTED | Accept S5-02, S5-18 / SUPPORTED |
| Q-C06-6.1.2-010 | Accept S5-02, S5-18 / SUPPORTED | Accept S5-02, S5-18 / SUPPORTED |
| Q-C06-6.1.3-001 | Accept S5-20 / SUPPORTED | Accept S5-20 / SUPPORTED |
| Q-C06-6.1.3-002 | Accept S5-02, S5-22 / SUPPORTED | Accept S5-02, S5-22 / SUPPORTED |
| Q-C06-6.1.3-003 | Accept S5-21, S5-22 / SUPPORTED | Accept S5-21, S5-22 / SUPPORTED |
| Q-C06-6.1.3-004 | Accept S5-21 / SUPPORTED | Accept S5-21 / SUPPORTED |
| Q-C06-6.1.3-005 | Accept S5-21 / SUPPORTED | Accept S5-21 / SUPPORTED |
| Q-C06-6.1.3-006 | Reject S5-21 / Finding accepted / UNSUPPORTED | Reject S5-21 / Finding accepted / UNSUPPORTED |
| Q-C06-6.1.3-007 | Accept S5-22 / SUPPORTED | Accept S5-22 / SUPPORTED |
| Q-C06-6.1.3-008 | Accept S5-11, S5-22 / SUPPORTED | Accept S5-11, S5-22 / SUPPORTED |
| Q-C06-6.1.3-009 | Accept S5-20, S5-21 / SUPPORTED | Accept S5-20, S5-21 / SUPPORTED |
| Q-C06-6.1.3-010 | Accept S5-11, S5-22 / SUPPORTED | Accept S5-11 / Review only S5-22 / Finding pending / UNRESOLVED |
| Q-C06-6.1.3-011 | Accept S5-21, S5-22 / SUPPORTED | Accept S5-21, S5-22 / SUPPORTED |
| Q-C06-6.1.3-012 | Accept S5-20, S5-21 / SUPPORTED | Accept S5-20, S5-21 / SUPPORTED |
| Q-C06-6.1.4-001 | Accept S5-23 / SUPPORTED | Accept S5-23 / SUPPORTED |
| Q-C06-6.1.4-002 | Accept S5-24 / SUPPORTED | Accept S5-24 / SUPPORTED |
| Q-C06-6.1.4-003 | Accept S5-24 / SUPPORTED | Accept S5-24 / SUPPORTED |
| Q-C06-6.1.4-004 | Accept S5-24 / SUPPORTED | Accept S5-24 / SUPPORTED |
| Q-C06-6.1.4-005 | Accept S5-24 / SUPPORTED | Accept S5-24 / SUPPORTED |
| Q-C06-6.1.4-006 | Accept S5-19, S5-24 / SUPPORTED | Accept S5-24 / Omitted S5-19 / Finding pending / UNRESOLVED |
| Q-C06-6.1.4-007 | Accept S5-24 / SUPPORTED | Accept S5-24 / SUPPORTED |
| Q-C06-6.1.4-008 | Applicability APPLICABLE / Accept S5-24 / SUPPORTED | Applicability NOT_APPLICABLE / No decision S5-24 / NOT_APPLICABLE |
| Q-C06-6.1.4-009 | Accept S5-24 / SUPPORTED | Accept S5-24 / SUPPORTED |
| Q-C06-6.1.4-010 | Accept S5-24 / SUPPORTED | Accept S5-24 / SUPPORTED |
| Q-C06-6.1.4-011 | Accept S5-24 / SUPPORTED | Accept S5-24 / SUPPORTED |
| Q-C06-6.2-001 | Accept S5-25 / SUPPORTED | Accept S5-25 / SUPPORTED |
| Q-C06-6.2-002 | Accept S5-11, S5-25 / SUPPORTED | Accept S5-11, S5-25 / SUPPORTED |
| Q-C06-6.2-003 | Accept S5-25 / SUPPORTED | Review only S5-25 / Finding pending / UNRESOLVED |
| Q-C06-6.2-004 | Accept S5-11, S5-25 / SUPPORTED | Accept S5-11, S5-25 / SUPPORTED |
| Q-C06-6.2-005 | Accept S5-25 / SUPPORTED | Accept S5-25 / SUPPORTED |
| Q-C06-6.2-006 | Accept S5-25 / SUPPORTED | Accept S5-25 / SUPPORTED |
| Q-C06-6.2-007 | Accept S5-25 / SUPPORTED | Accept S5-25 / SUPPORTED |
| Q-C06-6.2-008 | Accept S5-25 / SUPPORTED | Accept S5-25 / SUPPORTED |
| Q-C06-6.2-009 | Accept S5-05, S5-25 / SUPPORTED | Accept S5-05, S5-25 / SUPPORTED |
| Q-C06-6.2-010 | Accept S5-25 / SUPPORTED | Accept S5-25 / SUPPORTED |
| Q-C06-6.2-011 | Accept S5-25 / SUPPORTED | Accept S5-25 / SUPPORTED |
| Q-C06-6.2-012 | Accept S5-25 / SUPPORTED | Accept S5-25 / SUPPORTED |
| Q-C06-6.2-013 | Accept S5-25 / SUPPORTED | Accept S5-25 / SUPPORTED |
| Q-C06-6.2-014 | Accept S5-25 / SUPPORTED | Accept S5-25 / SUPPORTED |
| Q-C06-6.3-001 | Accept S5-26, S5-27 / SUPPORTED | Accept S5-26, S5-27 / SUPPORTED |
