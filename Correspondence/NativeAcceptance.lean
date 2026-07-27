/-
SPDX-FileCopyrightText: 2026 Sanjit Singh Mehat
SPDX-License-Identifier: Apache-2.0

Pure native-text decoding and accepted-pair certificate boundary.
-/

import Correspondence.Obstruction

namespace TrackBReplayObstruction

open ReplayObstruction
open TrackBReplay

/--
An indexed certificate binding two supplied native JSON texts to the exact
typed objects accepted by the pinned checker.

Parsing success alone does not imply well-formedness. The `accepted` field is
what supplies `ValidCounterexample` through `TrackBReplay.check_sound`.
-/
structure AcceptedNativePair
    (workflowText resultText : String) where
  workflow : Workflow
  result : UnsafeResult
  workflowDecoded :
    parseWorkflowText workflowText = .ok workflow
  resultDecoded :
    parseUnsafeResultText resultText = .ok result
  accepted :
    check workflow result = true

/--
Pure string-level admission. File reading and operating-system exit status are
outside this function and outside the theorem boundary.
-/
def checkNativePairTexts
    (workflowText resultText : String) :
    Except String
      (AcceptedNativePair workflowText resultText) :=
  match workflowDecode :
      parseWorkflowText workflowText with
  | .error message =>
      .error s!"workflow decode failed: {message}"
  | .ok workflow =>
      match resultDecode :
          parseUnsafeResultText resultText with
      | .error message =>
          .error s!"result decode failed: {message}"
      | .ok result =>
          if accepted :
              check workflow result = true then
            .ok {
              workflow := workflow
              result := result
              workflowDecoded := workflowDecode
              resultDecoded := resultDecode
              accepted := accepted
            }
          else
            .error
              "decoded pair rejected by TrackBReplay.check"

def AcceptedNativePair.validCounterexample
    {workflowText resultText : String}
    (pair : AcceptedNativePair workflowText resultText) :
    ValidCounterexample pair.workflow pair.result :=
  check_sound pair.accepted

theorem AcceptedNativePair.prefixDepthGap
    {workflowText resultText : String}
    (pair : AcceptedNativePair workflowText resultText) :
    PrefixDepthGap
      (trackBProcess pair.workflow)
      (safeVerifier pair.workflow) :=
  checker_acceptance_yields_prefix_depth_gap
    pair.accepted

theorem AcceptedNativePair.refutesSafeObservationBisimulation
    {workflowText resultText : String}
    (pair : AcceptedNativePair workflowText resultText) :
    ¬ InitiallyCoveredBisimulation
      (trackBProcess pair.workflow)
      (safeVerifier pair.workflow) :=
  checker_acceptance_refutes_safe_observation_bisimulation
    pair.accepted

/--
Primary native-text theorem: any certificate returned by the pure native-text
admission function carries the formal-core prefix-depth gap. The return
equality records the operational provenance; semantic soundness comes from
the proof-carrying `pair.accepted` field.
-/
theorem accepted_native_texts_yield_prefix_depth_gap
    {workflowText resultText : String}
    {pair : AcceptedNativePair workflowText resultText}
    (_returned :
      checkNativePairTexts workflowText resultText =
        .ok pair) :
    PrefixDepthGap
      (trackBProcess pair.workflow)
      (safeVerifier pair.workflow) :=
  pair.prefixDepthGap

theorem accepted_native_texts_refute_safe_observation_bisimulation
    {workflowText resultText : String}
    {pair : AcceptedNativePair workflowText resultText}
    (_returned :
      checkNativePairTexts workflowText resultText =
        .ok pair) :
    ¬ InitiallyCoveredBisimulation
      (trackBProcess pair.workflow)
      (safeVerifier pair.workflow) :=
  pair.refutesSafeObservationBisimulation

end TrackBReplayObstruction
