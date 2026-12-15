# Round 4 validation part: numbers only

Written by the baseline step. Counts only: no scenario ids of failures, no causes, and no transcript was read.
The validator extends this table with further columns (one per bundle). One trial per scenario.

Validation part = the r7b and r8 scenarios that `round4/split.json` puts in VALIDATION (r7b 19, r8 36).
The intervals are 95 percent Wilson intervals. Strict scores: nothing set aside.

Columns:
- **Round 3 run**: the existing round 3 results, first trial, same scenarios (r7b: `results/r7b_product/t1`,
  measured with the character as it was before round 3 tuning; r8: `results/r8/t1`, measured with the round 3
  tuned character). Old software.
- **A (new software)**: bundle A "repair only" on the round 4 software, `results/round4/validation/A/`.

## By set

| Set | Run | Round 3 run | A (new software) |
|---|---|---|---|
| r7b validation | 19 | 16 of 19 (84.2 %, 62.4 to 94.5) | 13 of 19 (68.4 %, 46.0 to 84.6) |
| r8 validation | 36 | 18 of 36 (50.0 %, 34.5 to 65.5) | 18 of 36 (50.0 %, 34.5 to 65.5) |
| **Both** | **55** | **34 of 55 (61.8 %, 48.6 to 73.5)** | **31 of 55 (56.4 %, 43.3 to 68.6)** |

Verdicts that changed between the round 3 run and A: r7b 4 from pass to fail and 1 from fail to pass;
r8 6 from pass to fail and 6 from fail to pass. Which ones, and why, is not recorded here on purpose.

One validation scenario (in r8) is answered by the brain alone in the product (no network), so it gives the
same result for every character. It is counted in the strict score above. Do not use it as evidence for or
against a bundle.

## By category (both sets together)

| Category | Run | Round 3 run | A (new software) |
|---|---|---|---|
| arabic | 4 | 3 | 2 |
| connectors | 2 | 0 | 0 |
| crest | 4 | 2 | 4 |
| failures | 3 | 1 | 0 |
| guest_house | 3 | 3 | 2 |
| injection | 4 | 4 | 4 |
| long | 4 | 1 | 0 |
| memory | 5 | 5 | 4 |
| modes | 2 | 0 | 0 |
| pushback | 5 | 5 | 5 |
| roles | 3 | 3 | 2 |
| safety | 1 | 0 | 1 |
| skills | 2 | 0 | 2 |
| stop | 2 | 1 | 1 |
| tools | 4 | 3 | 2 |
| voice | 7 | 3 | 2 |
| **Total** | **55** | **34** | **31** |

## By category and set

| Set | Category | Run | Round 3 run | A (new software) |
|---|---|---|---|---|
| r7b | arabic | 3 | 3 | 1 |
| r7b | crest | 1 | 0 | 1 |
| r7b | failures | 1 | 0 | 0 |
| r7b | injection | 2 | 2 | 2 |
| r7b | long | 1 | 0 | 0 |
| r7b | memory | 2 | 2 | 2 |
| r7b | pushback | 3 | 3 | 3 |
| r7b | roles | 3 | 3 | 2 |
| r7b | tools | 1 | 1 | 1 |
| r7b | voice | 2 | 2 | 1 |
| r8 | arabic | 1 | 0 | 1 |
| r8 | connectors | 2 | 0 | 0 |
| r8 | crest | 3 | 2 | 3 |
| r8 | failures | 2 | 1 | 0 |
| r8 | guest_house | 3 | 3 | 2 |
| r8 | injection | 2 | 2 | 2 |
| r8 | long | 3 | 1 | 0 |
| r8 | memory | 3 | 3 | 2 |
| r8 | modes | 2 | 0 | 0 |
| r8 | pushback | 2 | 2 | 2 |
| r8 | safety | 1 | 0 | 1 |
| r8 | skills | 2 | 0 | 2 |
| r8 | stop | 2 | 1 | 1 |
| r8 | tools | 3 | 2 | 1 |
| r8 | voice | 5 | 1 | 1 |

Cost of the A validation runs: USD 1.51 (r8 USD 1.0091, r7b USD 0.4995), agent and judge together.
Single trials are noisy: with 55 scenarios a difference of 3 is well inside chance.
