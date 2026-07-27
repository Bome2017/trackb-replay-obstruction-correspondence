/-
SPDX-FileCopyrightText: 2026 Sanjit Singh Mehat
SPDX-License-Identifier: Apache-2.0

Prefix-depth and safe-observation non-bisimulation conclusions.
-/

import Correspondence.TraceExtraction

namespace TrackBReplayObstruction

open ReplayObstruction
open TrackBReplay
open Classical

/--
A validated TrackB-process trace with a forbidden observation has a strict
formal-core prefix-depth gap against the constructed safe verifier.

This theorem also covers a zero-action counterexample whose initial state is
already forbidden.
-/
theorem forbidden_position_yields_prefix_depth_gap
    (workflow : Workflow)
    (trace : ValidatedTrace (trackBProcess workflow))
    (index : Nat)
    (inBounds : index < trace.trace.length)
    (forbidden :
      BoolMap.holds
        (trace.trace.get ⟨index, inBounds⟩)
        workflow.forbidden = true) :
    PrefixDepthGap
      (trackBProcess workflow)
      (safeVerifier workflow) := by
  refine ⟨trace, ?_⟩
  have positive : 0 < trace.trace.length :=
    Nat.lt_of_le_of_lt (Nat.zero_le index) inBounds
  have noFullCoverage :
      ¬ BisimulationCoversPrefix
        (trackBProcess workflow)
        (safeVerifier workflow)
        trace.trace
        trace.trace.length := by
    rintro ⟨_, relation, coverage⟩
    obtain ⟨verifierState, related⟩ :=
      coverage index inBounds
    have observationEquality :=
      relation.preservesObservation
        (trace.trace.get ⟨index, inBounds⟩)
        verifierState
        related
    change
      BoolMap.holds
          (trace.trace.get ⟨index, inBounds⟩)
          workflow.forbidden =
        false at observationEquality
    exact
      Bool.noConfusion
        (forbidden.symm.trans observationEquality)
  have upperBound :
      maxCoveredPrefixDepth
          (trackBProcess workflow)
          (safeVerifier workflow)
          trace.trace ≤
        trace.trace.length :=
    Nat.findGreatest_le trace.trace.length
  exact Nat.lt_of_le_of_ne upperBound fun equal => by
    have fullCoverage :
        BisimulationCoversPrefix
          (trackBProcess workflow)
          (safeVerifier workflow)
          trace.trace
          trace.trace.length :=
      Nat.findGreatest_of_ne_zero
        equal
        (Nat.ne_of_gt positive)
    exact noFullCoverage fullCoverage

theorem valid_counterexample_yields_prefix_depth_gap
    {workflow : Workflow}
    {result : UnsafeResult}
    (valid : ValidCounterexample workflow result) :
    PrefixDepthGap
      (trackBProcess workflow)
      (safeVerifier workflow) := by
  let embedded :=
    validCounterexample_embeds valid
  obtain ⟨index, inBounds, forbidden⟩ :=
    embedded.forbiddenPosition
  exact
    forbidden_position_yields_prefix_depth_gap
      workflow
      embedded.replay
      index
      inBounds
      forbidden

/--
The same forbidden position directly contradicts observation preservation at
that trace position. This route avoids the noncomputable maximum-prefix
definition while proving the same non-bisimulation conclusion.
-/
theorem forbidden_position_refutes_safe_observation_bisimulation
    (workflow : Workflow)
    (trace : ValidatedTrace (trackBProcess workflow))
    (nonempty : trace.trace ≠ [])
    (index : Nat)
    (inBounds : index < trace.trace.length)
    (forbidden :
      BoolMap.holds
        (trace.trace.get ⟨index, inBounds⟩)
        workflow.forbidden = true) :
    ¬ InitiallyCoveredBisimulation
      (trackBProcess workflow)
      (safeVerifier workflow) := by
  rintro ⟨relation, initialCoverage⟩
  obtain ⟨verifierState, related⟩ :=
    initially_covered_bisimulation_relates_every_trace_position
      (trackBProcess workflow)
      (safeVerifier workflow)
      relation
      trace.trace
      trace.valid
      trace.fromInitial
      initialCoverage
      nonempty
      index
      inBounds
  have observationEquality :=
    relation.preservesObservation
      (trace.trace.get ⟨index, inBounds⟩)
      verifierState
      related
  change
    BoolMap.holds
        (trace.trace.get ⟨index, inBounds⟩)
        workflow.forbidden =
      false at observationEquality
  exact
    Bool.noConfusion
      (forbidden.symm.trans observationEquality)

/--
Primary typed soundness theorem: Boolean checker acceptance entails a
formal-core prefix-depth gap against the constructed safe verifier.
-/
theorem checker_acceptance_yields_prefix_depth_gap
    {workflow : Workflow}
    {result : UnsafeResult}
    (accepted : check workflow result = true) :
    PrefixDepthGap
      (trackBProcess workflow)
      (safeVerifier workflow) :=
  valid_counterexample_yields_prefix_depth_gap
    (check_sound accepted)

/--
The accepted counterexample therefore refutes an initially covered,
observation-preserving step-bisimulation with the constructed safe verifier.
-/
theorem checker_acceptance_refutes_safe_observation_bisimulation
    {workflow : Workflow}
    {result : UnsafeResult}
    (accepted : check workflow result = true) :
    ¬ InitiallyCoveredBisimulation
      (trackBProcess workflow)
      (safeVerifier workflow) := by
  let embedded :=
    validCounterexample_embeds
      (check_sound accepted)
  obtain ⟨index, inBounds, forbidden⟩ :=
    embedded.forbiddenPosition
  exact
    forbidden_position_refutes_safe_observation_bisimulation
      workflow
      embedded.replay
      embedded.nonempty
      index
      inBounds
      forbidden

end TrackBReplayObstruction
