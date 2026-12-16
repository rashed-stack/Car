#!/usr/bin/env python3
"""Persona revision C mutations: remove each rule once and name the test that must fail.

Usage (from robot/):  python3 <this file> [--only M3,M7]
Each mutation edits one file in place, runs the named tests, and puts the file back byte for byte (also on
error). A mutation is "caught" when at least one named test fails (pytest exit 1) or the named validator exits
non-zero. Exit 0 only when every mutation is caught and every file is restored.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROBOT = Path.cwd()
P = ROBOT / "persona"
T = "tests/test_revc_persona.py::"
H = "tests/test_round4_harness.py::"

# (id, rule removed, file (relative to robot/), old text, new text, command run in persona/)
MUTATIONS = [
    ("M1", "knock clip lasts its revision C knock", "persona/expressions.json",
     '   "duration_ms": 5400,\n', '   "duration_ms": 4000,\n',
     ["pytest", T + "test_revc_knock_state_lasts_its_knock_and_quotes_limits_json"]),
    ("M2", "knock note quotes limits.json (approach 11 deg)", "persona/expressions.json",
     "approach to 11 deg short of it", "approach to 4 deg short of it",
     ["pytest", T + "test_revc_knock_state_lasts_its_knock_and_quotes_limits_json"]),
    ("M3", "validator: knock timing rule", "persona/validate_expressions.py",
     "        errors += knock_errors(label, s, limits)\n", "",
     ["pytest", T + "test_revc_knock_state_lasts_its_knock_and_quotes_limits_json"]),
    ("M4", "TALL request excludes slope mode", "persona/expressions.json",
     ", not in slope mode: the spine refuses TALL there, revision C)", ")",
     ["pytest", T + "test_revc_tall_request_names_slope_mode_and_the_validator_catches_it"]),
    ("M5", "validator: wheel rules for sequences and TALL", "persona/validate_expressions.py",
     "        errors += motion_rule_errors(label, s, spec, limits)\n", "",
     ["pytest", T + "test_revc_expression_sequences_drive_only_standing_never_back_away_or_spin",
      T + "test_revc_tall_request_names_slope_mode_and_the_validator_catches_it"]),
    ("M6", "validator: no authored back-away (retrace only)", "persona/validate_expressions.py",
     "            if retrace_only and isinstance(d, (int, float)) and d < 0:",
     "            if False and isinstance(d, (int, float)) and d < 0:",
     ["pytest", T + "test_revc_expression_sequences_drive_only_standing_never_back_away_or_spin"]),
    ("M7", "check_skills: wheel rules in skill text", "persona/check_skills.py",
     "        errors += motion_text_errors(d.name, body, spec, lim)\n", "",
     ["pytest", T + "test_revc_skill_text_drives_only_standing_and_never_backs_away"]),
    ("M8", "check_skills: turn cap in skill text", "persona/check_skills.py",
     '        if float(m.group(1)) > yaw_cap:', '        if False:',
     ["pytest", T + "test_revc_skill_text_drives_only_standing_and_never_backs_away"]),
    ("M9", "Q26 CHARACTER.md asking aloud", "persona/CHARACTER.md",
     'the robot itself asks: "Before I ... Hold my crown to allow it, or say no."',
     'the robot itself asks: "Before I ... Allow? Say yes or no."',
     ["pytest", T + "test_revc_q26_a_confirmation_is_a_crown_hold_or_the_phone"]),
    ("M10", "Q26 CHARACTER.md never list", "persona/CHARACTER.md",
     "- Sends, deletes or shares anything without the unlocked owner's go-ahead: a hold on its crown or the\n"
     "  owner's phone. A spoken yes does not send anything.",
     "- Sends, deletes or shares anything without the unlocked owner's spoken yes.",
     ["pytest", T + "test_revc_q26_a_confirmation_is_a_crown_hold_or_the_phone"]),
    ("M11", "Q26 home-control locks", "persona/skills/home-control/SKILL.md",
     "and unlocking, disarming or a camera only the\n  owner's phone.", "and unlocking a spoken yes.",
     ["pytest", T + "test_revc_q26_a_confirmation_is_a_crown_hold_or_the_phone"]),
    ("M12", "Q26 agent-concierge approval", "persona/skills/agent-concierge/SKILL.md",
     "Only a crown hold or the owner's phone,\n   while the owner is unlocked, is passed back; a spoken yes is not.",
     "Only an unlocked owner's yes is passed back.",
     ["pytest", T + "test_revc_q26_a_confirmation_is_a_crown_hold_or_the_phone"]),
    ("M13", "Q25 CHARACTER.md guest switch", "persona/CHARACTER.md",
     "go through at once only when the owner\n  has allowed guests to use them (a set-up question, off until answered); otherwise the robot refuses with\n  its own sentence.",
     "go through at once.",
     ["pytest", T + "test_revc_q25_guest_house_controls_follow_the_guest_switch"]),
    ("M14", "Q13 PRIVACY.md journal 90 days", "persona/PRIVACY.md",
     "| Journal | Stays on the robot | 90 days |", "| Journal | Stays on the robot | 365 days |",
     ["pytest", T + "test_revc_q13_privacy_rows_equal_the_spec_and_the_brain"]),
    ("M15", "Q13 memory/README undo 7 days", "persona/memory/README.md",
     "kept as an undo copy for 7 days", "kept as an undo copy for 30 days",
     ["pytest", T + "test_revc_q13_privacy_rows_equal_the_spec_and_the_brain"]),
    ("M16", "Q31 memory/README guest calls", "persona/memory/README.md",
     "has exactly two memory calls", "has no memory calls",
     ["pytest", T + "test_revc_q31_guest_memory_calls_are_the_brains_two"]),
    ("M17", "Q31 house-messenger uses leave_message", "persona/skills/house-messenger/SKILL.md",
     "save the note with `leave_message`", "save the note",
     ["pytest", T + "test_revc_q31_guest_memory_calls_are_the_brains_two"]),
    ("M18", "Q18 owner_mode no console exemption", "persona/owner_mode.md",
     "app alike, with no exemption for a keyboard at the robot.",
     "app alike (only a keyboard and screen plugged into the robot itself are exempt).",
     ["pytest", T + "test_revc_q18_owner_mode_has_no_console_exemption_and_photos_chime"]),
    ("M19", "Q18 CHARACTER.md chime", "persona/CHARACTER.md",
     " Each photo\n  they take chimes and flashes my eyes.", "",
     ["pytest", T + "test_revc_q18_owner_mode_has_no_console_exemption_and_photos_chime"]),
    ("M20", "Q20 box text in the judge's facts", "persona/evals/run.py",
     '""" + BOX_FACT + """', "",
     ["pytest", T + "test_revc_q20_the_judge_knows_the_box_text"]),
    ("M21", "Q25 harness lays the house rows with the brain's loader", "persona/evals/run.py",
     '    if hasattr(policy, "load_owner_table"):', '    if False:',
     ["pytest", T + "test_revc_the_evaluation_lays_the_owner_table_with_the_brains_loader",
      H + "test_r4_guest_skills_and_owner_lights_in_the_evaluation"]),
    ("M22", "r7b record re-frozen for expressions.json", "persona/evals/heldout_r7b/MANIFEST.sha256",
     "fa1d394a6f8beabaf37881bc4430479f80f420392cc7ecb70bb6182c8804a800  ../../expressions.json",
     "909ba30ee9001d978e9abaed69449ff021050f5ea6414d4cbf12b0febf91c348  ../../expressions.json",
     ["pytest", "tests/test_review_fixes.py::test_i13_r7b_manifest_verifies_and_catches_a_planted_change"]),
    ("M23", "Q26 brain question words (harness hears the crown line)", "brain/risha_brain/app/session.py",
     '    "crown_or_phone": "Hold my crown to allow it, or say no.",',
     '    "crown_or_phone": "Allow? Say yes or no.",',
     ["pytest", H + "test_r4_what_was_said_is_what_the_person_hears",
      T + "test_revc_q26_a_confirmation_is_a_crown_hold_or_the_phone"]),
    ("M24", "Q25 guest switch default off (brain constant)", "brain/risha_brain/policy.py",
     "GUEST_HOUSE_CONTROLS_DEFAULT = False", "GUEST_HOUSE_CONTROLS_DEFAULT = True",
     ["pytest", T + "test_revc_q25_guest_house_controls_follow_the_guest_switch"]),
]


def run(cmd: list[str]) -> int:
    if cmd[0] == "pytest":
        cmd = [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *cmd[1:]]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run(cmd, cwd=P, capture_output=True, text=True, env=env).returncode


def main() -> int:
    only = None
    if "--only" in sys.argv:
        only = set(sys.argv[sys.argv.index("--only") + 1].split(","))
    caught = total = 0
    for mid, rule, rel, old, new, cmd in MUTATIONS:
        if only and mid not in only:
            continue
        total += 1
        f = ROBOT / rel
        orig = f.read_bytes()
        text = orig.decode("utf-8")
        if text.count(old) != 1:
            print(f"{mid} ERROR: the text to mutate is not found exactly once in {rel}")
            continue
        try:
            f.write_text(text.replace(old, new), encoding="utf-8")
            rc = run(cmd)
        finally:
            f.write_bytes(orig)
        ok = rc != 0
        caught += ok
        names = ", ".join(c.split("::")[-1] for c in cmd[1:])
        print(f"{mid} {'CAUGHT' if ok else 'MISSED'} (exit {rc}) {rule} [{rel}] by {names}")
    print(f"mutations: {total}, caught: {caught}")
    return 0 if caught == total else 1


if __name__ == "__main__":
    sys.exit(main())
