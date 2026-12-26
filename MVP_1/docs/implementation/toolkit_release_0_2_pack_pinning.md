# JSON pack pinning

New packs live in `MVP_1/agentic_assessment/packs/clauseNN/` and contain `questions.json` and `evidence_map.json`. Clause 05 uses the legacy `MVP_1/agentic_assessment/clause05/` location. The owner maintains `MVP_1/agentic_assessment/packs/pins.json` outside the pack directories. The trusted caller supplies approved `JsonPackRules` from its own registration configuration.

## Compute and review the digest

From the toolkit Python environment, run the digest report with the approved directory, provider ID, revision, and rules.

```python
from dataclasses import asdict
from pprint import pprint

from agentic_assessment.generic_workflow.json_pack_provider import report_pack_digests

pprint(asdict(report_pack_digests(
    pack_dir, provider_id=provider_id, revision=revision, rules=approved_rules,
)))
```

The report includes the question bank, configuration, coverage, and descriptor digests. Review both JSON files, their evidence references, and the registration parameters. Recompute the report independently from the reviewed files and record its full `descriptor_digest`.

## Record the pin and build the registry

The owner adds or replaces the pack's entry in `pins.json`. The JSON object is keyed by directory name, such as `clause06` or `clause05`. Each entry has exactly three strings, `provider_id`, `revision`, and `descriptor_digest`. The digest is 64 lowercase hexadecimal characters.

At startup, the trusted caller reads the owner-controlled file, resolves each key to its approved directory and validation rules, and constructs the provider registry. Here `approved_packs` is caller-owned configuration mapping pack keys to their approved directories and rules.

```python
from agentic_assessment.generic_workflow.json_pack_provider import JsonPackProvider
from agentic_assessment.generic_workflow.provider import ProviderRegistry

registrations = []
for key, pin in pins.items():
    pack_dir, rules = approved_packs[key]
    provider = JsonPackProvider(
        pack_dir, provider_id=pin["provider_id"], revision=pin["revision"], rules=rules,
    )
    registrations.append((provider, pin["descriptor_digest"]))
registry = ProviderRegistry(registrations)
```

Pass that registry to the governed workflow. Unknown pack keys, duplicate provider IDs, and digest mismatches prevent registration. Packs without owner pins can pass content checks and stay out of the registry.

## Change an approved revision

When pack content changes, choose a new provider revision and repeat the review and independent computation. The owner records the new revision and digest together. Load a fresh provider and registry, then bind a new approved assessment plan to the new revision. Existing plans retain their original revision and digest bindings. A stale pin fails registration against changed content.

Run `python -m pytest MVP_1/tests/test_pack_ci.py MVP_1/tests/test_pack_protected_paths.py -q -rs` before review. The path guard needs the base branch and enough local Git history to resolve its merge base. Set `PACK_CHECK_BASE_REF` to override the pull request base branch or the local default of `main`.
