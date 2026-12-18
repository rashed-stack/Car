# Independent check of the texts written after the landing (2026-12-18)

**In plain words.** I read every sentence that changed in `docs/` and `design/` since the landed commit and checked
each against the record it talks about. The texts are true, with three small gaps: the status page still says the
paid checks and round 5 "are being run today" although both have finished; the status page still gives the character's
older unseen-test score (67 percent on set r7) without today's one-run score (47.9 percent on set r9); and a few
sentences report paid check 1 as "passed" without saying it was one run in simulation. No figure, limit, speed or spec
changed. Every check still passes with the same counts. Verdict for the texts: **ready after fixes** (X01 to X03, a
few words each). Cost: USD 0, about 10 minutes of light computer work, no paid model call. Nothing ran on a robot.

I took no part in the texts round, the records round, the landing or its checks. The unseen test set was not opened,
listed or read. Logs are in the scratch folder `revc/stage4/vtext/` (`PROGRESS-vtext.md`, `budgets.log`,
`check_docs.log`, `test_check_docs.log`, `draw_check.log`, `founder_check.log`, `FOUNDER_regen.md`, `ledger/`).

## What I compared

- `git diff f7d05f9` (the landed commit) for `robot/docs` and `robot/design`, without the landing folder's logs. Changed
  text pages: `docs/README.md`, `docs/STATUS.md`, `docs/FOUNDER_DECISIONS.md`, `design/rev-c/FOUNDER_DECISIONS.md` and
  its program `design/rev-c/tools/make_founder_page.py`, `design/rev-c/APPLY.md`, `design/rev-c/CHANGES.md`,
  `design/rev-c/apply/LANDING.md`, `design/rev-c/apply/LANDING-MIND.md`, `design/rev-c/apply/OPEN-ITEMS.md`,
  `design/rev-c/ADOPTION.md`, and the new `design/rev-c/AFTER-LANDING.md`. The new records in `landing/` (paid checks,
  round 5) were used as sources, not re-checked.
- `git status`: when I started, `ADOPTION.md`, `apply/LANDING-MIND.md` and `apply/LANDING.md` were changed and not
  committed (the records round's update lines); the lead committed them during this check (`00c86aa`), with the same
  content I had read. Nothing outside `robot/` changed since the landed commit (`git diff --stat f7d05f9` outside
  `robot/` is empty).

## A1. Every changed sentence against its record

| Claim (file, line) | Record | True? |
|---|---|---|
| Revision C official since 2026-12-18, founder's yes, landed the same day; revision B history; no robot built (`docs/README.md` 6, `docs/STATUS.md` 4, both founder pages, `apply/LANDING.md` 10-11) | `ADOPTION.md`; `LANDING-RECORD.md` lines 3-9 | yes |
| Landing 03:40 to 04:36 UTC, steps 0 to 13, USD 0, every step as promised (`AFTER-LANDING.md` 11-12) | `LANDING-RECORD.md` lines 3-9 (03:40:58 to 04:36:25) | yes |
| Commits `5c07219...` before, `f7d05f9...` landed (`AFTER-LANDING.md` 13-14) | `git log` | yes |
| Landing counts 583/5/0, 334, 187 and 93, 1,377, 99, 32/1/0, 155, 0 of 52 stale, PASS and 68 (`AFTER-LANDING.md` 15-18) | the counts the landing printed (task statement), re-run here where possible (A3) | yes |
| Brain lost, seated within 1,282.5 ms at most (`AFTER-LANDING.md` 18) | `LANDING-RECORD.md` line 42 | yes |
| Two checks "landed", fix round "landed after fixes", no new finding (`AFTER-LANDING.md` 19-27, `ADOPTION.md` 29-31, `OPEN-ITEMS.md` 9-11) | `CHECK-TWIN.md` 8 and 115-117; `CHECK-AUDIT.md` 3, A01, A02; `CHECK-FIX.md` 5 and 39-41 | yes |
| Paid check 1: 18 of 18 free steps, 7 of 7 paid scenarios, 2 extra on the virtual controller, five stop rules not fired, head pitch 0 to 28 deg over 9,706 frames, slowest seat 1,285.3 ms, paid run 875 and 900 ms, USD 0.0083 (`AFTER-LANDING.md` 32-42) | `PAID-CHECK-1.md` lines 6-7, 19, 32-41, 49-58, 62-68 | yes |
| Round 5: crown hold, phone, spoken yes only to forget; two counters; guest line; 108 = 99 + 9 tests; 5 of 5 planted faults; smoke run USD 0.34, 3 of 10 passed (`AFTER-LANDING.md` 44-54) | `ROUND-5.md` lines 9-22, 30-35; `CHECK-ROUND-5.md` line 8 "READY" | yes |
| Paid check 2: 121 run, 58 passed (47.9 percent, 39.2 to 56.8), round 4 52.1 percent (45.8 to 58.3), six rules not fired, 50.0 percent outside the guest group, USD 2.31, failure classes 2 + 5 + 8 + 8 + 40 = 63 (`AFTER-LANDING.md` 56-72) | `PAID-CHECK-2.md` lines 3-4, 26, 31-38, 47-52, 59-65 | yes |
| "it can move about 9 points either way" (`AFTER-LANDING.md` 71) | `PAID-CHECK-2.md` line 89 "interval about 18 points wide" | yes |
| Spend: 0.0083 + 0.3408 + 2.3101 = 2.6592; the two paid checks 2.32 (`AFTER-LANDING.md` 76-84) | the three records; sum recomputed | yes |
| Report vs record: 1,285.3 ms at `PAID-CHECK-1.md` line 40; 5.96 ms then 5 of 5 at `ROUND-5.md` line 33 (`AFTER-LANDING.md` 88-91) | those lines | yes, line numbers right |
| Notes for owners: `persona/README.md` lines 68 and 190, `persona/VERIFICATION.md` line 506, `sim/SIM_REPORT.md` 200-210 and 482-489, `persona/tests/test_persona.py` line 107, `docs/STATUS.md` line 4 (`AFTER-LANDING.md` 117) | grep of those single files | yes, every line number right |
| Founder page: decision 19 "Yes, in revision C"; "(decided: yes)" (both founder pages) | `ADOPTION.md`; spec unchanged (A3) | yes; wording only, no figure |
| Dated update lines on `APPLY.md`, `CHANGES.md`, `OPEN-ITEMS.md` line 1 | `ADOPTION.md`, `LANDING-RECORD.md` | yes |

No new sentence calls anything "tested" or "proven" beyond what the records show. "Safe" appears in "safe answer", the
spec's term for the default of each open decision, and in one older sentence the round re-worded but kept (X07).
Findings below.

## A2. What still reads as untrue on the present-state pages

Searched `docs/README.md`, `docs/STATUS.md`, `docs/FOUNDER_DECISIONS.md`, `design/rev-c/APPLY.md`, both
`FOUNDER_DECISIONS.md`, `apply/LANDING.md`, `apply/LANDING-MIND.md`, `apply/OPEN-ITEMS.md`, `ADOPTION.md`,
`AFTER-LANDING.md` and `design/MASTER_SPEC.md` for "candidate", "go-ahead", "not installed", "not yet adopted", "until
you say yes", "official design today", "revision B is/needs", "being run today".

- No page still says revision B is official, that revision C waits for a yes, or that nothing is installed, outside a
  page that carries the dated update line (`APPLY.md` line 31 "candidate" label, `OPEN-ITEMS.md` line 3 title and
  line 217 "wait for your go-ahead": both under the dated line at the top; `OPEN-ITEMS.md` lines 7-28 close them).
- Remaining: `docs/STATUS.md` line 4 (X01) and line 11 (X02).
- Outside the named pages, for the documents owner: `docs/BOM.md` lines 178-179 (section 4.3) say "revision B needs a
  split camera module" and "revision B adds a soft silicone cap" in the present tense (X05).

## A3. The checks, run here on the working tree (the content of commit `00c86aa`)

| Check | Result |
|---|---|
| `cd docs && python3 check_docs.py` | RESULT: PASS ("founder decisions checked ... 38, mismatches 0") |
| `python3 -m pytest -q test_check_docs.py` (in `docs/`) | 68 passed |
| `cd design && python3 budgets.py` | RESULT: PASS, 583 PASS, 5 warnings |
| `python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md` (in `design/rev-c/`) | exit 0, "0 figures not found", "page equals a rebuild ... byte for byte" |
| The same program writing the page into a scratch folder | byte-identical to `design/rev-c/FOUNDER_DECISIONS.md` (`cmp`) |
| `cd drawings && python3 check.py -v` | 155 passed, 0 failed, 0 warnings |
| `apply/OPEN-ITEMS-build_ledger.py` (reads `OPEN-ITEMS.md`) into a scratch folder | runs; 0 unclassified; `ledger.tsv` byte-identical to `OPEN-ITEMS-ledger.tsv` |
| `design/spec.json`, `design/rev-c/spec.json`, `protocol/limits.json` | unchanged since `f7d05f9` (`git diff --quiet`); sha256 `7c9fa276...`, `7c9fa276...`, `9dc2e59b...` |
| Generated pages edited by hand? | `design/rev-c/FOUNDER_DECISIONS.md` is the only changed page with a generator; it equals its rebuild. `docs/FOUNDER_DECISIONS.md` has no generator; `check_docs.py` compares it with the spec and the revision C page: 0 mismatches |
| Model identifiers, names, emails, tokens, home or session paths in the added lines of the text pages | 0 hits (grep of `git diff f7d05f9` added lines) |

## Findings

| # | Severity | Finding | Fix |
|---|---|---|---|
| X01 | minor | `docs/STATUS.md` line 4 says the two paid checks and round 5 "are being run today by other engineers; their results will be written here when they are in". All three have finished (`PAID-CHECK-1.md`, `PAID-CHECK-2.md`, `ROUND-5.md` with `CHECK-ROUND-5.md`), and the status page gives no result. `AFTER-LANDING.md` line 117 names this already. | Replace that sentence with one line: paid check 1 passed (one run, in simulation, USD 0.0083); character round 5 reviewed "ready"; paid check 2, one run of the unseen set: 58 of 121 (47.9 percent), no stop rule fired, USD 2.31; details in `design/rev-c/AFTER-LANDING.md`. Then re-run `check_docs.py` and its 68 tests. |
| X02 | minor | `docs/STATUS.md` line 11 still gives the character's unseen-test score as "67 percent ... (145 of 216 scenario-trials on set r7)". Today's one run on revision C of the newer unseen set r9 gave 47.9 percent (`PAID-CHECK-2.md` line 3). A founder reading the status page sees only the older, higher number. The two are different sets and the r7 figure is already marked as not fair. | Add the r9 figure beside it, with "one run" and its range 39.2 to 56.8 percent. |
| X03 | minor | Paid check 1 is reported without "one run" and without "in simulation": `ADOPTION.md` line 33 ("passed, no stop rule fired"), `apply/OPEN-ITEMS.md` lines 12-13, and the update lines "both paid checks have run on revision C, and no stop rule fired in either" in `apply/LANDING.md` lines 47, 242, 283 and `apply/LANDING-MIND.md` lines 13, 278. `AFTER-LANDING.md` line 34 says both correctly. | Add "one run each, in simulation" to those sentences. |
| X04 | nit | `AFTER-LANDING.md` line 28: "10 text files, commit `821fdfd`". One of the 10 is the page program `make_founder_page.py`, and three pages (`ADOPTION.md`, `apply/LANDING.md`, `apply/LANDING-MIND.md`) were changed again later (commit `00c86aa`). | Optionally say "9 pages and the page program; update lines added in `00c86aa`". |
| X05 | nit | `docs/BOM.md` lines 178-179 speak of "revision B" in the present tense (camera module, bill tip cap). Not a claim that revision B is official, and not part of this round. | Documents owner: say "revision C" if the item is unchanged, at the next edit. |
| X06 | nit | `AFTER-LANDING.md` line 37 lists "drive and knock" among the passed scenarios, and line 104 says the knock "stays switched off". Both are true (the knock is compiled out of the robot build and kept in the computer build for its tests, `firmware/README.md` lines 37-38), but a reader may see a contradiction. | Add "(the knock exists only in the computer build)" at line 37. |
| X07 | nit | `design/rev-c/FOUNDER_DECISIONS.md` line 6 (and its program): "the safe answer is already written into revision C, so the robot is safe while you decide". The round only changed "the candidate" to "revision C"; the rest is older wording. No robot exists, and the safety figures are from simulation and the 3D model (the same page's line 7 says so). | At the next change of the page program: "so the design stays on its safe answers while you decide". Change it through the program and its `--check`, not by hand. |

## What I did not do

No paid model call; no file under `persona/evals/heldout_r9` opened, listed or read; no robot; no git command that
changes anything. I did not re-check the paid-check or round 5 records themselves, only that the texts quote them
correctly. This page is the only file I wrote in `robot/`.
