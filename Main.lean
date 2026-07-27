/-
SPDX-FileCopyrightText: 2026 Sanjit Singh Mehat
SPDX-License-Identifier: Apache-2.0

Thin file-I/O wrapper around the pure native-text admission function.
-/

import Correspondence.NativeAcceptance

open TrackBReplayObstruction

def usage : String :=
  "usage: trackb-correspondence-check WORKFLOW.json RESULT.json"

def main (args : List String) : IO UInt32 := do
  match args with
  | [workflowPath, resultPath] =>
      let workflowText ← IO.FS.readFile workflowPath
      let resultText ← IO.FS.readFile resultPath
      match checkNativePairTexts workflowText resultText with
      | .ok _ =>
          IO.println
            "ACCEPTED: bounded replay and safe-observation prefix-depth gap certified"
          return 0
      | .error message =>
          IO.eprintln s!"REJECTED: {message}"
          return 1
  | _ =>
      IO.eprintln usage
      return 2
