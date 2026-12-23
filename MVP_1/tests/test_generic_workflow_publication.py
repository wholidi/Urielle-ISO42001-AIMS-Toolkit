"""NCS-02 manifest/receipt known answers and controlled recovery."""

from dataclasses import replace
from pathlib import Path

import pytest

from agentic_assessment.generic_workflow import publication
from agentic_assessment.generic_workflow.canonicalization import WorkflowError, canonical_bytes, parse_json
from agentic_assessment.generic_workflow.finalization import framed_digest
from agentic_assessment.generic_workflow.publication import Destination, manifest_digest, receipt_digest
from test_generic_workflow_execution import ASSESSMENT, NOW, START
from test_generic_workflow_finalization import D, SCOPE, final_demo

NAMES = [
    "execution-events.json", "finalization-record.json", "records.json",
    "report.json", "trace-prefix.json", "workflow-trace.json",
]


def test_independent_literal_manifest_and_receipt_vectors():
    common = dict(schema_version="1.0.0", **SCOPE, finalization_record_id="FIN-001",
                  destination_binding_revision_id="REV-" + D)
    manifest = dict(**common, finalization_record_digest=D, trace_prefix_digest=D, record_set_digest=D,
                    artifact_inventory=[dict(relative_path=name, size_bytes=1, sha256=D) for name in NAMES],
                    manifest_digest=None)
    digest = manifest_digest(manifest)
    assert digest == "17f9f488886bd250f8920d00e721b64e74f3b0ac883fd5e3bbdf844ef0057bfa"
    receipt = dict(**common, manifest_digest=digest, observed_manifest_sha256=D, verified_at=START,
                   verification_status="VERIFIED_COMMITTED", receipt_digest=None,
                   verified_artifacts=[dict(relative_path=name, expected_size_bytes=1, observed_size_bytes=1,
                                            expected_sha256=D, observed_sha256=D) for name in NAMES])
    assert receipt_digest(receipt) == "65cd65c81371bad2899c1d78faf22f03498fdc9fce800784a8608aee9e07be79"
    receipt["verified_artifacts"][0]["observed_sha256"] = "b" * 64
    with pytest.raises(WorkflowError, match="receipt_observation_mismatch"):
        receipt_digest(receipt)
    manifest["artifact_inventory"][0]["relative_path"] = "REPORT.json"
    with pytest.raises(WorkflowError, match="invalid_artifact_membership"):
        manifest_digest(manifest)


@pytest.mark.parametrize("path", ["../escape", "/absolute", "C:/absolute", "case:stream",
                                  "safe/NUL.txt", r"nested\\escape", "ending."])
def test_independently_pinned_unsafe_destinations_fail(tmp_path, path):
    demo, _, destination = final_demo(tmp_path)
    contents = dict(parse_json(destination.binding_bytes), relative_directory=path)
    pinned = Destination(canonical_bytes(contents), "REV-" + framed_digest("OUTPUT_DESTINATION_BINDING", contents))
    with pytest.raises(WorkflowError, match="unsafe_relative_path"):
        pinned.verify(assessment_id=ASSESSMENT, approved_plan_revision_id=demo.scope.plan_revision_id,
                      run_id=demo.req.run_id)


def test_destination_must_be_independently_pinned_and_scoped(tmp_path):
    demo, _, destination = final_demo(tmp_path)
    with pytest.raises(WorkflowError, match="untrusted_destination_binding"):
        replace(destination, expected_revision_id="REV-" + D).verify(
            assessment_id=ASSESSMENT, approved_plan_revision_id=demo.scope.plan_revision_id, run_id=demo.req.run_id,
        )
    with pytest.raises(WorkflowError, match="destination_scope_mismatch"):
        destination.verify(assessment_id=ASSESSMENT, approved_plan_revision_id=demo.scope.plan_revision_id,
                           run_id="OTHER")


def test_interrupted_install_and_exact_fresh_retry(tmp_path, monkeypatch):
    demo, engine, _ = final_demo(tmp_path)
    demo.evidence(demo.provider.spec.questions)
    runner = engine()
    def fail_install(source, destination):
        raise OSError("controlled interruption before installed rename")

    with monkeypatch.context() as patch:
        patch.setattr(publication, "_install_without_replace", fail_install)
        result = runner.run(demo.req, now=NOW)
        assert result.publication_status == "STAGED"
        assert result.report["report_state"]["status"] == "DRAFT"
    assert not (tmp_path / "revision-one").exists()

    original = publication._readback
    target = tmp_path / "revision-one"
    def fail_reopen(directory, manifest, destination):
        if directory == target:
            raise OSError("controlled interruption after installation")
        return original(directory, manifest, destination)

    with monkeypatch.context() as patch:
        patch.setattr(publication, "_readback", fail_reopen)
        result = runner.run(demo.req, now=NOW)
    assert result.publication_status == "INSTALLED_UNVERIFIED" and result.receipt is None
    assert result.report["report_state"]["status"] == "DRAFT"
    assert not any(row["event_type"] == "OUTPUT_COMMITTED" for row in result.trace["entries"])
    saved = {file.name: file.read_bytes() for file in target.iterdir()}
    assert not (tmp_path / "revision-one.receipt.json").exists()

    retry = runner.run(demo.req, now=NOW)
    assert retry.publication_status == "VERIFIED_COMMITTED"
    assert retry.report["report_state"]["status"] == "FINAL"
    assert {file.name: file.read_bytes() for file in target.iterdir()} == saved


@pytest.mark.parametrize("item,status", [
    ("report.json", "CONFLICT"), ("manifest.json", "CONFLICT"), ("receipt", "INSTALLED_UNVERIFIED"),
])
def test_tampered_manifest_artifact_and_receipt_fail_closed(tmp_path, item, status):
    demo, engine, _ = final_demo(tmp_path)
    demo.evidence(demo.provider.spec.questions)
    runner = engine()
    assert runner.run(demo.req, now=NOW).publication_status == "VERIFIED_COMMITTED"
    target = tmp_path / "revision-one"
    file = tmp_path / "revision-one.receipt.json" if item == "receipt" else target / item
    original = file.read_bytes()
    tampered = original + b" "
    file.write_bytes(tampered)
    retry = runner.run(demo.req, now=NOW)
    assert retry.publication_status == status and retry.receipt is None
    assert retry.report["report_state"]["status"] == "DRAFT"
    assert file.read_bytes() == tampered


def test_conflicting_output_preserved_and_later_revision_separate(tmp_path):
    occupied = tmp_path / "revision-one"
    occupied.mkdir()
    prior = occupied / "keep.txt"
    prior.write_bytes(b"previous output")
    demo, engine, _ = final_demo(tmp_path)
    demo.evidence(demo.provider.spec.questions)
    assert engine().run(demo.req, now=NOW).publication_status == "CONFLICT"
    assert list(occupied.iterdir()) == [prior] and prior.read_bytes() == b"previous output"
    alternate, engine, _ = final_demo(tmp_path, output="revision-two")
    alternate.evidence(alternate.provider.spec.questions)
    assert engine().run(alternate.req, now=NOW).publication_status == "VERIFIED_COMMITTED"
    assert prior.read_bytes() == b"previous output"
