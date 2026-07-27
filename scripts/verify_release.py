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
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
EXPECTED_PACKAGE_URL = (
    "https://github.com/Bome2017/"
    "trackb-replay-obstruction-correspondence.git"
)
EXPECTED_TOOLCHAIN = "leanprover/lean4:v4.30.0-rc2"
EXPECTED_LAKEFILE_SHA256 = (
    "b3aae3b53c0f763322a1ef72c4afbd79f821a0bd99c18cbc5ad5c561c5d3e841"
)
EXPECTED_LAKE_MANIFEST_SHA256 = (
    "129d109cd702825f5620e8024a3407b309b4b00b31d29add0914fbb4f5100aca"
)
EXPECTED_DEPENDENCY_IDENTITY_SHA256 = (
    "399c8da1a13aff49a621c447734553ce5e1b3912bcc5933182d16220742bd34b"
)
EXPECTED_DIRECT = {
    "trackb_lean_replay_checker": {
        "git_url":
            "https://github.com/Bome2017/"
            "trackb-lean-replay-checker.git",
        "commit": "e4902a09f0f59447225555cf97b9c244631e9cb8",
        "tree": "3f7437318985ac231019d4e3cf61ed04f4bcfed4",
        "tag": "v0.1.0",
        "tag_object": "f6de933a347cff5c59ac4b01d672d49bf56e7dd9",
        "module": "TrackBReplay.lean",
        "module_sha256":
            "0dd6be8787ff1b0ca7ab5421927aebd26655dac5058589c0e4684e3d550f0347",
        "manifest_url":
            "https://github.com/Bome2017/"
            "trackb-lean-replay-checker.git",
    },
    "replay_obstruction_formal_core": {
        "git_url":
            "https://github.com/Bome2017/"
            "replay-obstruction-formal-core.git",
        "commit": "f9e481fd699ff6f9e8bdbb50b50031e004468c53",
        "tree": "b6ac029b12426ca5741a48b726f664b874ea0afc",
        "tag": "v0.1.0",
        "tag_object": "f480410a1e2d868f31e2fcae3fab29d5ffa9cff1",
        "module": "ReplayCore.lean",
        "module_sha256":
            "7335d928ea286415d12d7a48fb763bc8302864c9455019e90c22a274995da54f",
        "manifest_sha256":
            "56b42167d5013f15592e4f9c4fdc58f51c91be12d161934b77c76413f0f74ade",
        "manifest_url":
            "https://github.com/Bome2017/"
            "replay-obstruction-formal-core.git",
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
EXPECTED_CLOSURE_URLS = {
    "mathlib": "https://github.com/leanprover-community/mathlib4",
    "plausible": "https://github.com/leanprover-community/plausible",
    "LeanSearchClient":
        "https://github.com/leanprover-community/LeanSearchClient",
    "importGraph":
        "https://github.com/leanprover-community/import-graph",
    "proofwidgets":
        "https://github.com/leanprover-community/ProofWidgets4",
    "aesop": "https://github.com/leanprover-community/aesop",
    "Qq": "https://github.com/leanprover-community/quote4",
    "batteries":
        "https://github.com/leanprover-community/batteries",
    "Cli": "https://github.com/leanprover/lean4-cli",
}
EXPECTED_FIXTURES = {
    "fixtures/rejected_transition_result.json":
        "20597d30e49145bbcca0a8dc50303eaebca1b911ff961a48dadb5d5c77ebfce5",
    "fixtures/unsafe_workflow.json":
        "1bb9e7531b988b7932c81ce8f77c7c7326809d9167183994a0b4041fd1427b5f",
    "fixtures/unsafe_result.json":
        "0116aff2451b8a9af31704f13232c6ea6409f2fe1df8f3ff1fd625bc55599807",
    "fixtures/zero_action_workflow.json":
        "90fd4af5a2b2a92423b283e7e9200adc20f7386ff2a9790622b3c4b733bb86f0",
    "fixtures/zero_action_result.json":
        "be244730e3feef3214853df41b0da37202a91898a83d18229d5af7f5e5cd8d9d",
}
EXPECTED_ACCEPTED_OUTPUT = (
    "ACCEPTED: bounded replay and safe-observation "
    "prefix-depth gap certified\n"
)
EXPECTED_REJECTED_OUTPUT = (
    "REJECTED: decoded pair rejected by TrackBReplay.check\n"
)
EXPECTED_CODE_RECEIPT = {
    "path": "validation/CODE_TREE_VALIDATION_ed20ff4.json",
    "sha256":
        "d0a26cd651aabf872e48ea1fe019672725239e4ca6cbd4cd60a17e6a44b97513",
    "commit": "ed20ff42a0818c11d720eba7a84729cf7278c532",
    "tree": "92e9861ff962cfbbe31372a4cdf13af1eb85fc38",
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


def reject_duplicate_keys(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise VerificationError(
                f"duplicate JSON object key: {key!r}"
            )
        result[key] = value
    return result


def load_json(path: Path) -> Any:
    try:
        return json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=reject_duplicate_keys,
        )
    except json.JSONDecodeError as error:
        raise VerificationError(
            f"invalid JSON in {path.relative_to(ROOT)}: {error}"
        ) from error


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
        env={
            **os.environ,
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_ASKPASS": "/usr/bin/false",
        },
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


def verify_no_git_alternates(repo: Path) -> None:
    for relative in [
        "objects/info/alternates",
        "objects/info/http-alternates",
    ]:
        raw = git_text(repo, "rev-parse", "--git-path", relative)
        path = Path(raw)
        if not path.is_absolute():
            path = repo / path
        if path.exists() and path.read_text(
            encoding="utf-8"
        ).strip():
            raise VerificationError(
                f"Git object alternate is forbidden: {path}"
            )


def verify_git_root() -> tuple[str, str, list[str], str]:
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
    origin = git_text(ROOT, "remote", "get-url", "origin")
    if origin != EXPECTED_PACKAGE_URL:
        raise VerificationError(
            f"unexpected correspondence origin: {origin!r}"
        )
    if git_text(
        ROOT, "rev-parse", "--is-shallow-repository"
    ) != "false":
        raise VerificationError(
            "release validation forbids a shallow correspondence clone"
        )
    verify_no_git_alternates(ROOT)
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
    return commit, tree, tracked, origin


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
    lakefile_hash = sha256(ROOT / "lakefile.toml")
    if lakefile_hash != EXPECTED_LAKEFILE_SHA256:
        raise VerificationError(
            "lakefile bytes differ from the audited configuration"
        )
    if "fixedToolchain = true" not in lakefile:
        raise VerificationError("fixedToolchain = true is missing")
    manifest_path = ROOT / "lake-manifest.json"
    manifest_hash = sha256(manifest_path)
    if manifest_hash != EXPECTED_LAKE_MANIFEST_SHA256:
        raise VerificationError(
            "lake manifest bytes differ from the audited configuration"
        )
    manifest = load_json(manifest_path)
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
        if entries[name].get("url") != EXPECTED_CLOSURE_URLS[name]:
            raise VerificationError(
                f"closure URL mismatch for {name}"
            )
    return {
        "lean_toolchain": toolchain,
        "lakefile_sha256": lakefile_hash,
        "lake_manifest_sha256": manifest_hash,
    }


def verify_public_dependency_refs() -> dict[str, dict[str, str]]:
    observed: dict[str, dict[str, str]] = {}
    for name, identity in EXPECTED_DIRECT.items():
        tag_ref = f"refs/tags/{identity['tag']}"
        peeled_ref = f"{tag_ref}^{{}}"
        record = run([
            "git",
            "-c",
            "credential.helper=",
            "-c",
            "core.askPass=",
            "ls-remote",
            identity["git_url"],
            tag_ref,
            peeled_ref,
        ])
        refs = {}
        for line in record["output"].splitlines():
            fields = line.split()
            if len(fields) == 2:
                refs[fields[1]] = fields[0]
        expected = {
            tag_ref: identity["tag_object"],
            peeled_ref: identity["commit"],
        }
        if refs != expected:
            raise VerificationError(
                f"public tag identity mismatch for {name}:\n"
                f"expected={expected}\nobserved={refs}"
            )
        observed[name] = {
            "git_url": identity["git_url"],
            "tag": identity["tag"],
            "tag_object": refs[tag_ref],
            "peeled_commit": refs[peeled_ref],
            "anonymous_fetch": "PASS",
        }
    return observed


def verify_dependency_source() -> dict[str, dict[str, Any]]:
    observed: dict[str, dict[str, Any]] = {}
    package_root = ROOT / ".lake" / "packages"
    root_resolved = package_root.resolve()
    for name, identity in EXPECTED_DIRECT.items():
        repo = package_root / name
        if not (repo / ".git").is_dir():
            raise VerificationError(
                f"resolved direct Git repository missing: {repo}"
            )
        if repo.is_symlink():
            raise VerificationError(
                f"resolved direct package is a symlink: {name}"
            )
        resolved = repo.resolve()
        if not resolved.is_relative_to(root_resolved):
            raise VerificationError(
                f"resolved direct package escapes package root: {name}"
            )
        verify_no_git_alternates(repo)
        origin = git_text(repo, "remote", "get-url", "origin")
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
            "origin": identity["git_url"],
            "commit": identity["commit"],
            "tree": identity["tree"],
            "tag_object": identity["tag_object"],
            "tag_commit": identity["commit"],
            "module_sha256": identity["module_sha256"],
        }
        actual_values = {
            "origin": origin,
            "commit": commit,
            "tree": tree,
            "tag_object": tag_object,
            "tag_commit": tag_commit,
            "module_sha256": module_hash,
        }
        if "manifest_sha256" in identity:
            expected_values["manifest_sha256"] = (
                identity["manifest_sha256"]
            )
            actual_values["manifest_sha256"] = sha256(
                repo / "lake-manifest.json"
            )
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
        if untracked:
            raise VerificationError(
                f"unexpected resolved dependency files for {name}: "
                + ", ".join(untracked)
            )
        status = git_text(
            repo,
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
        )
        if status:
            raise VerificationError(
                f"resolved dependency worktree is not clean for {name}:\n"
                + status
            )
        observed[name] = {
            **actual_values,
            "resolved_path": str(resolved),
            "untracked_files": untracked,
        }
    return observed


def verify_json_and_fixtures() -> dict[str, str]:
    for relative in [
        "DEPENDENCY_IDENTITY.json",
        "lake-manifest.json",
        *EXPECTED_FIXTURES,
        EXPECTED_CODE_RECEIPT["path"],
    ]:
        load_json(ROOT / relative)
    observed = {
        relative: sha256(ROOT / relative)
        for relative in EXPECTED_FIXTURES
    }
    if observed != EXPECTED_FIXTURES:
        raise VerificationError(
            "public fixture bytes differ from the pinned checker fixtures"
        )
    receipt_path = ROOT / EXPECTED_CODE_RECEIPT["path"]
    if sha256(receipt_path) != EXPECTED_CODE_RECEIPT["sha256"]:
        raise VerificationError(
            "historical code-tree receipt hash differs"
        )
    receipt = load_json(receipt_path)
    if (
        receipt.get("result") != "PASS"
        or receipt.get("package_commit")
        != EXPECTED_CODE_RECEIPT["commit"]
        or receipt.get("package_tree")
        != EXPECTED_CODE_RECEIPT["tree"]
    ):
        raise VerificationError(
            "historical code-tree receipt identity differs"
        )
    return observed


def verify_advertised_identity() -> dict[str, Any]:
    path = ROOT / "DEPENDENCY_IDENTITY.json"
    if sha256(path) != EXPECTED_DEPENDENCY_IDENTITY_SHA256:
        raise VerificationError(
            "dependency identity bytes differ from the audited configuration"
        )
    identity = load_json(path)
    expected_header = {
        "schema_version": "1",
        "package": "trackb-replay-obstruction-correspondence",
        "package_version": "0.1.1",
        "lean_toolchain": EXPECTED_TOOLCHAIN,
        "fixed_toolchain": True,
        "dependency_layout": "public commit-pinned Git repositories",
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
            "git_url": expected["git_url"],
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


def verify_resolved_packages() -> dict[str, dict[str, Any]]:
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
        if reused:
            raise VerificationError(
                f"clean validation forbids package symlink: {name}"
            )
        if not resolved.is_relative_to(root_resolved):
            raise VerificationError(
                f"resolved package escapes package root: {name}"
            )
        origin = git_text(package, "remote", "get-url", "origin")
        if origin != identity["git_url"]:
            raise VerificationError(
                f"resolved package origin mismatch for {name}"
            )
        verify_no_git_alternates(package)
        observed[name] = {
            "revision": revision,
            "symlink": reused,
            "resolved_path": str(resolved),
            "origin": origin,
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
        if reused:
            raise VerificationError(
                f"clean validation forbids package symlink: {name}"
            )
        if not resolved.is_relative_to(root_resolved):
            raise VerificationError(
                f"resolved closure escapes package root: {name}"
            )
        origin = git_text(package, "remote", "get-url", "origin")
        if origin != EXPECTED_CLOSURE_URLS[name]:
            raise VerificationError(
                f"resolved closure origin mismatch for {name}"
            )
        verify_no_git_alternates(package)
        observed[name] = {
            "revision": actual,
            "symlink": reused,
            "resolved_path": str(resolved),
            "origin": origin,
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
    expected_outputs = [
        EXPECTED_ACCEPTED_OUTPUT,
        EXPECTED_ACCEPTED_OUTPUT,
        EXPECTED_REJECTED_OUTPUT,
    ]
    for record, expected_output in zip(
        commands[-3:],
        expected_outputs,
    ):
        if record["output"] != expected_output:
            raise VerificationError(
                "runtime fixture output differs from the exact contract"
            )
    return commands


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--bootstrap",
        action="store_true",
        help=(
            "run lake update before verification; intended for a clean "
            "standalone public clone"
        ),
    )
    parser.add_argument(
        "--receipt",
        type=Path,
        help="write the machine-readable receipt to this path",
    )
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    started = dt.datetime.now(dt.timezone.utc)
    try:
        if not arguments.bootstrap:
            raise VerificationError(
                "release verification requires --bootstrap"
            )
        if not arguments.receipt:
            raise VerificationError(
                "release verification requires --receipt"
            )
        if (ROOT / ".lake").exists():
            raise VerificationError(
                "release verification requires an absent .lake directory"
            )
        commit, tree, tracked, origin = verify_git_root()
        toolchain = verify_toolchain_and_manifest()
        advertised_identity = verify_advertised_identity()
        public_dependency_refs = verify_public_dependency_refs()
        fixture_hashes = verify_json_and_fixtures()
        lean_files = verify_lean_hygiene(tracked)
        destination = arguments.receipt.resolve()
        try:
            destination.relative_to(ROOT.resolve())
        except ValueError:
            pass
        else:
            raise VerificationError(
                "receipt destination must be outside the repository"
            )
        manifest_before = sha256(ROOT / "lake-manifest.json")
        bootstrap_record = run(["lake", "update"])
        if sha256(ROOT / "lake-manifest.json") != manifest_before:
            raise VerificationError(
                "lake update changed the pinned manifest"
            )
        resolved_packages = verify_resolved_packages()
        dependency_source_before = verify_dependency_source()
        commands = build_and_test()
        dependency_source_after = verify_dependency_source()
        if dependency_source_after != dependency_source_before:
            raise VerificationError(
                "verification changed a resolved direct dependency"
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
            "package_origin": origin,
            "release_grade": True,
            "platform": platform.platform(),
            "python": sys.version,
            "toolchain": toolchain,
            "advertised_identity": advertised_identity,
            "public_dependency_refs": public_dependency_refs,
            "resolved_direct_dependencies_before":
                dependency_source_before,
            "resolved_direct_dependencies_after":
                dependency_source_after,
            "resolved_packages": resolved_packages,
            "fixture_hashes": fixture_hashes,
            "lean_files_scanned": lean_files,
            "tracked_file_sha256": tracked_hashes,
            "bootstrap": bootstrap_record,
            "commands": commands,
        }
        rendered = json.dumps(
            receipt, indent=2, sort_keys=True
        ) + "\n"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(rendered, encoding="utf-8")
        print(rendered, end="")
        return 0
    except (VerificationError, OSError, ValueError) as error:
        print(f"VERIFY_RELEASE_FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
