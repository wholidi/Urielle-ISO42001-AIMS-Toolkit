# Clause 05 portfolio results

These summaries are generated from the two [synthetic scenario packs](../../../scenarios/clause05/README.md).
They use CONTROLLED_DEMONSTRATION. FINAL means workflow completion only.

From the repository root on Windows, with MVP_1 installed in editable mode,
run both packs and compare their results with the checked-in summaries.

```powershell
$scenarioOutput = Join-Path $env:TEMP "urielle-phase06-clause05"
python -m scripts.run_clause05_portfolio_scenarios --output-root "$scenarioOutput" --verify-portfolio
```

`--verify-portfolio` requires a repository checkout because the summaries are
absent from the wheel. Run an installed package with an explicit `--output-root`.

The summaries include atomic outcomes and accepted source and mapping IDs,
clause outcomes, findings and their dispositions, pending and unresolved
record IDs, finalization gates, and ordered event types and subjects.
The projection omits absolute paths and destination-bound revisions and
digests so it can be compared across output roots.

The runtime root holds COMPLETE's sealed bundle, receipt and postcommit
trace, and INCOMPLETE's DRAFT diagnostics. When no output root is supplied,
the runner uses the ignored `_runs/` directory beside this README.
For byte-for-byte replay, preserve the runtime files outside a dedicated
scratch root, recreate that root at the same absolute path, and run again.
Compare the named artifacts, receipt, traces and diagnostics. An exact
retry at the installed target verifies the existing bundle by readback.
