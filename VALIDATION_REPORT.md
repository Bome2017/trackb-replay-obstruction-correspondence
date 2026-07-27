# Validation Report

## Code-tree clean-clone validation

The initial implementation commit
`ed20ff42a0818c11d720eba7a84729cf7278c532` (tree
`92e9861ff962cfbbe31372a4cdf13af1eb85fc38`) passed the fail-closed
sibling-bundle validation on 2026-07-27.

The validator:

- cloned all three repositories with `git clone --no-local`;
- checked out both dependency commits in detached state;
- resolved the complete pinned Lake closure into real directories, with no
  package symlinks or paths escaping the clean clone;
- preserved all three dependency worktrees;
- ran
  `lake --no-cache --rehash --reconfigure --wfail build`;
- completed 1,024 Lake jobs;
- compiled the exact eight-file Lean module surface;
- parsed the exact seven-theorem axiom audit;
- accepted only `propext`, `Classical.choice`, and `Quot.sound`;
- accepted the public nonempty-forbidden fixture;
- accepted the zero-action initially-forbidden fixture;
- rejected the malformed-transition fixture with exit status 1;
- verified exact commits, trees, annotated tag objects, module hashes,
  manifest closure, fixture hashes, and tracked-file hashes.

The full machine-readable receipt is
`validation/CODE_TREE_VALIDATION_ed20ff4.json`, SHA-256:

```text
d0a26cd651aabf872e48ea1fe019672725239e4ca6cbd4cd60a17e6a44b97513
```

The receipt records `result: PASS`, start time
`2026-07-27T22:45:19.427935+00:00`, and completion time
`2026-07-27T22:48:21.384825+00:00`.

## Post-validation corrections

The release-documentation commit after that code-tree validation:

- removes a Python 3.11-only verifier dependency so the gate also runs under
  the available system Python 3.9;
- tightens the fixture, proof-erasure, bound, action-label, and local-tag
  wording;
- explains why the native function-return equality is provenance-bearing
  while semantic soundness comes from `AcceptedNativePair.accepted`;
- strengthens the verifier's exact configuration, axiom, source, cache,
  receipt-location, and nonmutation checks.

Those changes do not alter a theorem body or executable checker behavior. The
final v0.1.0 tree was nevertheless required to pass the same verifier again
from an absent `.lake` directory. That final receipt is kept outside the Git
tree to avoid a self-referential receipt commit, is identified in the
annotated v0.1.0 tag, and is published with that GitHub release.

## Public standalone release gate

The v0.1.1 distribution change does not alter a theorem body. It replaces the
two relative dependency locations with public GitHub URLs while retaining the
same full dependency commits.

The public release is gated from a fresh clone containing no sibling
repositories and no `.lake` directory. The hardened verifier must:

- resolve both public repositories at their exact pinned commits;
- verify the public annotated tag objects and peeled commits;
- reject package symlinks, Git alternates, and package-root escapes;
- preserve resolved dependency identities before and after the build;
- complete the 1,024-job warning-failing build and all existing proof,
  fixture, axiom, and hygiene checks; and
- write its final machine receipt outside the clone.

The external receipt and top-level release manifest are published as immutable
GitHub release assets. Their SHA-256 values are recorded in the annotated
v0.1.1 tag. The historical sibling-bundle receipt remains immutable evidence
for the earlier v0.1.0 code tree; it is not substituted for the standalone
public-clone receipt.
