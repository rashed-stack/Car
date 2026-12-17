# run alone 5 times, LANDING-MIND step 6 run-alone lines 1 and 3 (the two named 5 ms tests that failed in the proof), in fresh/robot
(cd brain && for i in 1 2 3 4 5; do python3 -m pytest -q -p no:cacheprovider "tests/test_round4_fixes4.py::test_r1_r2_the_hold_decision_and_the_list_check_on_5000_characters_are_fast" | tail -1; done)
(cd brain && for i in 1 2 3 4 5; do python3 -m pytest -q -p no:cacheprovider "tests/test_round4_fixes2.py::test_n1_the_check_on_5000_characters_stays_under_5_ms" | tail -1; done)
