"""Run both synthetic Clause 06 portfolio scenarios."""

import argparse
from pathlib import Path

from agentic_assessment.clause06_portfolio_scenarios import SCENARIO_IDS, run_scenario
from agentic_assessment.generic_workflow.canonicalization import WorkflowError
from agentic_assessment.shared_kernel.validation import SharedKernelError
from scripts.run_clause05_portfolio_scenarios import verify_summary as verify_portfolio_summary


PORTFOLIO_ROOT = Path(__file__).resolve().parents[1] / "reports" / "portfolio" / "clause06"
DEFAULT_OUTPUT_ROOT = PORTFOLIO_ROOT / "_runs"


def verify_summary(scenario_id, result):
    verify_portfolio_summary(scenario_id, result, portfolio_root=PORTFOLIO_ROOT)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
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
