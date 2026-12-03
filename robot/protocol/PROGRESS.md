# PROGRESS (protocol builder)

Revision B (protocol 2.0) is applied and verified (see VERIFICATION.md). Details of the revision B
work are in PROGRESS_REVB.md.

## Done
- gen_limits.py + limits.json (all limits from spec.json revision B; the prose file is no longer read)
- gen_messages.py + messages.json + MESSAGES.md (protocol 2.0, 29 messages)
- ref_codec.py (envelope test, identity memory, SAFETY_LIMITS read-back)
- gen_vectors.py + vectors.json (262 vectors)
- tests/ (258 pytest tests, including a C++17 framing cross-check) passing
- PROTOCOL.md (sections 1-19), CHANGES_REVB.md
- SPEC_ISSUES.md (rows 1-22 resolved; B-1 to B-13 new), README.md, VERIFICATION.md

## In progress
- nothing

## Next
- The firmware builder runs the 21 scenario vectors against the host build (PROTOCOL.md 16.1).
- If the spec changes: regenerate in the order limits, messages, vectors; then update the numbers
  quoted in PROTOCOL.md and pinned in the tests (failing tests name them).
