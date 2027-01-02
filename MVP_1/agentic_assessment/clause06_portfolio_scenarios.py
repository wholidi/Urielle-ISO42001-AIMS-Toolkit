"""Replay authored Clause 06 decisions through the governed workflow."""

import re
from pathlib import Path

from agentic_assessment.clause05_portfolio_scenarios import replay_scenario
from agentic_assessment.generic_workflow.canonicalization import parse_json
from agentic_assessment.generic_workflow.json_pack_provider import JsonPackProvider
from agentic_assessment.generic_workflow.json_pack_validation import JsonPackRules
from agentic_assessment.generic_workflow.workflow import FinalResult


PACK_ROOT = Path(__file__).resolve().parent / "packs" / "clause06"
SCENARIO_ROOT = Path(__file__).resolve().parents[1] / "scenarios" / "clause06"
SCENARIO_IDS = ("SCN-C06-01-COMPLETE", "SCN-C06-02-INCOMPLETE")
PROVIDER_DIGEST = "41f110f99b6041124f88f5f6985b94e87c7b3148ed6eaa7bf994a8d6408946ca"
POLICY_DIGEST = "c2bd9022c23087d3406e4b0aa01a433cce370fb97e997e5b11458ff092fed954"
RULES = JsonPackRules(
    clause="6",
    requirement_patterns={
        ref: rf"{re.escape(ref)}(?:\.[0-9]+)*(?:/[A-Z0-9._-]+)?"
        for ref in ("6.1.1", "6.1.2", "6.1.3", "6.1.4", "6.2", "6.3")
    },
    question_prefix="Q-C06",
    question_id_pattern=r"Q-C06-6(?:\.[0-9]+)+-[0-9]{3}",
    mapping_prefix="C06MAP",
    mapping_id_pattern=r"C06MAP-6(?:\.[0-9]+)+-[0-9]{3}-[A-Z]",
    artifact_id_pattern=r"S[1-6]-[0-9]{2}",
)


def load_provider():
    return JsonPackProvider(PACK_ROOT, provider_id="CLAUSE06", revision="PACK-1", rules=RULES)


def configured_mappings():
    rows = parse_json((PACK_ROOT / "evidence_map.json").read_bytes())["mappings"]
    return {row["mapping_id"]: (row["question_id"], f"EVD-{row['evidence_id']}") for row in rows}


def run_scenario(scenario_id: str, *, output_root: Path, scenario_root: Path = SCENARIO_ROOT) -> FinalResult:
    """Check the declared result of one known scenario."""
    return replay_scenario(
        scenario_id, scenario_ids=SCENARIO_IDS, output_root=output_root, scenario_root=scenario_root,
        load_provider=load_provider, load_configured_mappings=configured_mappings,
        provider_digest=PROVIDER_DIGEST, policy_digest=POLICY_DIGEST,
    )
