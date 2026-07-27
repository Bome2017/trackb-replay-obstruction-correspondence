# Claim Boundaries

## What is proved

For the exact checker and formal-core source identities recorded in
`DEPENDENCY_IDENTITY.json`:

1. `TrackBReplay.check workflow result = true` yields the checker's
   `ValidCounterexample`.
2. The accepted trace maps to a `ReplayObstruction.ValidatedTrace` for
   `trackBProcess workflow`.
3. The mapping retains nonemptiness and the checker's
   `trace.length - 1 ≤ workflow.bound` obligation.
4. The mapped trace contains a state whose safety observation is `true`.
5. That trace establishes the formal core's existing `PrefixDepthGap`
   predicate against this package's constructed `safeVerifier workflow`.
6. Independently of the noncomputable maximum-prefix definition, the bad
   observation directly refutes
   `InitiallyCoveredBisimulation (trackBProcess workflow) (safeVerifier workflow)`.
7. An indexed `AcceptedNativePair` binds the typed objects and proof to the
   two supplied JSON text strings decoded by the pinned checker parser.

The public fixture has a nonempty forbidden conjunction and exercises the
native text parser and Boolean checker. The universal trace-extraction and
gap declarations are separately compiled and axiom-audited; the fixture does
not execute erased proof terms.

## Exact model boundary

- `trackBProcess` uses the checker's `BoolMap`, `Transition`, initial state,
  and forbidden predicate.
- The formal core's transition relation is unlabeled. The TrackB action name
  is therefore existentially hidden.
- The process observation is the one Boolean fact
  `BoolMap.holds state workflow.forbidden`.
- `safeVerifier` is deliberately constructed here. Its states are
  well-formed TrackB states where the forbidden predicate is false, and its
  observation is always false.
- The configured bound is retained in `EmbeddedCounterexample`; it is not a
  field of the formal core's `TraceStructure`.
- The `PrefixDepthGap` conclusion alone neither retains nor recovers the bound
  or action labels. Those facts remain at the bridge-witness layer.

## What is not proved

This package does not prove:

- that every counterexample or obstruction will be found;
- search, enumerator, Python, or Z3 completeness or correctness;
- that `SAFE_WITHIN_BOUND` means global safety;
- correctness of filesystem I/O, UTF-8 decoding, or process exit status;
- a strict JSON schema or a general proof of Lean's JSON parser;
- a correspondence for arbitrary TrackB behavior beyond accepted
  counterexample traces;
- action-label preservation in the unlabeled formal core;
- bisimulation failure against an independently implemented evaluator;
- ReplayGuard or Evidence-to-Action correctness;
- a reverse implication from a formal-core gap to checker acceptance.

## Native parser qualifications

The pinned parser checks required fields and primitive field types, while
`TrackBReplay.check` establishes semantic well-formedness. Parser success
alone is not a well-formedness theorem.

The pinned parser ignores unknown object fields. Lean's JSON object
representation also normalizes key ordering and resolves duplicate keys
before the package decoder sees them. This package therefore says
"accepted by the pinned native parser and checker," not "strict-schema
JSON."

The pinned checker permits an empty `forbidden.all`; under its conjunction
semantics that condition holds vacuously. The universal theorem preserves
that exact behavior. The public regression fixture uses a nonempty forbidden
condition so the demonstration itself does not rely on that edge case.
