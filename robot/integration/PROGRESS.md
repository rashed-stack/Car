# Integration progress

Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/integration-work (build in ./build)

## Done (2026-12-03)

- **A**:
  - host built; ctest 78/78
  - host_smoke.py passed
  - quickstart against the C++ host (tools/quickstart_url.py)
- **B**:
  - tests/test_brain_on_cpp.py: 20 passed on C++ (44.6 s)
  - the same 20 passed on the virtual controller (41.0 s)
- **C**:
  - diff/scenarios.py has 44 scenarios
  - diff/run_diff.py tags known differences (table KNOWN)
  - Final run: 7 agree exactly, 37 known differences, 0 unexplained.
  - Results are in diff/RESULTS.md, diff/results.json and diff/last_run.txt.
- **Fixes**, each with a regression test that fails on the old code; whole suites re-run green:
  - brain (py-1 to py-3): virtual_mcu core.py and __main__.py. 383 passed.
  - firmware (cpp-1, cpp-2): safety.cpp, motion.cpp, controller.h, controller.cpp. 78/78.
- **D**:
  - e2e/run_e2e_cpp.py; brain/e2e/run_e2e.py has --controller-url and --out, plus SimInputWorld
  - 5/5 passed on the first pass, USD 0.0038
- **E**:
  - README.md, run_all.sh (ran: ALL PASSED, 7 min 47 s), REPORT.md, VERIFICATION.md,
    PROTOCOL_ISSUES.md
  - dated sections appended to brain/VERIFICATION.md and firmware/VERIFICATION.md
- Model identifiers were redacted from e2e/transcripts. run_e2e_cpp.py does this automatically.

## In progress

- nothing

## Next (optional, not done)

- `run_diff.py --repeat 5` for timing statistics on T-1 and T-2
- protocol owners to decide I-1 to I-8; then align whichever side loses
- py-4 (virtual controller between-tick state update): needs a change that keeps LEASE-after-HELLO
  working
