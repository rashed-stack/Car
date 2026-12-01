# PROGRESS (protocol builder)

All deliverables are complete and verified (see VERIFICATION.md).

## Done
- gen_limits.py + limits.json
- gen_messages.py + messages.json + MESSAGES.md
- ref_codec.py
- gen_vectors.py + vectors.json (163 vectors)
- tests/ (207 pytest tests, including a C++17 framing cross-check) passing
- PROTOCOL.md (sections 1-18)
- SPEC_ISSUES.md, README.md, VERIFICATION.md, .gitignore

## In progress
- nothing

## Next
- nothing. If the spec changes: regenerate in the order limits, messages, vectors; then update the
  numbers quoted in PROTOCOL.md and pinned in tests/test_generators.py (failing tests name them).
