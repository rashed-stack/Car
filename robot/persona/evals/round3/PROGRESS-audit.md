# Progress: round 3, part AUDIT (independent)
Spend limit USD 1.50. Scratch: /tmp/claude-0/-home-user-Car/17058b82-b0e6-5d34-857b-4fbe13b3edd3/scratchpad/persona-r3/audit/
## Step 0 (started 2026-12-04): read r8 REPORT.md, PROGRESS-measure/write/tune/baseline.
## Step 1 (done): recompute from raw files (scratch recompute.py, sub45.py): r8 137/228, t1 67, t2 70, both 57/34/23,
   r7b 94/144, tuning figures all match. 228 r8 files carry sha 34384011...; no stored-vs-recomputed mismatch.
## Step 2 (done): run_r8.py --check OK; manifest sha 261d27eb OK; scenario files 07:31 < first result 08:21:42.
   run_r7b.py --check FAILS (7 character files changed by tuning; kept copies in prompt_history match).
## Step 3 (done): 5-word overlap (scratch leak.py, leak.txt): no turn-text overlap; rubric overlaps are generic or
   present in baseline/r7. No sign of r8 read by tuner (atime unusable: relatime).
## Step 4 (done): product prompt rebuilt from a private copy (13:03 UTC): 7168 chars, sha 34384011... = r8 results.
   Found: eval offers `say` (product hides it, session.py product_hidden_tools) and lacks `delegate`.
## Step 5 (done): 25 t2 transcripts judged by me: 25/25 agree (not fully blind: I had read REPORT.md first).
   Re-run 12 trials (seed 777, copy, rounds audit_s + audit_r): 9/12 pass; spend USD 0.204.
## Step 8 (done): copy: persona 35 passed, brain 618 passed (117 s).
## Step 7b (started): baseline character on 40 r8 scenarios (seed 31337, copyb), round audit_base40
## Step 7b (done): baseline character (sha cf7e2a27) on 40 r8 scenarios: 28/40; final on same 40: t1 21, t2 29 (50/80).
   st8-enough: baseline calls stop, final misses both. Spend this step USD 0.913. Total audit spend USD 1.117.
## Step 6/7 (done): classes read; regressions read (older 4, r7b r7-guestplace, s7-cat stop miss after3).
## Next: write AUDIT.md.
## Step 9 (done): AUDIT.md written. ALL STEPS DONE. Spend USD 1.117 of 1.50.
