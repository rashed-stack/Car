# Progress: protocol package to revision B (APPLY.md step 4)

Read this first in a fresh session. Do not redo steps marked done.

## Decisions taken (keep them)
- Version: 2.0 (major). Reasons: inhibit u16 is full and the slope rule needs a new bit (STATE, STATUS payloads change);
  new SAFETY_LIMITS read-back joins limits_crc32 (meaning of an existing field changes); a rev B brain must never drive a
  rev A spine (missing envelope, slope rule, 65 deg/s yaw), and ERR_VERSION guarantees that.
- New limits block "safety" in limits.json = SAFETY_LIMITS payload (GET_SAFETY_LIMITS 0x06, SAFETY_LIMITS 0x85).
- Envelope check: clamp to soft range first, then the 5-joint target point must be inside (integer test), else
  OUT_OF_ENVELOPE (result 0x1F). Per-tick guard stops envelope joints that would leave it (reason OUT_OF_ENVELOPE 23).
- Postures PREEN_LEFT 6, PREEN_RIGHT 7 (pose and posture enums); TUCK/PREEN/KNOCK go via rest along straight lines.
- Knock: straight line rest->knock pose; last 4.00 deg of N1 at <= 10 deg/s; press <= 3 deg past contact (cap 73);
  lift back along the line to the approach point. N2 lift of revision A dropped.
- I-1..I-8 decisions: see PROTOCOL.md section 19 (written in step 2).

## Steps
- [x] 1 gen_limits.py rewritten for revision B (limits.json regenerated)
- [x] 2 gen_messages.py (2.0, new message, enums, inhibit u32), ref_codec (identity chip, safety read-back, envelope)
- [x] 3 gen_vectors.py (262 vectors: envelope 35, identity 11, scenario 21 incl. I-1..I-8)
- [x] 4 PROTOCOL.md rewritten (sections 1-18 updated, 8.12, 16.1, 17.1, new 19); tests updated + tests/test_revb.py; 258 pass
- [x] 6a SPEC_ISSUES.md: rows 1-22 marked resolved with CHANGES.md row; Revision B issues B-1..B-13
- [x] 5 CHANGES_REVB.md
- [x] 6b README.md, VERIFICATION.md, PROGRESS.md (numbers measured in the final run: 258 tests pass; Glide 0xCC2DDD83, others 0x44414F60)

All steps done. Open for others: run the 21 scenario vectors on the host build; firmware gen_headers.py must follow (CHANGES_REVB.md section 7).

Note: the envelope section is 8.12 (not 8.3) so that other packages' references to sections 8.3 to 8.11
stay valid.
