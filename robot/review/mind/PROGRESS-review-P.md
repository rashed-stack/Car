# Progress review P (protocol+firmware)
- 2026-12-03 23:52Z started; private copy made at /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/review-mind/pf/robot
- 2026-12-03 23:53Z step1 reproduce: fw asan ctest 111/111 (docs say 108), fuzz/soak 0 violations; protocol pytest run
- 2026-12-04 00:00Z step2a limit chain: 9 limits.json plants caught (CRC pin), 12 gen_limits plants caught/stopped; 15 non-CRC plants: 5 survived (body pitch, wheel radius, pickup accel, tilt clear, ack deadline). tools in scratchpad/review-mind/tools
- 2026-12-04 00:03Z step3 timing probes (tests/test_review.cpp in private copy, SimHal review_hip_rate_cdps): tick 6/7/10 ms -> reflex sit never completes (hips stop short), joints stop short, STOP distance doubles at 10 ms, INTERNAL only >15 ms; slow hip servo -> ME cut with hips at 31.8 deg; arc 250+65deg/s -> 1440 ms
- 2026-12-04 00:16Z step4a mutation batch 1 (134 edits) done: tools/mut_results1.txt; build-fail ones to redo
- 2026-12-04 00:18Z step5 probes: encoder stuck defeats travel cap (1975 mm), tall-while-moving hips start at 244 mm/s, boundary sweep 1180 frames ASan clean
- 2026-12-04 00:22Z step6 mutation batch 2 done (tools/mut_results2.txt), protocol ref_codec mutations 8/8 caught, fuzz 3 new seeds ASan clean; writing findings
- 2026-12-04 01:42Z after restart: re-ran key probes (P-01..P-04 reproduce), builders' 111/111 still pass; findings file final; no background jobs; spend USD 0.00
