"""Controlled Windows local publication and independently verified recognition."""

from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
import os
import re
import stat
import tempfile

from agentic_assessment.shared_kernel.validation import require_contract

from .authority_intake import _is_digest, _is_id, _validate_time
from .canonicalization import WorkflowError, canonical_bytes, parse_json
from .finalization import closed, framed_digest, prefix_digest, require, validate_candidate_trace, validate_records
from .records import companion_revision, projection_digest, raw_digest, verify_identities
from .validation import FINAL

STAGED = "STAGED"
INSTALLED_UNVERIFIED = "INSTALLED_UNVERIFIED"
VERIFIED_COMMITTED = "VERIFIED_COMMITTED"
CONFLICT = "CONFLICT"

_COMPONENT = "generic_workflow.publication"
_ARTIFACTS = frozenset({
    "trace-prefix.json", "workflow-trace.json", "records.json", "execution-events.json",
    "finalization-record.json", "report.json",
})
_SCOPE = {"assessment_id", "execution_revision_id", "approved_plan_revision_id"}
_DESTINATION = {"schema_version", "destination_id", "assessment_id", "approved_plan_revision_id",
                "run_id", "resolved_root", "relative_directory"}
_MANIFEST = _SCOPE | {
    "schema_version", "finalization_record_id", "finalization_record_digest", "trace_prefix_digest",
    "record_set_digest", "destination_binding_revision_id", "artifact_inventory", "manifest_digest",
}
_RECEIPT = _SCOPE | {
    "schema_version", "finalization_record_id", "destination_binding_revision_id", "manifest_digest",
    "observed_manifest_sha256", "verified_artifacts", "verification_status", "verified_at", "receipt_digest",
}
_NAME = re.compile(r"[A-Za-z0-9_.-]{1,120}")
_REPARSE = stat.FILE_ATTRIBUTE_REPARSE_POINT


class PublicationError(WorkflowError):
    def __init__(self, status, code):
        super().__init__(code)
        self.status = status


def _path_parts(value):
    require(type(value) is str and value and len(value) <= 480, "unsafe_relative_path")
    parts = value.split("/")
    for part in parts:
        require(bool(_NAME.fullmatch(part)) and part not in {".", ".."} and not part.endswith(".")
                and not PureWindowsPath(part).is_reserved(), "unsafe_relative_path")
    return parts


def _check_path(path, *, directory):
    facts = path.lstat()
    require(not stat.S_ISLNK(facts.st_mode) and not getattr(facts, "st_file_attributes", 0) & _REPARSE,
            "unsafe_link_or_reparse_point")
    if directory:
        require(stat.S_ISDIR(facts.st_mode), "unsafe_output_directory")
    else:
        require(stat.S_ISREG(facts.st_mode) and facts.st_nlink == 1, "unsafe_output_file")


def _check_directories(path):
    for component in reversed((path, *path.parents)):
        _check_path(component, directory=True)


@dataclass(frozen=True)
class Destination:
    """Trusted destination bytes and independently supplied immutable pin."""

    binding_bytes: bytes
    expected_revision_id: str

    def verify(self, *, assessment_id, approved_plan_revision_id, run_id):
        payload = parse_json(self.binding_bytes)
        closed(payload, _DESTINATION)
        require(payload["schema_version"] == "1.0.0" and _is_id(payload["destination_id"])
                and all(_is_id(payload[key]) for key in ("assessment_id", "approved_plan_revision_id", "run_id")),
                "invalid_destination_binding")
        digest = framed_digest("OUTPUT_DESTINATION_BINDING", payload)
        require(self.expected_revision_id == "REV-" + digest, "untrusted_destination_binding")
        require((payload["assessment_id"], payload["approved_plan_revision_id"], payload["run_id"]) ==
                (assessment_id, approved_plan_revision_id, run_id), "destination_scope_mismatch")
        require(type(payload["resolved_root"]) is str, "invalid_destination_root")
        root = Path(payload["resolved_root"])
        require(root.is_absolute() and not str(root).startswith(("//", "\\\\"))
                and not any(part in {".", ".."} for part in root.parts), "invalid_destination_root")
        _check_directories(root)
        require(str(root.resolve(strict=True)) == payload["resolved_root"], "destination_root_not_resolved")
        path = root.joinpath(*_path_parts(payload["relative_directory"]))
        _check_directories(path.parent)
        require(path.parent.resolve(strict=True).is_relative_to(root), "destination_escape")
        return payload, digest, path


def require_permission(gateway, action):
    require(gateway.policy_identity[0] == "S56", "s56_profile_required")
    result = gateway.check_operation(component_id=_COMPONENT, resource="ASSESSMENT_OUTPUT", action=action)
    require(result.permitted, result.reason)


def manifest_digest(manifest):
    closed(manifest, _MANIFEST)
    require(manifest["schema_version"] == "1.0.0" and
            all(_is_id(manifest[key]) for key in _SCOPE | {"finalization_record_id", "destination_binding_revision_id"})
            and all(_is_digest(manifest[key]) for key in
                    ("finalization_record_digest", "record_set_digest", "trace_prefix_digest")), "invalid_manifest_binding")
    rows = manifest["artifact_inventory"]
    require(type(rows) is list, "invalid_artifact_inventory")
    names = []
    for row in rows:
        closed(row, {"relative_path", "size_bytes", "sha256"})
        _path_parts(row["relative_path"])
        require(type(row["size_bytes"]) is int and row["size_bytes"] >= 0 and _is_digest(row["sha256"]),
                "invalid_artifact_inventory")
        names.append(row["relative_path"])
    require(set(names) == _ARTIFACTS and len(names) == len({name.casefold() for name in names})
            and names == sorted(names), "invalid_artifact_membership")
    return framed_digest("PUBLICATION_MANIFEST", {k: v for k,v in manifest.items() if k != "manifest_digest"})


def receipt_digest(receipt):
    closed(receipt, _RECEIPT)
    require(receipt["schema_version"] == "1.0.0"
            and receipt["verification_status"] == VERIFIED_COMMITTED
            and all(_is_id(receipt[key]) for key in _SCOPE | {"finalization_record_id", "destination_binding_revision_id"})
            and all(_is_digest(receipt[key]) for key in ("manifest_digest", "observed_manifest_sha256")),
            "invalid_receipt_binding")
    _validate_time(receipt["verified_at"])
    rows = receipt["verified_artifacts"]
    require(type(rows) is list, "invalid_receipt_inventory")
    paths = []
    for row in rows:
        closed(row, {"relative_path", "expected_size_bytes", "observed_size_bytes",
                     "expected_sha256", "observed_sha256"})
        require(all(type(row[key]) is int and row[key] >= 0
                    for key in ("expected_size_bytes", "observed_size_bytes"))
                and row["expected_size_bytes"] == row["observed_size_bytes"]
                and _is_digest(row["expected_sha256"]) and row["expected_sha256"] == row["observed_sha256"],
                "receipt_observation_mismatch")
        _path_parts(row["relative_path"])
        paths.append(row["relative_path"])
    require(set(paths) == _ARTIFACTS and len(paths) == len({path.casefold() for path in paths})
            and paths == sorted(paths), "invalid_receipt_membership")
    return framed_digest("PUBLICATION_RECEIPT", {key: value for key,value in receipt.items() if key != "receipt_digest"})


def _scope_matches(binding, records):
    return all(binding[key] == record[key] for record in records for key in _SCOPE)


def _validate_report(value, records, prefix):
    closed(value, {"report_state", "requirements", "atomic", "findings"})
    report = require_contract("report_state", value["report_state"])
    require(report["assessment_id"] == prefix["assessment_id"] and report["status"] == "FINAL"
            and not report["pending_finding_ids"] and not report["unresolved_requirement_assessment_ids"],
            "invalid_proposed_final_report")
    from .applicability import aggregate_outcomes
    grouped = {}
    atomic = [item["record"] for item in records["records"]
              if item["identity"]["record_type"] == "REQUIREMENT_ASSESSMENT"]
    findings = [item["record"] for item in records["records"] if item["identity"]["record_type"] == "FINDING"]
    require(value["atomic"] == atomic and value["findings"] == findings
            and all(row["disposition"] != "PENDING" for row in findings), "report_inventory_mismatch")
    for summary in prefix["requirement_summaries"]:
        ref = summary["requirement_ref"]
        selected = [item for item in records["records"] if item["identity"]["record_type"] == "REQUIREMENT_ASSESSMENT"
                    and item["record"]["requirement_ref"] == ref]
        question_ids = summary["expected_question_ids"]
        require({row["record"]["question_id"] for row in selected} == set(question_ids)
                and sorted(row["identity"]["record_revision_id"] for row in selected)
                == sorted(summary["assessment_revision_ids"]), "trace_atomic_coverage_mismatch")
        grouped[ref] = aggregate_outcomes(question_ids, [row["record"] for row in selected])
        require(grouped[ref] == summary["outcome"], "trace_aggregate_mismatch")
    require(value["requirements"] == grouped, "report_requirement_mismatch")


def _verify_bundle(artifacts, manifest, destination):
    require(set(artifacts) == _ARTIFACTS and manifest_digest(manifest) == manifest["manifest_digest"],
            "manifest_identity_mismatch")
    for row in manifest["artifact_inventory"]:
        data = artifacts[row["relative_path"]]
        require(type(data) is bytes and len(data) == row["size_bytes"] and raw_digest(data) == row["sha256"],
                "artifact_byte_mismatch")
    parsed = {name: parse_json(data) for name,data in artifacts.items()}
    require(all(canonical_bytes(value) == artifacts[name] for name,value in parsed.items()), "noncanonical_artifact")
    prefix, trace, records, final = (parsed[name] for name in (
        "trace-prefix.json", "workflow-trace.json", "records.json", "finalization-record.json",
    ))
    require(_scope_matches(manifest, (prefix, trace, records, final)), "publication_scope_mismatch")
    verify_identities(FINAL, final)
    require(final["eligibility"] == "ELIGIBLE" and
            manifest["finalization_record_id"] == final["finalization_record_id"]
            and manifest["finalization_record_digest"] == projection_digest("DP10", final, record_type="FINALIZATION_RECORD"),
            "invalid_publication_finalization")
    validate_candidate_trace(prefix, trace)
    require(trace["entries"][-2]["result_digest"] == manifest["finalization_record_digest"]
            and trace["entries"][-2]["subject_revision_id"] ==
            companion_revision("FINALIZATION_RECORD", final), "trace_finalization_mismatch")
    payload, destination_digest, output = destination.verify(
        assessment_id=manifest["assessment_id"], approved_plan_revision_id=manifest["approved_plan_revision_id"],
        run_id=prefix["run_id"],
    )
    require(prefix["entries"][-1]["result_digest"] == destination_digest
            and manifest["destination_binding_revision_id"] == destination.expected_revision_id
            and final["gate_results"][-1]["gate_id"] == "FG14"
            and destination.expected_revision_id in final["gate_results"][-1]["basis_revision_ids"],
            "publication_destination_mismatch")
    require(prefix_digest(prefix) == manifest["trace_prefix_digest"] == final["trace_prefix_digest"]
            and validate_records(records, prefix, parsed["execution-events.json"])
            == manifest["record_set_digest"] == final["record_set_digest"], "publication_record_binding_mismatch")
    basis = {item["identity"]["record_revision_id"] for item in records["records"] + records["predecessors"]}
    basis.add(destination.expected_revision_id)
    require(all(gate["basis_revision_ids"] and set(gate["basis_revision_ids"]) <= basis
                for gate in final["gate_results"]), "unresolved_finalization_basis")
    _validate_report(parsed["report.json"], records, prefix)
    report = parsed["report.json"]
    atomic = report["atomic"]
    observed = {
        "mandatory_question_count": sum(len(item["expected_question_ids"]) for item in prefix["requirement_summaries"]),
        "assessed_question_count": len(atomic),
        "applicable_question_count": sum(row["outcome"] in {"SUPPORTED", "UNSUPPORTED"} for row in atomic),
        "not_applicable_question_count": sum(row["outcome"] == "NOT_APPLICABLE" for row in atomic),
        "unresolved_question_count": sum(row["outcome"] == "UNRESOLVED" for row in atomic),
        "unsupported_question_count": sum(row["outcome"] == "UNSUPPORTED" for row in atomic),
        "required_finding_count": len(report["findings"]),
        "disposed_finding_count": sum(row["disposition"] != "PENDING" for row in report["findings"]),
    }
    require(all(final[key] == value for key,value in observed.items()), "finalization_counter_mismatch")
    return output


@dataclass(frozen=True)
class Publication:
    status: str
    directory: Path
    manifest: dict
    receipt: dict


def prepare_bundle(*, artifacts, finalization, destination, gateway):
    """Create and verify the closed manifest before any installation."""
    require_permission(gateway, "PREPARE_PUBLICATION")
    manifest = dict(
        schema_version="1.0.0", **{key: finalization[key] for key in _SCOPE},
        finalization_record_id=finalization["finalization_record_id"],
        finalization_record_digest=projection_digest("DP10", finalization, record_type="FINALIZATION_RECORD"),
        trace_prefix_digest=finalization["trace_prefix_digest"], record_set_digest=finalization["record_set_digest"],
        destination_binding_revision_id=destination.expected_revision_id,
        artifact_inventory=[dict(relative_path=name, size_bytes=len(data), sha256=raw_digest(data))
                            for name,data in sorted(artifacts.items())],
        manifest_digest=None,
    )
    manifest["manifest_digest"] = manifest_digest(manifest)
    _verify_bundle(artifacts, manifest, destination)
    return manifest


def _read(path):
    _check_path(path, directory=False)
    return path.read_bytes()


def _readback(directory, manifest, destination):
    _check_directories(directory)
    require({path.name for path in directory.iterdir()} == _ARTIFACTS | {"manifest.json"}, "installed_inventory_mismatch")
    data = _read(directory / "manifest.json")
    require(data == canonical_bytes(manifest), "installed_manifest_mismatch")
    artifacts = {name: _read(directory / name) for name in _ARTIFACTS}
    _verify_bundle(artifacts, parse_json(data), destination)
    return data, artifacts


def _write(path, content):
    with path.open("xb") as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def _install_without_replace(source, destination):
    # Windows rename fails if the destination exists, including an empty directory.
    require(os.name == "nt", "no_verified_noreplace_install")
    os.rename(source, destination)


def _observation(manifest, data, artifacts, now):
    return dict(
        schema_version="1.0.0", **{key: manifest[key] for key in
           _SCOPE | {"finalization_record_id", "destination_binding_revision_id", "manifest_digest"}},
        observed_manifest_sha256=raw_digest(data),
        verified_artifacts=[dict(relative_path=row["relative_path"], expected_size_bytes=row["size_bytes"],
                                observed_size_bytes=len(artifacts[row["relative_path"]]), expected_sha256=row["sha256"],
                                observed_sha256=raw_digest(artifacts[row["relative_path"]]))
                            for row in manifest["artifact_inventory"]],
        verification_status=VERIFIED_COMMITTED, verified_at=now, receipt_digest=None,
    )


def _valid_receipt(receipt, observation):
    require(receipt_digest(receipt) == receipt["receipt_digest"], "receipt_digest_mismatch")
    require(all(receipt[key] == observation[key] for key in observation if key not in {"verified_at", "receipt_digest"}),
            "receipt_observation_mismatch")


def publish(*, artifacts, manifest, destination, gateway, verified_at):
    """Stage, install without overwrite, reopen and verify before recognizing FINAL."""
    _validate_time(verified_at)
    require_permission(gateway, "PREPARE_PUBLICATION")
    target = _verify_bundle(artifacts, manifest, destination)
    require_permission(gateway, "INSTALL_PUBLICATION")
    if os.path.lexists(target):
        try:
            _readback(target, manifest, destination)
        except (ValueError, OSError) as error:
            raise PublicationError(CONFLICT, "conflicting_destination") from error
    else:
        try:
            stage = Path(tempfile.mkdtemp(prefix=".urielle-stage-", dir=target.parent))
            for name,data in artifacts.items():
                _write(stage / name, data)
            _write(stage / "manifest.json", canonical_bytes(manifest))
            _readback(stage, manifest, destination)
            _check_directories(target.parent)
            _install_without_replace(stage, target)
        except FileExistsError as error:
            raise PublicationError(CONFLICT, "conflicting_destination") from error
        except (ValueError, OSError) as error:
            raise PublicationError(STAGED, "publication_not_installed") from error
    try:
        require_permission(gateway, "VERIFY_PUBLICATION")
        data, committed = _readback(target, manifest, destination)
        observed = _observation(manifest, data, committed, verified_at)
        receipt_path = target.with_name(target.name + ".receipt.json")
        if not os.path.lexists(receipt_path):
            observed["receipt_digest"] = receipt_digest(observed)
            receipt_stage = Path(tempfile.mkdtemp(prefix=".urielle-receipt-", dir=target.parent))
            receipt_temp = receipt_stage / "receipt.json"
            _write(receipt_temp, canonical_bytes(observed))
            _install_without_replace(receipt_temp, receipt_path)
        raw = _read(receipt_path)
        receipt = parse_json(raw)
        require(canonical_bytes(receipt) == raw, "noncanonical_receipt")
        _valid_receipt(receipt, observed)
    except (ValueError, OSError) as error:
        raise PublicationError(INSTALLED_UNVERIFIED, "publication_readback_unverified") from error
    return Publication(VERIFIED_COMMITTED, target, manifest, receipt)
