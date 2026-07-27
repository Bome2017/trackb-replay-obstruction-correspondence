/-
SPDX-FileCopyrightText: 2026 Sanjit Singh Mehat
SPDX-License-Identifier: Apache-2.0

Extraction of a formal-core validated state trace from checker evidence.
-/

import Correspondence.ProcessModel

namespace TrackBReplayObstruction

open ReplayObstruction
open TrackBReplay

theorem transition_of_isTransition
    {workflow : Workflow}
    {expectedStep : Nat}
    {before : BoolMap}
    {traceStep : TraceStep}
    (valid :
      traceStep.IsTransition workflow expectedStep before = true) :
    ∃ actionName,
      Transition workflow before actionName traceStep.stateAfter = true := by
  cases actionEq : traceStep.action with
  | none =>
      simp [TraceStep.IsTransition, actionEq] at valid
  | some actionName =>
      refine ⟨actionName, ?_⟩
      simp only [
        TraceStep.IsTransition,
        actionEq,
        Bool.and_eq_true
      ] at valid
      exact valid.2

theorem validTrace_cons
    {Observation : Type}
    {system : TraceStructure Observation}
    {first second : system.State}
    {rest : List system.State}
    (edge : second ∈ system.next first)
    (tailValid : ValidTrace system (second :: rest)) :
    ValidTrace system (first :: second :: rest) := by
  intro index nextInBounds
  cases index with
  | zero =>
      simpa using edge
  | succ prior =>
      simpa using
        tailValid prior (by simpa using nextInBounds)

/--
A checker-valid tail becomes an index-valid trace in the formal core.
-/
theorem traceTail_validTrace
    (workflow : Workflow)
    {expectedStep : Nat}
    {before : BoolMap}
    {rest : List TraceStep}
    (valid :
      TraceTail.Valid workflow expectedStep before rest = true) :
    ValidTrace
      (trackBProcess workflow)
      (before :: rest.map TraceStep.stateAfter) := by
  induction rest generalizing expectedStep before with
  | nil =>
      intro index nextInBounds
      simp at nextInBounds
  | cons traceStep rest inductionHypothesis =>
      simp only [TraceTail.Valid, Bool.and_eq_true] at valid
      refine validTrace_cons ?_
        (inductionHypothesis valid.2)
      exact transition_of_isTransition valid.1

def stateTrace (result : UnsafeResult) : List BoolMap :=
  result.trace.map TraceStep.stateAfter

/--
The exact information carried from an accepted TrackB counterexample into the
formal core. The configured bound remains an explicit witness fact because
`TraceStructure` itself has no bound field.
-/
structure EmbeddedCounterexample
    (workflow : Workflow)
    (result : UnsafeResult) where
  workflowWellFormed : workflow.WellFormed = true
  replay : ValidatedTrace (trackBProcess workflow)
  replayTrace : replay.trace = stateTrace result
  nonempty : replay.trace ≠ []
  withinBound : replay.trace.length - 1 ≤ workflow.bound
  forbiddenPosition :
    ∃ index : Nat, ∃ inBounds : index < replay.trace.length,
      BoolMap.holds
        (replay.trace.get ⟨index, inBounds⟩)
        workflow.forbidden = true

/--
The released checker's proposition structurally yields a formal-core replay
witness, a retained at-most-bound fact, and a forbidden observation position.
-/
def validCounterexample_embeds
    {workflow : Workflow}
    {result : UnsafeResult}
    (valid : ValidCounterexample workflow result) :
    EmbeddedCounterexample workflow result := by
  rcases valid with
    ⟨workflowWellFormed,
      _workflowName,
      _schemaVersion,
      _resultBound,
      _status,
      _claimBoundary,
      _violationCondition,
      _firstBadStep,
      tracePositive,
      resultWithinBound,
      traceValid⟩
  cases traceEq : result.trace with
  | nil =>
      simp [traceEq] at tracePositive
  | cons initial rest =>
      rw [traceEq] at traceValid
      rcases traceValid with
        ⟨initialValid,
          _initialStateWellFormed,
          tailValid,
          _priorStatesSafe,
          finalValid⟩
      have initialState :
          initial.stateAfter = workflow.initialState := by
        simp only [
          TraceStep.IsInitial,
          Bool.and_eq_true
        ] at initialValid
        exact eq_of_beq initialValid.2
      let replay :
          ValidatedTrace (trackBProcess workflow) := {
        trace :=
          initial.stateAfter ::
            rest.map TraceStep.stateAfter
        valid :=
          traceTail_validTrace workflow tailValid
        fromInitial := by
          intro _
          change
            initial.stateAfter ∈
              ({workflow.initialState} : Set BoolMap)
          rw [initialState]
          rfl
      }
      refine {
        workflowWellFormed := workflowWellFormed
        replay := replay
        replayTrace := ?_
        nonempty := by
          simp [replay]
        withinBound := ?_
        forbiddenPosition := ?_
      }
      · change
          initial.stateAfter ::
              rest.map TraceStep.stateAfter =
            result.trace.map TraceStep.stateAfter
        rw [traceEq]
        rfl
      · simpa [replay, traceEq] using resultWithinBound
      · cases finalEq :
          Trace.finalState? (initial :: rest) with
        | none =>
            simp [finalEq] at finalValid
        | some finalState =>
            have forbidden :
                BoolMap.holds
                    finalState
                    workflow.forbidden =
                  true := by
              simpa [finalEq] using finalValid
            change
              (initial :: rest).getLast?.map
                  TraceStep.stateAfter =
                some finalState at finalEq
            obtain ⟨lastStep, lastEq, stateEq⟩ :=
              Option.map_eq_some_iff.mp finalEq
            have lastOptionMem :
                lastStep ∈
                  (initial :: rest).getLast? := by
              simp [lastEq]
            have lastMem :
                lastStep ∈ initial :: rest :=
              List.mem_of_mem_getLast? lastOptionMem
            have stateMem :
                lastStep.stateAfter ∈
                  (initial :: rest).map
                    TraceStep.stateAfter :=
              List.mem_map.mpr
                ⟨lastStep, lastMem, rfl⟩
            obtain ⟨index, getEq⟩ :=
              List.mem_iff_get.mp stateMem
            refine ⟨index, index.isLt, ?_⟩
            have mappedGet :
                (initial.stateAfter ::
                    rest.map TraceStep.stateAfter).get
                    index =
                  lastStep.stateAfter := by
              simpa using getEq
            change
              BoolMap.holds
                  ((initial.stateAfter ::
                    rest.map
                      TraceStep.stateAfter).get index)
                  workflow.forbidden =
                true
            rw [mappedGet, stateEq]
            exact forbidden

end TrackBReplayObstruction
