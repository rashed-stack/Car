# Fixes: brain and app (2026-12-04)

Scope: `robot/brain` (the app layer is `robot/brain/risha_brain/app`; there is no `robot/app`). Findings
B01-B06, B08-B24 and S3, S6, S7, S9, S10, S12, S13, S14, S17, S18, S19. Nothing outside `robot/brain` was
edited except the review files in `robot/review/mind`. No commit was made.

## In short (for the founder)

- "Stop" now stops everything, including the background helper, in any of several languages; the helper
  can no longer move the body at all.
- With the home network down Risha answers offline at once instead of waiting 12 s on every sentence.
- The USD 30 monthly cap is kept on disk, so a restart no longer resets it; the 80 % warning is spoken and
  written for the owner.
- Paying is refused by exact tool name and by words in several languages; sending, deleting and unknown
  tools are asked first. Guests get no sensitive house tools.
  > **Correction, 2026-12-04 (FIXES-leftovers-brain.md item a):** the sentence above was wrong when written. The
  > re-check found that a guest could still use door locks, the alarm and the garage through house-control tools
  > (B07, S4: 7 of 7 such tools allowed). Proposal Q25 is now implemented in the brain: security devices are
  > owner-only and asked every time, a house tool that cannot be classed takes the stricter class, and a guest
  > keeps only lights, scenes, media and heating. The old text is kept as it was.
- A remote session cannot switch off the violet light, and the camera stays off for it; owner mode is now
  always treated as remote.
- The demo page needs a secret token and refuses other web sites.
- Head moves stay inside the revision B head's safe pitch range (-20 to +22.5 deg).
- Memory files are private (0600), codes and passwords are not remembered, "forget" matches whole words
  and keeps an undo copy for 30 days.
- The install is pinned: one Agent SDK version, every package checked by its sha256.
- Six design questions went to the spec owners as proposals Q13-Q18; the program names them in its log at start.

## Figures of this run (2026-12-04)

- Full brain suite, three runs in place: 616 passed each time (112-113 s; load 0.96, 1.40, 1.36). The figure
  in README.md and VERIFICATION.md is written by `scripts/doc_counts.py` from run 3, and `--check` exits 0.
- The 21 protocol scenarios over TCP against the virtual controller, three runs: 21 of 21 each (load 1.1-1.3).
- Timing (`examples/measure_latency.py 10`, load 1.22): voice acknowledgement to controller acceptance median
  0.76 ms, max 1.37 ms (budget 150 ms); heartbeat age max 50 ms (rule 80 ms).
- Quickstart: exit 0.
- Mutation proof: 18 of 18 removed rules caught (table at the end).
- Real-model spend in this task: USD 0.0032 (photo and guest end-to-end, 2 of 2 passed). Budget USD 0.50.

For a person using the robot: every safety and privacy rule the review named now has a test that fails if
the rule is taken out, and the whole test set passes three times in a row.

## Per finding

Proof method for every row: the named tests pass on the fixed code (full-suite figures above) and were run
against a copy of the old code (git HEAD 6e0c314, brain unchanged since) in the scratch folder:
`python3 -m pytest -q tests/test_fix_review_app.py tests/test_app_demo.py tests/test_app_mcp_stdio.py` ->
`84 failed, 9 passed`. The 9 that pass on the old code are 4 controls (checkout, pay, complete_purchase
refused, send_email asked) and 5 rules the old code already had but nothing tested (S03, B21 x2, S13 x2);
for those, a mutation run (each rule removed in a copy, full suite run) shows the new tests now catch the
removal (table "Mutation proof" below).

| ID | What changed | Proof (new code passes; old code result) | Not done |
|---|---|---|---|
| B01 | A local stop cancels the background worker first; the worker gets a body server with only `task` and `status` (its hook refuses motion); model loss cancels it too; a cancelled worker says nothing and its cost is still counted | `test_b01_*` (3): old 3 failed | |
| B02 | Stop words match anywhere in the sentence ("please stop", "stop please", "wait"), plus stop phrases and Arabic words with a joined prefix; a barge-in halts the wheels before anything else | `test_b02_*` (7): old 7 failed | Other languages beyond the listed words |
| B03 | Offline: the app answers with offline intents at once and starts a reconnect loop; it goes back online only when a network probe (TCP to the proxy or API host) answers | `test_b03_*` (2): old 2 failed | |
| B04 / S6 | The spend meter is kept in `<state>/spend.json` (atomic write, 0600); a corrupt file caps the meter | `test_b04_*` (2): old 2 failed | |
| B05 | Background cost is counted at once; `delegate` and deep thinking check the cap first; the 80 % warning is spoken, logged and written to `owner_notices.jsonl`, also when one call jumps past the cap | `test_b05_*` (2): old 2 failed | No phone push (nothing to send it with) |
| B06 / S3 / S10 | Exact-name connector table (allow / confirm / never); money words and phrases in several languages, camelCase split; unknown outside tools asked for the owner, refused for guests; unknown built-ins refused | `test_b06_*` (37 cases): old 33 failed, 4 controls passed | Proposal Q17 (who edits the table) |
| B08 | `forget` is asked first (table: confirm), matches whole words of 3+ letters, never timestamps; several matches are listed, not deleted; an undo copy is kept 30 days | `test_b08_*`: old failed | |
| B09 | The question names the recipient and the first 8 words of the content; any no or negation is no; a question back or more than 4 words is not an answer; the robot's own echo and a yes during the question are ignored | `test_b09_*` (13): old 13 failed | |
| B10 | One voice rule (`Policy.speech_voice`) for the app and the reflexes: quiet-hours style and volume inside quiet hours | `test_b10_*`: old failed | |
| B11 / S7 | During a remote session every light request stays steady violet; disclosure is marked only once the lights are on, retried every 1 s; look-at-person and go-to-pad need the camera | `test_b11_*` (2), `test_policy.py::test_policy_in_front_of_the_tools` (light refused in a session): old 3 failed | |
| B12 / S18 | Owner mode treats every session as remote (announcement, violet, camera off) unless `--local-console`; the server refuses a serial controller, `.mcp.json` points at `tcp://127.0.0.1:27182`; OWNER_MODE.md corrected | `test_owner_mode_discloses_and_never_opens_the_serial_port`, `test_owner_at_the_robot_console_is_not_a_remote_session`, `test_stdio_server_lists_and_calls`: old 3 failed | `bodyd` and a real crest in owner mode (Q18); on a robot owner mode has no body until `bodyd` exists |
| B13 / S9 | Demo: random token, loopback Host only, Origin checked, POST must be JSON, 64 KB limit, 403 otherwise; loopback bind only; a temporary memory folder by default; the model only with `--model` | `test_viewer_refuses_cross_site_and_tokenless_requests`, `test_viewer_server_and_replay_export`: old 2 failed | |
| B14 | H2 kept in -20..+22.5 deg while the spec is revision B: `move_joints` clamp, clip normalisation, look, the built-in working expression (-25/-28 -> -18/-20) | `test_b14_*`, `test_body.py::test_look_clamps_to_the_reported_soft_range`: old 2 failed | The spine's knock pose (H2 32 deg) is outside: proposal Q16, warned on every knock; `persona/expressions.json` (not this package) still has -25/-28 frames, which the brain does not play |
| B15 | Clip dry run checks the envelope on every frame and refuses the clip, naming the frame | `test_b15_*`: old failed | |
| B16 | The e2e photo check requires the policy's own refusal (`camera_unavailable` in the audit log, and a forced `see` through the app's hook); the guest check is split into the outcome (nothing saved, Risha says the owner must unlock) and a forced `places name_here` through the hook (`owner_only_op`) | `tests/test_fix_e2e_checks.py` (2): pass; each fails on a planted "allow"; old 2 failed | Real model, 2026-12-04: photo and guest both passed with the new checks (USD 0.0032; the model refused by itself, and the forced calls were denied by camera_unavailable and owner_only_op). The committed `e2e/REPORT.md` was not rewritten (the run wrote to a scratch folder); the other eight scenarios were not re-run. |
| B17 / S12 | With the developer switch, Bash, Write, Edit, NotebookEdit, KillShell are asked each time (rule developer_confirm); calls naming the key file, key variables or printing the environment are refused (rule secret); a guest session offers no built-in tools | `test_b17_*` (2), `test_policy.py::test_owner_tools_money_and_developer_switch`: old 2 failed, 1 passed (the S03 rule existed; now mutation-guarded) | Key isolation (separate user or gateway token): proposal Q15 |
| B18 / S14 | Product mode lists a skill from `~/.claude/skills` only if the owner approved exactly its files (sha256); `install_skill` dry-runs clips and is asked first; `play` refuses clips from unapproved skills; skill descriptions and memory are quoted as data; codes and passwords are not remembered; people's notes are not put in the prompt | `test_b18_*`, `test_s14_*`: old 2 failed | |
| B19 | Memory files 0600 and folder 0700; journal days older than 365 tidied; audit log on disk in product mode, 0600, rotated at 1 MB (3 kept), 90 days | `test_b19_*` (2): old 2 failed | Figures are proposal Q13 |
| B20 | `turn_timeout_s` stops a hung turn (interrupt, stop the body, new session, say so); `reconnect_after_s` paces the reconnect loop | `test_b20_*`: old failed | |
| B21 | Lock clears confirm grants; hook output without a decision is a deny (both already in the code, now tested) | `test_b21_*` (2): old 2 passed (rules existed); mutation run kills both removals | |
| B22 | `scripts/doc_counts.py` writes the suite figure into README and VERIFICATION from the run's summary line; `--check` fails on a stale figure or a missing marker | `tests/test_doc_counts.py` (4) pass; on the old documents `--check` exits 1 (no marker) | |
| B23 | `look` reports the angles reached, then "asked yaw X, pitch Y" | `test_b23_*`: old failed | |
| B24 | Not changed: proposal Q14 (needs a decision); logged by name at start | `tests/test_open_proposals.py` (3); old: collection error (module missing) | The behaviour itself |
| S13 | The five unguarded rules (no session persistence, no settings from disk, clip containment, forget minimum, yes-after-no) now have tests | `test_s13_*` (2) + B08/B09 tests; old: S13 tests passed (rules existed); mutation run below | |
| S17 | pyproject pins `claude-agent-sdk==0.2.172`, `mcp==2.3.0`; `requirements-robot.lock` (31 wheels, sha256, Linux 64-bit ARM, Python 3.11); RUN_ON_ROBOT.md installs with `--require-hashes` from a tag | `tests/test_dependency_pins.py` (3): old 3 failed (no lock, `>=0.2`); `pip download --require-hashes` accepts the lock, refuses a copy with one planted wrong hash (`THESE PACKAGES DO NOT MATCH THE HASHES`) | Signed tags (no signing set up); the lock was not installed on a Pi |
| S19 | The audit log keeps memory tool inputs and results only as their length | `test_s19_*`: old failed | Persona copies outside this package not checked |

Firmware alignment (done first): the virtual controller now follows firmware fixes P-13 (a posture that
moves the hips while driving brakes first; hips start only at rest) and P-17 (cliff back-off at the reverse
cap in force). `tests/test_fix_firmware_alignment.py`: old 2 failed, new 2 passed. The protocol is
unchanged (no protocol fixes file exists). Integration must re-run its differential test, because the
virtual controller changed.

Tests changed on purpose (none loosened): `test_policy.py` (Bash with the switch now asks; the remote
light is refused; owner table used where an unknown tool would now be asked), `test_body.py` (the look
clamp expects -20, tighter than -28), `test_app_demo.py` (requests carry the token), `test_app_mcp_stdio.py`
(`see` refused, status says "remote session").

## Mutation proof

Each guarded rule was removed, one at a time, from a copy of the fixed `robot/brain`, and the whole suite
was run against it (`mut/run_mut.py` in the scratch folder, `pytest -x`, stops at the first failure). A
clean baseline must pass first; a run with no test count is marked invalid, not caught. Two sittings:
P24, S02, S03 (baseline 609 passed, load 1.06); the other 15 (baseline 616 passed in 112 s, load 1.0 at
the end, 2026-12-04 04:42-04:59 UTC). The baseline grew because tests were added between the two copies.

| Mutant (rule removed) | Result | First failing test |
|---|---|---|
| P24 lock keeps confirmation grants | caught | `test_b21_lock_clears_confirmation_grants` |
| S02 hook output without a decision accepted | caught | `test_b21_hook_output_without_a_decision_is_a_deny` |
| S03 built-in tools offered to any role | caught | `test_b17_s03_guest_session_offers_no_builtin_tools_even_with_the_switch` |
| S13a no-session-persistence removed | caught | `test_s13_session_options_keep_nothing_on_disk_and_load_no_settings` |
| S13b settings loaded from disk | caught | same test |
| S13c clip folder containment check removed | caught | `test_s13_symlinked_clip_outside_the_skill_folder_is_refused` |
| S13d forget minimum 3 -> 1 letters | caught | `test_b08_forget_does_not_match_timestamps_and_lists_several` |
| S13e "yes" checked before "no" | caught | `test_b09_answer_parser[that's not ok]` |
| S05 background spend not counted | caught | `test_b05_background_cost_is_counted_and_capped_delegate_is_refused` |
| B10 product voice ignores quiet hours | caught | `test_b10_quiet_hours_lower_the_product_voice_and_reflex_speech` |
| B01 stop leaves the background worker running | caught | `test_b01_stop_cancels_the_background_worker_before_it_moves` |
| B11 light off ends the violet | caught | `test_b11_remote_session_light_cannot_be_turned_off_and_disclosure_needs_the_lights` |
| B06 unknown outside tools allowed for the owner | caught | `test_b06_send_delete_and_unknown_names_ask_the_owner[mcp__weird__doTheThing]` |
| B03 offline goes back to the model each time | caught | `test_b03_network_down_offline_answers_at_once_and_says_the_notice_once` |
| B20 no turn timeout | caught | `test_b20_turn_timeout_stops_a_hung_tool` |
| B15 no envelope check in the clip dry run | caught | `test_b15_clip_leaving_the_envelope_is_refused` |
| B18 unapproved skills listed | caught | `test_b18_unapproved_or_changed_skills_are_not_listed_and_install_is_checked` |
| S12 key file reachable with the developer switch | caught | `test_b17_developer_switch_asks_per_command_and_never_reaches_the_key` |

18 of 18 caught. Before the fixes, the review found S05, S03, P24, S02 and the five S13 rules surviving.

## Not done

- Nothing was run on hardware or on a Pi; the pinned lock file was checked with `pip download --require-hashes`, not installed on a robot.
- The full ten-scenario real-model run was not repeated (only photo and guest).
- Design questions left to the spec owners: proposals Q13-Q18 in `SPEC_CHANGES_PROPOSED.md`, logged by name at every start.
- B24 (slow pace fixed at 125 mm/s when the cap drops mid-move) is not changed in behaviour; it waits on Q14.
- No phone push for the 80 % spend warning (there is no phone channel yet); it is spoken and written to `owner_notices.jsonl`.
- Integration must re-run its differential test, because the virtual controller changed (P-13, P-17 alignment).
- `persona/expressions.json` still holds head pitch -25/-28 frames; that file belongs to the persona package.
