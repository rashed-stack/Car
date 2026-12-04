# Progress: round 3, part AUDIT (independent)
Spend limit USD 1.50. Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r3/audit/
## Step 0 (started 2026-12-04): read r8 REPORT.md, PROGRESS-measure/write/tune/baseline.
## Step 1 (done): recompute from raw files (scratch recompute.py, sub45.py): r8 137/228, t1 67, t2 70, both 57/34/23,
   r7b 94/144, tuning figures all match. 228 r8 files carry sha 34384011...; no stored-vs-recomputed mismatch.
## Step 2 (done): run_r8.py --check OK; manifest sha 261d27eb OK; scenario files 07:31 < first result 08:21:42.
   run_r7b.py --check FAILS (7 character files changed by tuning; kept copies in prompt_history match).
## Step 3 (done): 5-word overlap (scratch leak.py, leak.txt): no turn-text overlap; rubric overlaps are generic or
   present in baseline/r7. No sign of r8 read by tuner (atime unusable: relatime).
