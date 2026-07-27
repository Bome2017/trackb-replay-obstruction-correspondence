# TrackB Replay Obstruction Correspondence

This package supplies the missing one-way correspondence layer between the
publicly tagged v0.1.0 native TrackB replay checker and the publicly tagged
v0.1.0 replay-obstruction formal core.

Its primary typed theorem is:

```lean
theorem checker_acceptance_yields_prefix_depth_gap
    (accepted : TrackBReplay.check workflow result = true) :
    ReplayObstruction.PrefixDepthGap
      (trackBProcess workflow)
      (safeVerifier workflow)
```

It also proves, through a direct observation contradiction:

```lean
theorem checker_acceptance_refutes_safe_observation_bisimulation
    (accepted : TrackBReplay.check workflow result = true) :
    ¬ ReplayObstruction.InitiallyCoveredBisimulation
      (trackBProcess workflow)
      (safeVerifier workflow)
```

The direct refutation theorem does not depend on the noncomputable
maximum-prefix construction.

## Proof chain

```text
native workflow/result JSON text
  -> pinned Lean decoders
  -> TrackBReplay.check = true
  -> TrackBReplay.ValidCounterexample
  -> mapped formal-core ValidatedTrace
  -> retained nonempty and at-most-bound facts
  -> forbidden safety-observation position
  -> PrefixDepthGap
  -> no initially covered observation-preserving step-bisimulation
     with the constructed safe verifier
```

The `safeVerifier` is a transparent construction in this package: it contains
only well-formed TrackB states at which the forbidden conjunction is false.
It is not an independent evaluator.

## Package layout

- `Correspondence/ProcessModel.lean` — process and safe-verifier systems;
- `Correspondence/TraceExtraction.lean` — checker evidence to validated trace;
- `Correspondence/Obstruction.lean` — prefix gap and direct refutation;
- `Correspondence/NativeAcceptance.lean` — indexed native-text certificate;
- `CorrespondenceExamples.lean` — public fixture regression;
- `CorrespondenceAxiomAudit.lean` — theorem trust surface;
- `Main.lean` — thin file-I/O wrapper.

## Exact dependencies

The Lake requirements use the public repositories:

- `https://github.com/Bome2017/trackb-lean-replay-checker.git`;
- `https://github.com/Bome2017/replay-obstruction-formal-core.git`.

Each requirement pins a full commit, not a mutable branch or tag. The public
v0.1.0 tags, annotated tag objects, peeled commits, trees, and source hashes
are recorded in `DEPENDENCY_IDENTITY.json`.

The root fixes Lean at `v4.30.0-rc2`, matching the formal core's Mathlib
closure. The checker v0.1.0 source was separately compiled under that
toolchain as part of the compatibility validation. `fixedToolchain = true`
prevents Lake from silently selecting the checker's newer v4.32.1 toolchain.

## Build and run

From a standalone clone:

```sh
git clone \
  https://github.com/Bome2017/trackb-replay-obstruction-correspondence.git
cd trackb-replay-obstruction-correspondence
lake update
lake build
lake exe trackb-correspondence-check \
  fixtures/unsafe_workflow.json \
  fixtures/unsafe_result.json
```

The expected executable result is `ACCEPTED` with exit status 0. The theorem
boundary begins at the pure text strings and returned `AcceptedNativePair`;
filesystem reads and the executable's exit code remain ordinary trusted
runtime code.

Run the fail-closed release gate from a clean public clone with no `.lake`
directory:

```sh
python3 scripts/verify_release.py --bootstrap \
  --receipt /an/external/path/verification-receipt.json
```

The receipt path must remain outside the repository. Read
`VALIDATION_REPORT.md` and `CLAIM_BOUNDARIES.md` before citing the result.

The immutable GitHub release publishes a top-level `RELEASE_MANIFEST.json`,
the external validation receipt, `SHA256SUMS`, and deterministic source
archives for all three exact trees. The release manifest plus annotated tag
binds the three repositories as one bounded release set without merging their
roles or histories.

After the release-grade receipt exists, build those assets outside the
repository with:

```sh
python3 scripts/build_release_assets.py \
  --receipt /external/path/validation-receipt.json \
  --output-dir /external/new-empty-release-directory
```
