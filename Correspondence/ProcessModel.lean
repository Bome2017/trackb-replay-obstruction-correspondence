/-
SPDX-FileCopyrightText: 2026 Sanjit Singh Mehat
SPDX-License-Identifier: Apache-2.0

TrackB process and deliberately safe verifier systems.
-/

import TrackBReplay
import ReplayCore

namespace TrackBReplayObstruction

open ReplayObstruction
open TrackBReplay

/--
The unlabeled transition-system abstraction of one TrackB workflow.

The formal core has no action-label field, so the action name is existentially
hidden. The observation is exactly whether the workflow's forbidden
conjunction holds at the current state.
-/
def trackBProcess (workflow : Workflow) : TraceStructure Bool where
  State := BoolMap
  next := fun before =>
    {after |
      ∃ actionName,
        Transition workflow before actionName after = true}
  initial := {workflow.initialState}
  observe := fun state =>
    BoolMap.holds state workflow.forbidden

/--
A TrackB state that is well formed for the workflow and does not satisfy its
forbidden conjunction.
-/
def SafeState (workflow : Workflow) :=
  {state : BoolMap //
    State.WellFormed workflow state = true ∧
    BoolMap.holds state workflow.forbidden = false}

/--
The comparison system contains only well-formed, non-forbidden TrackB states.
Its exposed safety observation is therefore always `false`.

This system is constructed by this package. It is not an independently
implemented evaluator or verifier.
-/
def safeVerifier (workflow : Workflow) : TraceStructure Bool where
  State := SafeState workflow
  next := fun before =>
    {after |
      ∃ actionName,
        Transition workflow before.1 actionName after.1 = true}
  initial := {state | state.1 = workflow.initialState}
  observe := fun _ => false

end TrackBReplayObstruction
