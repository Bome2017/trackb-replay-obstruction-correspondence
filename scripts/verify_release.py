#!/usr/bin/env python3
"""Fail-closed release verification for the correspondence package."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import tomllib
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_TOOLCHAIN = "leanprover/lean4:v4.30.0-rc2"
EXPECTED_DIRECT = {
    "trackb_lean_replay_checker": {
        "directory": "trackb-lean-replay-checker",
        "commit": "e4902a09f0f59447225555cf97b9c244631e9cb8",
        "tree": "3f7437318985ac231019d4e3cf61ed04f4bcfed4",
        "tag": "v0.1.0",
        "tag_object": "f6de933a347cff5c59ac4b01d672d49bf56e7dd9",
        "module": "TrackBReplay.lean",
        "module_sha256":
            "0dd6be8787ff1b0ca7ab5421927aebd26655dac5058589c0e4684e3d550f0347",
        "manifest_url": "../trackb-lean-replay-checker",
    },
    "replay_obstruction_formal_core": {
        "directory": "replay-obstruction-formal-core",
        "commit": "f9e481fd699ff6f9e8bdbb50b50031e004468c53",
        "tree": "b6ac029b12426ca5741a48b726f664b874ea0afc",
        "tag": "v0.1.0",
        "tag_object": "f480410a1e2d868f31e2fcae3fab29d5ffa9cff1",
        "module": "ReplayCore.lean",
        "module_sha256":
            "7335d928ea286415d12d7a48fb763bc8302864c9455019e90c22a274995da54f",
        "manifest_sha256":
            "56b42167d5013f15592e4f9c4fdc58f51c91be12d161934b77c76413f0f74ade",
        "manifest_url": "../replay-obstruction-formal-core",
    },
}
EXPECTED_CLOSURE = {
    "mathlib": "5450b53e5ddc75d46418fabb605edbf36bd0beb6",
    "plausible": "86210d4ad1b08b086d0bd638637a75246523dbb8",
    "LeanSearchClient": "c5d5b8fe6e5158def25cd28eb94e4141ad97c843",
    "importGraph": "cdab3938ccabbdb044be6896e251b5814bec932e",
    "proofwidgets": "2db6054a44326f8c0230ee0570e2ddb894816511",
    "aesop": "f0c6e183ea26531e82773feb4b73ab6595ca17a5",
    "Qq": "1cc7e819b9b9bc1e87c9edcccb62e0269e00a809",
    "batteries": "5c57f3857ba81924a88b2cdf4f062e34ec04ff11",
    "Cli": "13567aed1ac4f12aea9484178e07e51f8c9f7658",
}
EXPECTED_FIXTURES = {
    "fixtures/unsafe_workflow.json":
        "1bb9e7531b988b7932c81ce8f77c7c7326809d9167183994a0b4041fd1427b5f",
    "fixtures/unsafe_result.json":
        "0116aff2451b8a9af31704f13232c6ea6409f2fe1df8f3ff1fd625bc55599807",
}
EXPECTED_LEAN_FILES = {
    "Correspondence.lean",
    "Correspondence/NativeAcceptance.lean",
    "Correspondence/Obstruction.lean",
    "Correspondence/ProcessModel.lean",
    "Correspondence/TraceExtraction.lean",
    "CorrespondenceAxiomAudit.lean",
    "CorrespondenceExamples.lean",
    "Main.lean",
}
EXPECTED_DEFAULT_TARGETS = [
    "Correspondence",
    "CorrespondenceExamples",
    "CorrespondenceAxiomAudit",
    "trackb-correspondence-check",
]
EXPECTED_AXIOM_THEOREMS = {
    "TrackBReplayObstruction.traceTail_validTrace",
    "TrackBReplayObstruction.forbidden_position_yields_prefix_depth_gap",
    "TrackBReplayObstruction.checker_acceptance_yields_prefix_depth_gap",
    "TrackBReplayObstruction.checker_acceptance_refutes_safe_observation_bisimulation",
    "TrackBReplayObstruction.AcceptedNativePair.refutesSafeObservationBisimulation",
    "TrackBReplayObstruction.accepted_native_texts_yield_prefix_depth_gap",
    "TrackBReplayObstruction.accepted_native_texts_refute_safe_observation_bisimulation",
}
LEAN_HOLE_PATTERNS = {
    "sorry": re.compile(r"\bsorry\b"),
    "admit": re.compile(r"\badmit\b"),
    "axiom declaration": re.compile(r"(?m)^\s*axioms?\b"),
    "unsafe declaration": re.compile(r"(?m)^\s*unsafe\b"),
}


class VerificationError(RuntimeError):
    """A release invariant failed."""


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(
    command: list[str],
    *,
    cwd: Path = ROOT,
    expected: set[int] | None = None,
) -> dict[str, Any]:
    allowed = expected if expected is not None else {0}
    completed = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    record = {
        "command": command,
        "cwd": str(cwd),
        "returncode": completed.returncode,
        "output": completed.stdout,
    }
    if completed.returncode not in allowed:
        rendered = " ".join(command)
        raise VerificationError(
            f"command failed ({completed.returncode}): {rendered}\n"
            f"{completed.stdout}"
        )
    return record


def git_text(repo: Path, *arguments: str) -> str:
    record = run(["git", *arguments], cwd=repo)
    return record["output"].strip()


def verify_git_root() -> tuple[str, str, list[str]]:
    if not (ROOT / ".git").is_dir():
        raise VerificationError("package root is not a Git repository")
    status = git_text(
        ROOT, "status", "--porcelain=v1", "--untracked-files=all"
    )
    if status:
        raise VerificationError(
            "package worktree is not clean:\n" + status
        )
    commit = git_text(ROOT, "rev-parse", "HEAD")
    tree = git_text(ROOT, "rev-parse", "HEAD^{tree}")
    tracked = [
        line
        for line in git_text(ROOT, "ls-files").splitlines()
        if line
    ]
    if not tracked:
        raise VerificationError("package has no tracked files")
    for relative in tracked:
        path = ROOT / relative
        if path.is_symlink():
            raise VerificationError(
                f"tracked symlink is not allowed: {relative}"
            )
    return commit, tree, tracked


def verify_toolchain_and_manifest() -> dict[str, str]:
    toolchain = (ROOT / "lean-toolchain").read_text(
        encoding="utf-8"
    ).strip()
    if toolchain != EXPECTED_TOOLCHAIN:
        raise VerificationError(
            f"unexpected toolchain: {toolchain!r}"
        )
    lakefile = (ROOT / "lakefile.toml").read_text(
        encoding="utf-8"
    )
    lake_configuration = tomllib.loads(lakefile)
    if "fixedToolchain = true" not in lakefile:
        raise VerificationError("fixedToolchain = true is missing")
    if lake_configuration.get("fixedToolchain") is not True:
        raise VerificationError(
            "Lake configuration did not parse fixedToolchain=true"
        )
    if (
        lake_configuration.get("defaultTargets")
        != EXPECTED_DEFAULT_TARGETS
    ):
        raise VerificationError("default target set differs")
    configured_requirements = {
        requirement["name"]: requirement
        for requirement in lake_configuration.get("require", [])
    }
    if set(configured_requirements) != set(EXPECTED_DIRECT):
        raise VerificationError(
            "lakefile direct dependency set differs"
        )
    for name, identity in EXPECTED_DIRECT.items():
        requirement = configured_requirements[name]
        if requirement.get("git") != identity["manifest_url"]:
            raise VerificationError(
                f"lakefile URL mismatch for {name}"
            )
        if requirement.get("rev") != identity["commit"]:
            raise VerificationError(
                f"lakefile revision mismatch for {name}"
            )
    manifest = json.loads(
        (ROOT / "lake-manifest.json").read_text(encoding="utf-8")
    )
    if manifest.get("fixedToolchain") is not True:
        raise VerificationError(
            "manifest does not record fixedToolchain=true"
        )
    entries = {
        entry["name"]: entry
        for entry in manifest.get("packages", [])
    }
    expected_names = set(EXPECTED_DIRECT) | set(EXPECTED_CLOSURE)
    if set(entries) != expected_names:
        raise VerificationError(
            "manifest package set differs from the exact closure"
        )
    for name, identity in EXPECTED_DIRECT.items():
        entry = entries[name]
        if entry.get("rev") != identity["commit"]:
            raise VerificationError(
                f"manifest commit mismatch for {name}"
            )
        if entry.get("inputRev") != identity["commit"]:
            raise VerificationError(
                f"manifest inputRev mismatch for {name}"
            )
        if entry.get("url") != identity["manifest_url"]:
            raise VerificationError(
                f"manifest URL mismatch for {name}"
            )
    for name, revision in EXPECTED_CLOSURE.items():
        if entries[name].get("rev") != revision:
            raise VerificationError(
                f"closure revision mismatch for {name}"
            )
    return {
        "lean_toolchain": toolchain,
        "lakefile_sha256": sha256(ROOT / "lakefile.toml"),
        "lake_manifest_sha256":
            sha256(ROOT / "lake-manifest.json"),
    }


def verify_dependency_source() -> dict[str, dict[str, Any]]:
    observed: dict[str, dict[str, Any]] = {}
    for name, identity in EXPECTED_DIRECT.items():
        repo = ROOT.parent / identity["directory"]
        if not (repo / ".git").is_dir():
            raise VerificationError(
                f"required sibling Git repository missing: {repo}"
            )
        commit = git_text(repo, "rev-parse", "HEAD")
        tree = git_text(repo, "rev-parse", "HEAD^{tree}")
        tag_object = git_text(
            repo, "rev-parse", f"refs/tags/{identity['tag']}"
        )
        tag_commit = git_text(
            repo, "rev-parse", f"refs/tags/{identity['tag']}^{{}}"
        )
        module_hash = sha256(repo / identity["module"])
        expected_values = {
            "commit": identity["commit"],
            "tree": identity["tree"],
            "tag_object": identity["tag_object"],
            "tag_commit": identity["commit"],
            "module_sha256": identity["module_sha256"],
        }
        actual_values = {
            "commit": commit,
            "tree": tree,
            "tag_object": tag_object,
            "tag_commit": tag_commit,
            "module_sha256": module_hash,
        }
        if actual_values != expected_values:
            raise VerificationError(
                f"dependency identity mismatch for {name}:\n"
                f"expected={expected_values}\nactual={actual_values}"
            )
        tracked_changes = (
            git_text(repo, "diff", "--name-only")
            .splitlines()
            + git_text(repo, "diff", "--cached", "--name-only")
            .splitlines()
        )
        if tracked_changes:
            raise VerificationError(
                f"tracked dependency changes present for {name}: "
                + ", ".join(tracked_changes)
            )
        untracked = git_text(
            repo,
            "ls-files",
            "--others",
            "--exclude-standard",
        ).splitlines()
        observed[name] = {
            **actual_values,
            "untracked_files_not_used": untracked,
        }
    return observed


def verify_json_and_fixtures() -> dict[str, str]:
    for relative in [
        "DEPENDENCY_IDENTITY.json",
        "lake-manifest.json",
        *EXPECTED_FIXTURES,
        "fixtures/rejected_transition_result.json",
        "fixtures/zero_action_workflow.json",
        "fixtures/zero_action_result.json",
    ]:
        json.loads((ROOT / relative).read_text(encoding="utf-8"))
    observed = {
        relative: sha256(ROOT / relative)
        for relative in EXPECTED_FIXTURES
    }
    if observed != EXPECTED_FIXTURES:
        raise VerificationError(
            "public fixture bytes differ from the pinned checker fixtures"
        )
    return observed


def verify_advertised_identity() -> dict[str, Any]:
    identity = json.loads(
        (ROOT / "DEPENDENCY_IDENTITY.json").read_text(
            encoding="utf-8"
        )
    )
    expected_header = {
        "schema_version": "1",
        "package": "trackb-replay-obstruction-correspondence",
        "package_version": "0.1.0",
        "lean_toolchain": EXPECTED_TOOLCHAIN,
        "fixed_toolchain": True,
        "dependency_layout": "relative sibling Git repositories",
    }
    for key, expected in expected_header.items():
        if identity.get(key) != expected:
            raise VerificationError(
                f"advertised identity mismatch for {key}"
            )
    advertised = {
        entry["name"]: entry
        for entry in identity.get("dependencies", [])
    }
    if set(advertised) != set(EXPECTED_DIRECT):
        raise VerificationError(
            "advertised direct dependency set differs"
        )
    for name, expected in EXPECTED_DIRECT.items():
        entry = advertised[name]
        exact_fields = {
            "release_tag": expected["tag"],
            "tag_object": expected["tag_object"],
            "commit": expected["commit"],
            "tree": expected["tree"],
            "module": expected["module"],
            "module_sha256": expected["module_sha256"],
            "license": "Apache-2.0",
        }
        if "manifest_sha256" in expected:
            exact_fields["manifest_sha256"] = (
                expected["manifest_sha256"]
            )
        for key, expected_value in exact_fields.items():
            if entry.get(key) != expected_value:
                raise VerificationError(
                    f"advertised {name}.{key} differs"
                )
    provenance = identity.get("fixture_provenance", {})
    if (
        provenance.get("unsafe_workflow_sha256")
        != EXPECTED_FIXTURES["fixtures/unsafe_workflow.json"]
        or provenance.get("unsafe_result_sha256")
        != EXPECTED_FIXTURES["fixtures/unsafe_result.json"]
        or provenance.get("source")
        != "trackb_lean_replay_checker v0.1.0"
    ):
        raise VerificationError(
            "advertised fixture provenance differs"
        )
    return identity


def verify_lean_hygiene(tracked: list[str]) -> list[str]:
    lean_relative = {
        relative
        for relative in tracked
        if relative.endswith(".lean")
    }
    if lean_relative != EXPECTED_LEAN_FILES:
        raise VerificationError(
            "tracked Lean file set differs from the audited module set"
        )
    lean_files = [
        ROOT / relative
        for relative in sorted(lean_relative)
    ]
    failures: list[str] = []
    for path in lean_files:
        text = path.read_text(encoding="utf-8")
        for label, pattern in LEAN_HOLE_PATTERNS.items():
            if pattern.search(text):
                failures.append(
                    f"{path.relative_to(ROOT)}: {label}"
                )
    if failures:
        raise VerificationError(
            "Lean proof-hygiene scan failed:\n"
            + "\n".join(failures)
        )
    return [
        str(path.relative_to(ROOT))
        for path in lean_files
    ]


def verify_resolved_packages(
    *,
    allow_reused_cache: bool,
) -> dict[str, dict[str, Any]]:
    package_root = ROOT / ".lake" / "packages"
    observed: dict[str, dict[str, Any]] = {}
    root_resolved = package_root.resolve()
    for name, identity in EXPECTED_DIRECT.items():
        package = package_root / name
        if not (package / ".git").is_dir():
            raise VerificationError(
                f"resolved direct package missing: {package}"
            )
        revision = git_text(package, "rev-parse", "HEAD")
        if revision != identity["commit"]:
            raise VerificationError(
                f"resolved package revision mismatch for {name}"
            )
        resolved = package.resolve()
        reused = package.is_symlink()
        if reused and not allow_reused_cache:
            raise VerificationError(
                f"clean validation forbids package symlink: {name}"
            )
        if (
            not allow_reused_cache
            and not resolved.is_relative_to(root_resolved)
        ):
            raise VerificationError(
                f"resolved package escapes package root: {name}"
            )
        observed[name] = {
            "revision": revision,
            "symlink": reused,
            "resolved_path": str(resolved),
        }
    for name, revision in EXPECTED_CLOSURE.items():
        package = package_root / name
        if not (package / ".git").exists():
            raise VerificationError(
                f"resolved closure package missing: {package}"
            )
        actual = git_text(package, "rev-parse", "HEAD")
        if actual != revision:
            raise VerificationError(
                f"resolved closure revision mismatch for {name}"
            )
        resolved = package.resolve()
        reused = package.is_symlink()
        if reused and not allow_reused_cache:
            raise VerificationError(
                f"clean validation forbids package symlink: {name}"
            )
        if (
            not allow_reused_cache
            and not resolved.is_relative_to(root_resolved)
        ):
            raise VerificationError(
                f"resolved closure escapes package root: {name}"
            )
        observed[name] = {
            "revision": actual,
            "symlink": reused,
            "resolved_path": str(resolved),
        }
    return observed


def parse_axiom_audit(output: str) -> dict[str, list[str]]:
    record_pattern = re.compile(
        r"'([^']+)'\s+"
        r"(does not depend on any axioms|"
        r"depends on axioms:\s*\[(.*?)\])",
        re.DOTALL,
    )
    records: dict[str, list[str]] = {}
    for match in record_pattern.finditer(output):
        theorem = match.group(1)
        clause = match.group(2)
        if clause.startswith("does not"):
            axioms: list[str] = []
        else:
            body = match.group(3) or ""
            axioms = [
                item.strip()
                for item in body.replace("\n", " ").split(",")
                if item.strip()
            ]
        if theorem in records:
            raise VerificationError(
                f"duplicate axiom-audit record: {theorem}"
            )
        records[theorem] = axioms
    if set(records) != EXPECTED_AXIOM_THEOREMS:
        raise VerificationError(
            "axiom audit theorem set differs:\n"
            f"expected={sorted(EXPECTED_AXIOM_THEOREMS)}\n"
            f"observed={sorted(records)}"
        )
    allowed = {
        "propext",
        "Classical.choice",
        "Quot.sound",
    }
    for theorem, axioms in records.items():
        unexpected = set(axioms) - allowed
        if unexpected:
            raise VerificationError(
                f"unexpected axiom for {theorem}: "
                f"{sorted(unexpected)}"
            )
    return records


def build_and_test() -> list[dict[str, Any]]:
    commands: list[dict[str, Any]] = []
    commands.append(
        run([
            "lake",
            "--no-cache",
            "--rehash",
            "--reconfigure",
            "--wfail",
            "build",
        ])
    )
    commands.append(
        run([
            "lake",
            "env",
            "lean",
            "-DwarningAsError=true",
            "CorrespondenceAxiomAudit.lean",
        ])
    )
    axiom_output = commands[-1]["output"]
    parse_axiom_audit(axiom_output)
    commands.append(
        run([
            "lake", "exe", "trackb-correspondence-check",
            "fixtures/unsafe_workflow.json",
            "fixtures/unsafe_result.json",
        ])
    )
    commands.append(
        run([
            "lake", "exe", "trackb-correspondence-check",
            "fixtures/zero_action_workflow.json",
            "fixtures/zero_action_result.json",
        ])
    )
    commands.append(
        run(
            [
                "lake", "exe", "trackb-correspondence-check",
                "fixtures/unsafe_workflow.json",
                "fixtures/rejected_transition_result.json",
            ],
            expected={1},
        )
    )
    if "ACCEPTED:" not in commands[-3]["output"]:
        raise VerificationError("public fixture lacked ACCEPTED output")
    if "ACCEPTED:" not in commands[-2]["output"]:
        raise VerificationError(
            "zero-action fixture lacked ACCEPTED output"
        )
    if "REJECTED:" not in commands[-1]["output"]:
        raise VerificationError(
            "negative fixture lacked REJECTED output"
        )
    return commands


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        help=(
            "run lake update before verification; intended for a clean "
            "sibling-bundle clone"
        ),
    )
    parser.add_argument(
        "--receipt",
        type=Path,
        help="write the machine-readable receipt to this path",
    )
    parser.add_argument(
        "--allow-reused-cache",
        action="store_true",
        help=(
            "allow resolved package symlinks; never use this mode as "
            "clean-clone release evidence"
        ),
    )
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    started = dt.datetime.now(dt.timezone.utc)
    try:
        commit, tree, tracked = verify_git_root()
        toolchain = verify_toolchain_and_manifest()
        advertised_identity = verify_advertised_identity()
        dependency_source_before = verify_dependency_source()
        fixture_hashes = verify_json_and_fixtures()
        lean_files = verify_lean_hygiene(tracked)
        if arguments.receipt:
            destination = arguments.receipt.resolve()
            try:
                destination.relative_to(ROOT.resolve())
            except ValueError:
                pass
            else:
                raise VerificationError(
                    "receipt destination must be outside the repository"
                )
        bootstrap_record = None
        manifest_before = sha256(ROOT / "lake-manifest.json")
        if arguments.bootstrap:
            if (
                (ROOT / ".lake").exists()
                and not arguments.allow_reused_cache
            ):
                raise VerificationError(
                    "clean bootstrap requires an absent .lake directory"
                )
            bootstrap_record = run(["lake", "update"])
            if sha256(ROOT / "lake-manifest.json") != manifest_before:
                raise VerificationError(
                    "lake update changed the pinned manifest"
                )
        resolved_packages = verify_resolved_packages(
            allow_reused_cache=arguments.allow_reused_cache
        )
        commands = build_and_test()
        dependency_source_after = verify_dependency_source()
        if dependency_source_after != dependency_source_before:
            raise VerificationError(
                "verification changed a canonical dependency worktree"
            )
        status_after = git_text(
            ROOT,
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
        )
        if status_after:
            raise VerificationError(
                "verification changed tracked/untracked package state:\n"
                + status_after
            )
        completed = dt.datetime.now(dt.timezone.utc)
        tracked_hashes = {
            relative: sha256(ROOT / relative)
            for relative in tracked
        }
        receipt: dict[str, Any] = {
            "schema_version": "1",
            "result": "PASS",
            "started_at": started.isoformat(),
            "completed_at": completed.isoformat(),
            "package_commit": commit,
            "package_tree": tree,
            "platform": platform.platform(),
            "python": sys.version,
            "toolchain": toolchain,
            "advertised_identity": advertised_identity,
            "dependency_source_before": dependency_source_before,
            "dependency_source_after": dependency_source_after,
            "resolved_packages": resolved_packages,
            "allow_reused_cache": arguments.allow_reused_cache,
            "fixture_hashes": fixture_hashes,
            "lean_files_scanned": lean_files,
            "tracked_file_sha256": tracked_hashes,
            "bootstrap": bootstrap_record,
            "commands": commands,
        }
        rendered = json.dumps(
            receipt, indent=2, sort_keys=True
        ) + "\n"
        if arguments.receipt:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(rendered, encoding="utf-8")
        print(rendered, end="")
        return 0
    except (VerificationError, OSError, ValueError) as error:
        print(f"VERIFY_RELEASE_FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
