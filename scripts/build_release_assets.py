#!/usr/bin/env python3
"""Build the deterministic, hash-bound three-repository release asset set."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
RELEASE_TAG = "v0.1.1"
RELEASE_REPOSITORY = (
    "https://github.com/Bome2017/"
    "trackb-replay-obstruction-correspondence"
)
LEAN_TOOLCHAIN = "leanprover/lean4:v4.30.0-rc2"
EXPECTED = [
    {
        "role": "native_counterexample_checker",
        "name": "trackb-lean-replay-checker",
        "package_directory": "trackb_lean_replay_checker",
        "git_url":
            "https://github.com/Bome2017/"
            "trackb-lean-replay-checker.git",
        "release_tag": "v0.1.0",
        "tag_object": "f6de933a347cff5c59ac4b01d672d49bf56e7dd9",
        "commit": "e4902a09f0f59447225555cf97b9c244631e9cb8",
        "tree": "3f7437318985ac231019d4e3cf61ed04f4bcfed4",
        "evidence_paths": [
            "LICENSE",
            "NOTICE",
            "RIGHTS_AND_PROVENANCE.md",
            "CLAIM_BOUNDARIES.md",
            "THIRD_PARTY_NOTICES.md",
            "VALIDATION_REPORT.md",
        ],
    },
    {
        "role": "replay_obstruction_formal_core",
        "name": "replay-obstruction-formal-core",
        "package_directory": "replay_obstruction_formal_core",
        "git_url":
            "https://github.com/Bome2017/"
            "replay-obstruction-formal-core.git",
        "release_tag": "v0.1.0",
        "tag_object": "f480410a1e2d868f31e2fcae3fab29d5ffa9cff1",
        "commit": "f9e481fd699ff6f9e8bdbb50b50031e004468c53",
        "tree": "b6ac029b12426ca5741a48b726f664b874ea0afc",
        "evidence_paths": [
            "LICENSE",
            "NOTICE",
            "RIGHTS_AND_PROVENANCE.md",
            "CLAIM_BOUNDARIES.md",
            "THIRD_PARTY_NOTICES.md",
            "VALIDATION_REPORT.md",
            "validation/release_receipt.json",
        ],
    },
]


class AssetError(RuntimeError):
    """A release-asset invariant failed."""


def reject_duplicate_keys(
    pairs: list[tuple[str, Any]],
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise AssetError(f"duplicate JSON key: {key!r}")
        result[key] = value
    return result


def load_json(path: Path) -> Any:
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=reject_duplicate_keys,
    )


def run(command: list[str], *, cwd: Path) -> str:
    completed = subprocess.run(
        command,
        cwd=cwd,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )
    if completed.returncode != 0:
        raise AssetError(
            f"command failed ({completed.returncode}): "
            f"{' '.join(command)}\n{completed.stdout}"
        )
    return completed.stdout.strip()


def git(repo: Path, *arguments: str) -> str:
    return run(["git", *arguments], cwd=repo)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def sha256_text(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def make_archive(
    *,
    repo: Path,
    revision: str,
    prefix: str,
    destination: Path,
) -> None:
    with tempfile.TemporaryDirectory(
        prefix="trackb-release-archive."
    ) as temporary:
        tar_path = Path(temporary) / "source.tar"
        run([
            "git",
            "archive",
            "--format=tar",
            f"--prefix={prefix}/",
            "-o",
            str(tar_path),
            revision,
        ], cwd=repo)
        with (
            tar_path.open("rb") as source,
            destination.open("wb") as raw_destination,
            gzip.GzipFile(
                filename="",
                mode="wb",
                fileobj=raw_destination,
                compresslevel=9,
                mtime=0,
            ) as compressed,
        ):
            shutil.copyfileobj(source, compressed)


def evidence_records(
    repo: Path,
    identity: dict[str, Any],
) -> list[dict[str, Any]]:
    base_url = identity["git_url"].removesuffix(".git")
    records = []
    for relative in identity["evidence_paths"]:
        path = repo / relative
        records.append({
            "path": relative,
            "sha256": sha256(path),
            "commit_pinned_url":
                f"{base_url}/blob/{identity['commit']}/{relative}",
        })
    return records


def archive_record(path: Path) -> dict[str, Any]:
    return {
        "filename": path.name,
        "sha256": sha256(path),
        "size_bytes": path.stat().st_size,
        "format": "deterministic git-archive tar compressed with gzip mtime=0",
    }


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--receipt",
        type=Path,
        required=True,
        help="external PASS receipt from scripts/verify_release.py",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        required=True,
        help="new or empty directory outside the repository",
    )
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    output = arguments.output_dir.resolve()
    try:
        output.relative_to(ROOT.resolve())
    except ValueError:
        pass
    else:
        raise AssetError("output directory must be outside the repository")
    output.mkdir(parents=True, exist_ok=True)
    if any(output.iterdir()):
        raise AssetError("output directory must be empty")

    status = git(
        ROOT, "status", "--porcelain=v1", "--untracked-files=all"
    )
    if status:
        raise AssetError("correspondence worktree is not clean")
    correspondence_commit = git(ROOT, "rev-parse", "HEAD")
    correspondence_tree = git(ROOT, "rev-parse", "HEAD^{tree}")
    correspondence_origin = git(ROOT, "remote", "get-url", "origin")
    if correspondence_origin != f"{RELEASE_REPOSITORY}.git":
        raise AssetError("unexpected correspondence origin")

    receipt_source = arguments.receipt.resolve()
    receipt = load_json(receipt_source)
    if (
        receipt.get("result") != "PASS"
        or receipt.get("release_grade") is not True
        or receipt.get("package_commit") != correspondence_commit
        or receipt.get("package_tree") != correspondence_tree
    ):
        raise AssetError(
            "receipt does not bind the clean correspondence HEAD"
        )
    receipt_name = (
        "trackb-replay-obstruction-correspondence-"
        "v0.1.1-validation-receipt.json"
    )
    receipt_destination = output / receipt_name
    shutil.copyfile(receipt_source, receipt_destination)

    repositories: list[dict[str, Any]] = []
    for expected in EXPECTED:
        repo = (
            ROOT
            / ".lake"
            / "packages"
            / expected["package_directory"]
        )
        if repo.is_symlink() or not (repo / ".git").is_dir():
            raise AssetError(
                f"resolved source repository invalid: {expected['name']}"
            )
        observed = {
            "commit": git(repo, "rev-parse", "HEAD"),
            "tree": git(repo, "rev-parse", "HEAD^{tree}"),
            "tag_object": git(
                repo,
                "rev-parse",
                f"refs/tags/{expected['release_tag']}",
            ),
            "tag_commit": git(
                repo,
                "rev-parse",
                f"refs/tags/{expected['release_tag']}^{{}}",
            ),
            "origin": git(repo, "remote", "get-url", "origin"),
        }
        required = {
            "commit": expected["commit"],
            "tree": expected["tree"],
            "tag_object": expected["tag_object"],
            "tag_commit": expected["commit"],
            "origin": expected["git_url"],
        }
        if observed != required:
            raise AssetError(
                f"resolved identity mismatch for {expected['name']}"
            )
        archive = output / (
            f"{expected['name']}-{expected['release_tag']}-source.tar.gz"
        )
        make_archive(
            repo=repo,
            revision=expected["commit"],
            prefix=f"{expected['name']}-{expected['release_tag']}",
            destination=archive,
        )
        repositories.append({
            "role": expected["role"],
            "name": expected["name"],
            "git_url": expected["git_url"],
            "release_url":
                f"{expected['git_url'].removesuffix('.git')}"
                f"/releases/tag/{expected['release_tag']}",
            "release_tag": expected["release_tag"],
            "tag_object": expected["tag_object"],
            "tag_signature": "unsigned",
            "commit": expected["commit"],
            "tree": expected["tree"],
            "license": "Apache-2.0",
            "archive": archive_record(archive),
            "provenance_and_validation_evidence":
                evidence_records(repo, expected),
        })

    correspondence_archive = output / (
        "trackb-replay-obstruction-correspondence-"
        "v0.1.1-source.tar.gz"
    )
    make_archive(
        repo=ROOT,
        revision=correspondence_commit,
        prefix=(
            "trackb-replay-obstruction-correspondence-v0.1.1"
        ),
        destination=correspondence_archive,
    )
    repositories.append({
        "role": "checker_to_formal_core_correspondence",
        "name": "trackb-replay-obstruction-correspondence",
        "git_url": f"{RELEASE_REPOSITORY}.git",
        "release_url": f"{RELEASE_REPOSITORY}/releases/tag/{RELEASE_TAG}",
        "release_tag": RELEASE_TAG,
        "tag_signature": "unsigned",
        "commit": correspondence_commit,
        "tree": correspondence_tree,
        "license": "Apache-2.0",
        "archive": archive_record(correspondence_archive),
        "provenance_and_validation_evidence": [
            {
                "path": relative,
                "sha256": sha256(ROOT / relative),
                "commit_pinned_url":
                    f"{RELEASE_REPOSITORY}/blob/"
                    f"{correspondence_commit}/{relative}",
            }
            for relative in [
                "LICENSE",
                "NOTICE",
                "RIGHTS_AND_PROVENANCE.md",
                "CLAIM_BOUNDARIES.md",
                "THIRD_PARTY_NOTICES.md",
                "VALIDATION_REPORT.md",
                "CITATION.cff",
            ]
        ],
    })

    lake_version = run(["lake", "--version"], cwd=ROOT)
    accepted_output = (
        "ACCEPTED: bounded replay and safe-observation "
        "prefix-depth gap certified\n"
    )
    rejected_output = (
        "REJECTED: decoded pair rejected by TrackBReplay.check\n"
    )
    runtime_cases = [
        {
            "name": "public_nonempty_forbidden_counterexample",
            "workflow": "fixtures/unsafe_workflow.json",
            "workflow_sha256":
                sha256(ROOT / "fixtures/unsafe_workflow.json"),
            "result": "fixtures/unsafe_result.json",
            "result_sha256":
                sha256(ROOT / "fixtures/unsafe_result.json"),
            "expected_exit_code": 0,
            "expected_combined_output": accepted_output,
            "expected_combined_output_sha256":
                sha256_text(accepted_output),
        },
        {
            "name": "zero_action_initially_forbidden_counterexample",
            "workflow": "fixtures/zero_action_workflow.json",
            "workflow_sha256":
                sha256(ROOT / "fixtures/zero_action_workflow.json"),
            "result": "fixtures/zero_action_result.json",
            "result_sha256":
                sha256(ROOT / "fixtures/zero_action_result.json"),
            "expected_exit_code": 0,
            "expected_combined_output": accepted_output,
            "expected_combined_output_sha256":
                sha256_text(accepted_output),
        },
        {
            "name": "malformed_transition_rejected",
            "workflow": "fixtures/unsafe_workflow.json",
            "workflow_sha256":
                sha256(ROOT / "fixtures/unsafe_workflow.json"),
            "result": "fixtures/rejected_transition_result.json",
            "result_sha256":
                sha256(
                    ROOT / "fixtures/rejected_transition_result.json"
                ),
            "expected_exit_code": 1,
            "expected_combined_output": rejected_output,
            "expected_combined_output_sha256":
                sha256_text(rejected_output),
        },
    ]
    manifest = {
        "schema_version": "1",
        "release_set": {
            "name": "TrackB accepted-witness obstruction correspondence",
            "correspondence_version": "0.1.1",
            "correspondence_tag": RELEASE_TAG,
            "distribution_mode":
                "standalone public clone with commit-pinned dependencies",
            "release_immutability":
                "enabled before publication for all three repositories",
            "generated_from_validation_completed_at":
                receipt["completed_at"],
        },
        "repositories": repositories,
        "toolchain": {
            "lean": LEAN_TOOLCHAIN,
            "lake": lake_version,
            "fixed_toolchain": True,
        },
        "validation": {
            "result": receipt["result"],
            "release_grade": receipt["release_grade"],
            "receipt": {
                "filename": receipt_destination.name,
                "sha256": sha256(receipt_destination),
                "size_bytes": receipt_destination.stat().st_size,
            },
            "build_command": [
                "lake",
                "--no-cache",
                "--rehash",
                "--reconfigure",
                "--wfail",
                "build",
            ],
            "public_dependency_refs":
                receipt["public_dependency_refs"],
            "runtime_cases": runtime_cases,
        },
        "supported_native_schema_versions": {
            "workflow": ["0.1"],
            "unsafe_result": ["0.1"],
        },
        "proved_scope": [
            "accepted native TrackB counterexample pair implies PrefixDepthGap",
            "accepted native TrackB counterexample pair refutes initially covered observation-preserving step-bisimulation with the constructed safe verifier",
        ],
        "nonclaims": [
            "no witness-search completeness theorem",
            "no global-safety theorem from SAFE_WITHIN_BOUND",
            "no independent safe evaluator",
            "no reverse implication from formal-core gap to checker acceptance",
            "no action-label or bound retention in PrefixDepthGap itself",
        ],
    }
    manifest_path = output / "RELEASE_MANIFEST.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    assets = [
        *sorted(output.glob("*-source.tar.gz")),
        receipt_destination,
        manifest_path,
    ]
    checksum_path = output / "SHA256SUMS"
    checksum_path.write_text(
        "".join(
            f"{sha256(path)}  {path.name}\n"
            for path in sorted(assets, key=lambda item: item.name)
        ),
        encoding="utf-8",
    )
    summary = {
        "release_manifest_sha256": sha256(manifest_path),
        "sha256sums_sha256": sha256(checksum_path),
        "receipt_sha256": sha256(receipt_destination),
        "correspondence_commit": correspondence_commit,
        "correspondence_tree": correspondence_tree,
        "assets": [path.name for path in sorted(output.iterdir())],
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
