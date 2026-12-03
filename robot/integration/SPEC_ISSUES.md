# Spec issues found by the integration work

`robot/design/spec.json` is the source of truth for numbers and rules. This file lists places where
the integration work found it unclear, and the reading taken. The design package was not edited.

## Earlier entries (revision A)

The integration package had no SPEC_ISSUES.md before revision B. Its revision A questions were all
about the protocol text and are in [PROTOCOL_ISSUES.md](PROTOCOL_ISSUES.md) (I-1 to I-8). Revision B
settles all eight in PROTOCOL.md section 19; each entry there names the section. No spec entry was
open, so none needed marking as resolved.

## Revision B

### SI-B1 What the brain-lost 1.5 s deadline is measured from

- **Text**: spec `realtime_controller` heartbeat: `lost_ms` 100, action "stop wheels; sit within
  1.5 s", and `sit_budget_ms` brake 125 + hips 958 + motors off 200 = total 1283, deadline 1500.
  It does not say whether the 1.5 s starts at the last heartbeat or at the moment the loss is
  detected (100 ms later). The budget total (1283 ms) leaves out the 100 ms detection.
- **Reading taken (the safer one)**: from the last heartbeat. The whole-stack test
  (`tools/brain_lost.py`) times from the moment the brain sent its last heartbeat to the first
  STATUS that shows the robot seated with MOTOR_ENABLE low. Measured in the final run: at most
  1412.1 ms in 20 runs on the C++ host, so it passes under either reading (87.9 ms of margin under
  the stricter one).
- **Proposal**: write "1.5 s from the last heartbeat (detection 100 ms + budget 1283 ms = 1383 ms)".

### SI-B2 The `look` tool's argument ranges are wider than the head envelope

- **Text**: spec `body_tools` look: `yaw_deg` -150..150 and `pitch_deg` -30..35. The neck and head
  envelope (`safety_limits.neck_head_keepout`, AF2) allows H1 only within +/-148 deg and H2 only from
  -28 deg up to 33 - |H1|/5 - |H3|/2 deg. The same entry says "the tool clamps to the envelope first
  and says so", so the spec is consistent, but a reader of the argument ranges alone would think
  150 deg and 35 deg are reachable.
- **Reading taken**: the argument ranges are what the tool accepts; the envelope is what the robot
  does. The brain clamps to the envelope before sending and says so; the spine refuses anything
  outside it (ERR_OUT_OF_ENVELOPE). The paid run `look_outside` (e2e/REPORT.md) asks for both
  limits at once and checks every STATE frame stays inside.
- **Proposal**: either narrow the argument ranges to the envelope's outer box (yaw -148..148, pitch
  -28..33) or add "the reachable range is smaller; see neck_head_keepout" to the argument text.
