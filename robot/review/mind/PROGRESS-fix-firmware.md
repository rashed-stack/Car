# Progress: fix firmware findings (P-01, P-02, P-04..P-08, P-11..P-19, S2)

- 2026-12-04 03:20Z started; no FIXES-protocol.md exists (protocol fixer made no changes to regenerate); old firmware snapshot at scratchpad/review-mind/fix-firmware/old (git HEAD 6e0c314, firmware unmodified)
- 2026-12-04T03:30Z core fixes P-01,P-02,P-04,P-07(switch),P-13,P-14(stale),P-15,P-17 and chip main/CMake (P-05,P-16,S2,brown-out) written; tests/test_fixes.cpp 37/37 pass; ctest 111 old tests pass
- 2026-12-04 old-core proof: new tests + new sim against old core sources (tx_peek shim only): 12 of 149 fail (P-01 x4, P-02 x2, P-04 x2, P-07 per-pose, P-13, P-14, P-17); log /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-mind/fix-firmware/oldcore_ctest.txt
- 2026-12-04 mutations: 40 runs, results /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-mind/fix-firmware/mut/results.txt; all P-06/P-07/P-08/P-11/P-13/P-14/P-02 rows CAUGHT; 2 single-layer P-17 edits survive (masked by the other layer), combined edits CAUGHT
- 2026-12-04 chip: final image check passes (text 109,020 B, bss 13,184 B); old image fails new check with 10 forbidden symbols; check regex fixed to stay on one line; DEV image keeps start_dev_hip and passes with DEV_BUILD only; P-16 new build regenerates headers on spec.json touch, old does not; P-19 planted decoder faults caught by new fuzz, old fuzz test passes
- 2026-12-04 ASan Debug ctest 149/149 (28.4 s); fuzz+soak alone both builds pass; tick wall time new mean 1.43-1.55 us vs old 1.46-1.51 us (3 runs each, load ~2.1)
- 2026-12-04 run_scenarios 21/21 and --repeat 3 63/63 on new host (load 1.0-2.0); host_smoke passed
- 2026-12-04 P-18: RISHA_STOP_SENSE_NC option (pin_map.h, rp2350_hal.cpp, CMake); both images build and pass check_image; IRQ edge test differs (bit 2 fall vs bit 3 rise) in disassembly; no bench test
- 2026-12-04 wrote review/mind/SPEC_CHANGES_PROPOSED.md Q1-Q12
- 2026-12-04 P-12: tools/make_figures.py writes VERIFICATION.md figure block (101 lines); --check passes on file, fails (rc 1) on a planted stale figure; README and VERIFICATION rewritten from this run
- 2026-12-04 docs: SPEC_ISSUES B-11/B-15 corrected, B-16..B-19 added; SAFETY_CASE rows 1,3,6,8,9,12,28,30,32,34,35 updated, rows 37-39 added, known risks 2,4,6,9 updated, 10-11 added
- 2026-12-04 P-14 chip: cliff readings numbered only on a successful read (rp2350_hal.cpp); chip images rebuilt (flash 109,044 B), check passes
- 2026-12-04 wrote review/mind/FIXES-firmware.md; final suites: Release 149/149, ASan 149/149; make_figures --check match; done
