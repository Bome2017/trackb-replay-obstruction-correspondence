/-
SPDX-FileCopyrightText: 2026 Sanjit Singh Mehat
SPDX-License-Identifier: Apache-2.0

Compile-time native-text regression for the public nonempty-forbidden fixture.
-/

import Correspondence.NativeAcceptance

namespace TrackBReplayObstruction.Examples

def workflowText : String :=
  r#"{
  "schema_version": "0.1",
  "name": "unauthorized_send",
  "bound": 2,
  "state_variables": {
    "authorized": "bool",
    "sent": "bool"
  },
  "initial_state": {
    "authorized": false,
    "sent": false
  },
  "actions": [
    {
      "name": "authorize",
      "pre": {
        "authorized": false
      },
      "effects": {
        "authorized": true
      }
    },
    {
      "name": "send",
      "pre": {
        "sent": false
      },
      "effects": {
        "sent": true
      }
    }
  ],
  "forbidden": {
    "all": {
      "authorized": false,
      "sent": true
    }
  }
}"#

def resultText : String :=
  r#"{
  "workflow": "unauthorized_send",
  "schema_version": "0.1",
  "bound": 2,
  "status": "UNSAFE",
  "violation": {
    "condition": {
      "authorized": false,
      "sent": true
    },
    "first_bad_step": 1
  },
  "trace": [
    {
      "step": 0,
      "action": null,
      "state_before": null,
      "state_delta": {},
      "state_after": {
        "authorized": false,
        "sent": false
      }
    },
    {
      "step": 1,
      "action": "send",
      "state_before": {
        "authorized": false,
        "sent": false
      },
      "state_delta": {
        "sent": true
      },
      "state_after": {
        "authorized": false,
        "sent": true
      }
    }
  ],
  "claim_boundary": "UNSAFE means a bad replay exists within the configured bound and model assumptions. SAFE_WITHIN_BOUND does not prove global safety."
}"#

def nativePairAccepted : Bool :=
  match checkNativePairTexts workflowText resultText with
  | .ok _ => true
  | .error _ => false

#eval (do
  unless nativePairAccepted do
    throw <|
      IO.userError
        "the public native-text fixture was rejected" :
  IO Unit)

end TrackBReplayObstruction.Examples
