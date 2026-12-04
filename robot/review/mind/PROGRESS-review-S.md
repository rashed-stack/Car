# Progress: review S (security and privacy)
- 2026-12-04 01:44 started; private copy made at scratchpad/review-mind/sec/robot (tar copy)
- 2026-12-04 01:58 reproduced brain tests: 510 passed in 55.8 s (README says 508); policy probe of 36 tool names done
- 2026-12-04 02:05 confirmed: demo server unauthenticated unlock (curl), owner-mode MCP has no remote-session handling (mcp probe), spoken confirmation names no recipient (confirm_probe), spine ELF has USB reset-to-BOOTSEL; 5 real-model scenarios USD 0.0071
- 2026-12-04 02:20 confirmed: spend total not persisted (resets on restart); remote-session light can be switched off; audit keeps forgotten memory; mutation run in progress
- 2026-12-04 02:45 mutation run done: 22 mutants, 17 killed, 5 survived (no-session-persistence, setting_sources, clip root check, forget min length, confirm no-precedence)
- 2026-12-04 02:52 firmware host build + ctest 111/111 passed (load 6.6); build dir removed
- 2026-12-04 03:00 findings file written (S1-S22)
