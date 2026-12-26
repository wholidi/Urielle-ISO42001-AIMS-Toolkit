"""Enforce the pack-only boundary against the Git base branch."""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ASSESSMENT = "MVP_1/agentic_assessment"
PACK_PATH = f"{ASSESSMENT}/packs/"
PROTECTED = (
    f"{ASSESSMENT}/generic_workflow/",
    "MVP_1/governance/",
    f"{ASSESSMENT}/schemas/",
    f"{ASSESSMENT}/shared_kernel/",
    f"{ASSESSMENT}/clause05/",
    "MVP_1/clause_04_context/",
)


def _changed_paths():
    git = shutil.which("git")
    if git is None:
        pytest.skip("Pack path guard: Git is unavailable.")

    def run(*args):
        return subprocess.run([git, *args], cwd=ROOT, capture_output=True, check=False)

    explicit_ref = os.environ.get("PACK_CHECK_BASE_REF")
    branch = os.environ.get("GITHUB_BASE_REF") or "main"
    refs = (explicit_ref,) if explicit_ref else (f"refs/remotes/origin/{branch}", f"refs/heads/{branch}")
    for ref in refs:
        base = run("rev-parse", "--verify", "--quiet", "--end-of-options", f"{ref}^{{commit}}")
        if base.returncode == 0:
            break
    else:
        pytest.skip(f"Pack path guard: base ref unavailable ({', '.join(refs)}).")

    merge_base = run("merge-base", base.stdout.decode("ascii").strip(), "HEAD")
    if merge_base.returncode != 0:
        pytest.skip(f"Pack path guard: no merge base with {ref}; checkout history may be shallow.")
    ancestor = merge_base.stdout.decode("ascii").strip()
    diff = ("diff", "--name-only", "-z", "--no-renames")
    paths = set()
    # --no-renames exposes both paths when a rename crosses the boundary.
    for args in (
        (*diff, ancestor, "HEAD", "--"),
        (*diff, "--cached", "HEAD", "--"),
        (*diff, "--"),
        ("ls-files", "--others", "--exclude-standard", "-z", "--"),
    ):
        result = run(*args)
        assert result.returncode == 0, result.stderr.decode("utf-8", errors="replace")
        paths.update(os.fsdecode(path) for path in result.stdout.split(b"\0") if path)
    return paths


def _enforce_pack_boundary(paths):
    packs = {path for path in paths if path == PACK_PATH.rstrip("/") or path.startswith(PACK_PATH)}
    protected = {path for path in paths if path.startswith(PROTECTED)}
    assert not (packs and protected), (
        f"Pack-only changes must keep protected paths separate. "
        f"Pack paths: {sorted(packs)}. Protected paths: {sorted(protected)}."
    )


def test_pack_changes_do_not_touch_protected_paths():
    _enforce_pack_boundary(_changed_paths())


@pytest.mark.parametrize("protected", PROTECTED)
def test_pin_change_cannot_include_protected_path(protected):
    with pytest.raises(AssertionError, match="Pack-only changes") as error:
        _enforce_pack_boundary({f"{PACK_PATH}pins.json", f"{protected}file"})
    assert protected in str(error.value)


@pytest.mark.parametrize(("paths", "mixed"), [
    ({f"{PACK_PATH}clause06/questions.json", f"{PROTECTED[0]}provider.py"}, True),
    ({f"{PROTECTED[0]}provider.py", f"{PROTECTED[-1]}workflow.py"}, False),
    ({f"{PACK_PATH}clause06/evidence_map.json", "Evidence_Repository/Section_5/S5-16_File.xlsx"}, False),
    ({f"{ASSESSMENT}/packs_notes.md", f"{PROTECTED[0]}provider.py"}, False),
])
def test_pack_boundary_classification(paths, mixed):
    if mixed:
        with pytest.raises(AssertionError, match="Pack-only changes"):
            _enforce_pack_boundary(paths)
    else:
        _enforce_pack_boundary(paths)
