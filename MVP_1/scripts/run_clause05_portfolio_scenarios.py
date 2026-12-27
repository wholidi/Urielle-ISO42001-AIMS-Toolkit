"""Run both synthetic Clause 05 portfolio scenarios."""

import argparse
from pathlib import Path

from agentic_assessment.clause05_portfolio_scenarios import SCENARIO_IDS, run_scenario
from agentic_assessment.generic_workflow.canonicalization import WorkflowError
from agentic_assessment.shared_kernel.validation import SharedKernelError


DEFAULT_OUTPUT_ROOT = Path(__file__).resolve().parents[1] / "reports" / "portfolio" / "clause05" / "_runs"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT,
                        help="controlled local directory for runtime outputs (default: %(default)s)")
    args = parser.parse_args()
    try:
        args.output_root.mkdir(parents=True, exist_ok=True)
        for scenario_id in SCENARIO_IDS:
            result = run_scenario(scenario_id, output_root=args.output_root)
            print(f"{scenario_id} {result.state} / {result.report['report_state']['status']}")
    except (WorkflowError, SharedKernelError, OSError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
