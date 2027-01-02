"""Run both synthetic Clause 05 portfolio scenarios."""

import argparse
from collections import defaultdict
import json
from pathlib import Path

from agentic_assessment.clause05_portfolio_scenarios import SCENARIO_IDS, run_scenario
from agentic_assessment.generic_workflow.canonicalization import WorkflowError
from agentic_assessment.generic_workflow.workflow import FinalResult
from agentic_assessment.shared_kernel.validation import SharedKernelError


PORTFOLIO_ROOT = Path(__file__).resolve().parents[1] / "reports" / "portfolio" / "clause05"
DEFAULT_OUTPUT_ROOT = PORTFOLIO_ROOT / "_runs"


def summary_bytes(scenario_id: str, result: FinalResult) -> bytes:
    """Project a checked scenario result without destination-bound identities."""
    report = result.report
    state = report["report_state"]
    accepted = defaultdict(list)
    for row in report["acceptances"]:
        if row["decision"] == "ACCEPTED":
            accepted[row["question_id"]].append({
                "source_id": row["evidence_id"].removeprefix("EVD-"),
                "mapping_id": row["mapping_id"],
            })
    summary = {
        "scenario_id": scenario_id,
        "workflow_state": result.state,
        "report_status": state["status"],
        "publication_status": result.publication_status,
        "atomic": {
            row["question_id"]: {
                "outcome": row["outcome"],
                "accepted_mappings": sorted(accepted[row["question_id"]], key=lambda item: item["source_id"]),
            }
            for row in report["atomic"]
        },
        "clause_outcomes": report["requirements"],
        "findings": sorted(
            ({key: row[key] for key in ("finding_id", "question_id", "disposition")} for row in report["findings"]),
            key=lambda row: row["question_id"],
        ),
        "pending_finding_ids": state["pending_finding_ids"],
        "unresolved_requirement_assessment_ids": state["unresolved_requirement_assessment_ids"],
        "gates": [{key: row[key] for key in ("gate_id", "status", "reason_code")} for row in result.gate_results],
        "events": [
            {"event_type": row["event_type"], "subject_id": row.get("subject_id")}
            for row in result.events
        ],
    }
    return (json.dumps(summary, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def verify_summary(scenario_id: str, result: FinalResult, *, portfolio_root: Path = PORTFOLIO_ROOT) -> None:
    expected = (portfolio_root / scenario_id / "summary.json").read_bytes().replace(b"\r\n", b"\n")
    if summary_bytes(scenario_id, result) != expected:
        raise WorkflowError("scenario_summary_mismatch", (scenario_id,))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT,
                        help="controlled local directory for runtime outputs (default: %(default)s)")
    parser.add_argument("--verify-portfolio", action="store_true",
                        help="compare each fresh result against its checked-in summary")
    args = parser.parse_args()
    try:
        args.output_root.mkdir(parents=True, exist_ok=True)
        for scenario_id in SCENARIO_IDS:
            result = run_scenario(scenario_id, output_root=args.output_root)
            if args.verify_portfolio:
                verify_summary(scenario_id, result)
            print(f"{scenario_id} {result.state} / {result.report['report_state']['status']}")
    except (WorkflowError, SharedKernelError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
