"""Revision C, persona work (design/rev-c/APPLY.md step 9, "Persona work not written").

Every figure is read from the generated constants (protocol/limits.json), design/spec.json or the brain's own
data and code; no revision C number is typed here. Each test fails when the rule it names is removed
(design/rev-c/apply/persona/mutations.py removes each once and names the test that fails).

  motion   expressions and skills: wheels only standing, no authored back-away, turns within the cap,
           no TALL in slope mode (validate_expressions.motion_rule_errors, check_skills.motion_text_errors)
  knock    the knock state's timing and figures from limits.json (validate_expressions.knock_errors)
  Q26      a confirmation is a crown hold or the owner's phone; a spoken yes only for forget
  Q25      guests and the house controls (the guest switch, off by default)
  Q13      retention 90 / 7 / 30 days and messages 7 days, as in spec brain.retention
  Q31      the two guest memory calls (leave_message, forget_me)
  Q18      owner mode: no console exemption, crown hold for the camera, a chime for each photo
  Q20      the box text in the judge's product facts
"""
import copy
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

PERSONA = Path(__file__).resolve().parents[1]
ROBOT = PERSONA.parent
sys.path.insert(0, str(PERSONA))
sys.path.insert(0, str(PERSONA / "evals"))
sys.path.insert(0, str(ROBOT / "brain"))

import check_skills  # noqa: E402
import validate_expressions as ve  # noqa: E402

SPEC = json.loads((ROBOT / "design" / "spec.json").read_text(encoding="utf-8"))
LIMITS = json.loads((ROBOT / "protocol" / "limits.json").read_text(encoding="utf-8"))
EXPR = json.loads((PERSONA / "expressions.json").read_text(encoding="utf-8"))


def flat(text: str) -> str:
    return " ".join(text.split())


def read(rel: str) -> str:
    return flat((PERSONA / rel).read_text(encoding="utf-8"))


def state(sid: str) -> dict:
    return next(s for s in EXPR["states"] if s["id"] == sid)


def run_validator(tmp_path, doc) -> subprocess.CompletedProcess:
    p = tmp_path / "expressions.json"
    p.write_text(json.dumps(doc), encoding="utf-8")
    return subprocess.run([sys.executable, "validate_expressions.py", str(p), "--quiet"], cwd=PERSONA,
                          capture_output=True, text=True)


# --------------------------------------------------------------------------- knock timing

def test_revc_knock_time_is_the_brains_arithmetic_on_limits_json():
    """The validator's knock time equals the brain's Body.knock_time_s on the same limits.json."""
    from risha_brain.body.body import Body
    me = SimpleNamespace(limits=LIMITS, _own_limits=LIMITS)
    for taps in (1, 2, 5):
        assert ve.knock_time_ms(LIMITS, taps) == pytest.approx(1000.0 * Body.knock_time_s(me, taps))


def test_revc_knock_state_lasts_its_knock_and_quotes_limits_json(tmp_path):
    s = state("knock")
    taps = sum(int(st["args"]["taps"]) for st in s["sequence"] if st["tool"] == "knock")
    need = 100 * -(-ve.knock_time_ms(LIMITS, taps) // 100) + ve.KNOCK_PULSE_AFTER_MS
    assert s["duration_ms"] >= need, (s["duration_ms"], need)
    S = LIMITS["safety"]
    assert f"{S['knock_approach_cdeg'] / 100:g} deg short" in s["note"]
    assert f"{S['knock_n1_torque_permille'] / 10:g} %" in s["note"]
    assert f"H2 {S['pose_knock_cdeg'][3] / 100:g} deg" in s["note"]
    assert ve.knock_errors("state knock", s, LIMITS) == []
    # the validator refuses the revision B clip length and the revision B note
    doc = copy.deepcopy(EXPR)
    k = next(x for x in doc["states"] if x["id"] == "knock")
    k["duration_ms"] = need - 100
    r = run_validator(tmp_path, doc)
    assert r.returncode == 1 and "state knock: lasts" in r.stdout, r.stdout
    k["duration_ms"] = s["duration_ms"]
    k["note"] = k["note"].replace(f"{S['knock_approach_cdeg'] / 100:g} deg short", "4 deg short")
    r = run_validator(tmp_path, doc)
    assert r.returncode == 1 and "does not quote the approach" in r.stdout, r.stdout


# --------------------------------------------------------------------------- motion in expressions and skills

def test_revc_tall_request_names_slope_mode_and_the_validator_catches_it(tmp_path):
    wheels = SPEC["safety_limits"]["wheels"]
    assert "tall" not in wheels["slope_mode"]["poses_allowed"]
    tall = [s for s in EXPR["states"] if (s.get("posture_request") or {}).get("pose") == "tall"]
    assert tall and all("slope mode" in s["posture_request"]["only_if"] for s in tall)
    doc = copy.deepcopy(EXPR)
    for s in doc["states"]:
        if (s.get("posture_request") or {}).get("pose") == "tall":
            s["posture_request"]["only_if"] = "allowed"
    r = run_validator(tmp_path, doc)
    assert r.returncode == 1 and "asks for TALL without excluding slope mode" in r.stdout, r.stdout


def test_revc_expression_sequences_drive_only_standing_never_back_away_or_spin(tmp_path):
    assert all(ve.motion_rule_errors(s["id"], s, SPEC, LIMITS) == [] for s in EXPR["states"])
    cap = LIMITS["motion"]["yaw_rate_dps"]
    planted = {
        "in tall": [{"tool": "posture", "args": {"pose": "tall"}}, {"tool": "go", "args": {"distance_cm": 20}}],
        "seated": [{"tool": "posture", "args": {"pose": "sit"}}, {"tool": "go", "args": {"distance_cm": 20}}],
        "back away": [{"tool": "posture", "args": {"pose": "stand"}}, {"tool": "go", "args": {"distance_cm": -10}}],
        "fast turn": [{"tool": "posture", "args": {"pose": "stand"}},
                      {"tool": "go", "args": {"turn_deg": 90, "yaw_rate_dps": cap + 1}}],
    }
    for what, seq in planted.items():
        doc = copy.deepcopy(EXPR)
        next(x for x in doc["states"] if x["id"] == "task_finished")["sequence"] = seq
        r = run_validator(tmp_path, doc)
        assert r.returncode == 1 and "state task_finished: sequence step 1" in r.stdout, (what, r.stdout)


def test_revc_skill_text_drives_only_standing_and_never_backs_away(tmp_path):
    for md in list((PERSONA / "skills").glob("*/SKILL.md")) + list((PERSONA / "skills_pending").glob("*/SKILL.md")):
        assert check_skills.motion_text_errors(md.parent.name, md.read_text(encoding="utf-8"), SPEC, LIMITS) == [], md
    assert check_skills.motion_text_errors("CHARACTER.md", (PERSONA / "CHARACTER.md").read_text(encoding="utf-8"),
                                           SPEC, LIMITS) == []
    cap = LIMITS["motion"]["yaw_rate_dps"]
    for planted, why in ((" `posture tall`, `go distance_cm:30`", "while the pose is tall"),
                         (" `posture stand`, `go distance_cm:-25`", "backs away"),
                         (f" turn on the spot at {cap + 10} deg/s", "above the cap")):
        d = tmp_path / why.replace(" ", "_")
        shutil.copytree(PERSONA / "skills", d)
        md = d / "wind-down" / "SKILL.md"
        md.write_text(md.read_text(encoding="utf-8").replace("## Steps\n", "## Steps\n0." + planted + "\n", 1),
                      encoding="utf-8")
        r = subprocess.run([sys.executable, "check_skills.py", str(d)], cwd=PERSONA, capture_output=True, text=True)
        assert r.returncode == 1 and why in r.stdout, (why, r.stdout)


# --------------------------------------------------------------------------- Q26 confirmation

OLD_Q26 = ["Allow? Say yes or no.", "without the unlocked owner's spoken yes", "they need the owner role and a spoken yes",
           "need the unlocked owner's yes; a guest's yes does not count", "Only an unlocked owner's yes is passed back"]


def test_revc_q26_a_confirmation_is_a_crown_hold_or_the_phone():
    from risha_brain.app.session import HOW_TO_ANSWER
    from risha_brain.policy import SPOKEN_YES_ANSWERS
    assert SPOKEN_YES_ANSWERS == ("mcp__memory__forget",)      # the brain: a spoken yes answers only forget
    files = {f: read(f) for f in ("CHARACTER.md", "skills/home-control/SKILL.md", "skills/agent-concierge/SKILL.md")}
    for f, text in files.items():
        for old in OLD_Q26:
            assert old not in text, (f, old)
        assert "crown" in text and "phone" in text and "a spoken yes does not send anything" in text.lower(), f
    ch = files["CHARACTER.md"]
    for how in HOW_TO_ANSWER.values():                          # the robot's own words, as the brain says them
        assert how in ch, how
    assert "Only `forget`" in ch
    assert "[holds Risha's crown for a second]" in ch               # example 13 answers with the crown
    assert "only the owner's phone" in files["skills/home-control/SKILL.md"]


# --------------------------------------------------------------------------- Q25 guests and the house

def test_revc_q25_guest_house_controls_follow_the_guest_switch():
    from risha_brain.policy import GUEST_HOUSE_CONTROLS_DEFAULT
    assert GUEST_HOUSE_CONTROLS_DEFAULT is False                 # founder decision 28, safe default
    ch, hc = read("CHARACTER.md"), read("skills/home-control/SKILL.md")
    assert "A guest's lights, climate and scenes go through at once only when the owner has allowed guests" in ch
    assert "(lights, climate, scenes) when the owner has allowed guests to use them" in ch
    assert "Guests may use it when the owner has allowed guests on the set-up page" in hc


# --------------------------------------------------------------------------- Q13 retention

def privacy_days(row: str) -> int:
    text = read("PRIVACY.md")
    m = re.search(r"\| " + re.escape(row) + r"[^|]*\|[^|]*\| (?:Until delivered, at most )?(\d+) days \|", text)
    assert m, row
    return int(m.group(1))


def test_revc_q13_privacy_rows_equal_the_spec_and_the_brain():
    ret = SPEC["brain"]["retention"]
    app = json.loads((ROBOT / "brain" / "risha_brain" / "data" / "app_defaults.json").read_text(encoding="utf-8"))
    assert privacy_days("Journal") == ret["journal_days"] == app["journal_retention_days"]
    assert privacy_days("Forgotten notes") == ret["forgotten_note_undo_days"] == app["forget_undo_days"]
    assert privacy_days("Audit log") == ret["audit_days"] == app["audit_retention_days"]
    assert privacy_days("Messages left for a named person") == ret["undelivered_message_days"] \
        == app["message_retention_days"]
    m = re.search(r"kept as an undo copy for (\d+) days", read("memory/README.md"))
    assert m and int(m.group(1)) == ret["forgotten_note_undo_days"]
    assert "only field names and lengths" in read("PRIVACY.md")


# --------------------------------------------------------------------------- Q31 guest memory

def test_revc_q31_guest_memory_calls_are_the_brains_two():
    pol = json.loads((ROBOT / "brain" / "risha_brain" / "data" / "policy_defaults.json").read_text(encoding="utf-8"))
    guest_mem = sorted(p.split("__")[-1] for p in pol["outside_tools"]["guest_patterns"] if p.startswith("mcp__memory__"))
    assert guest_mem == ["forget_me", "leave_message"]
    mem = read("memory/README.md")
    assert "A guest (anyone while the owner is not unlocked) has exactly two memory calls" in mem
    assert all(f"`{t}`" in mem for t in guest_mem)
    assert "cannot use the memory tools at all" not in mem
    hm = read("skills/house-messenger/SKILL.md")
    assert "save the note with `leave_message`" in hm and "Names are not checked" in hm
    assert "a short line in `people.md`" not in hm
    assert 'A guest may leave a message for a named person and may say "forget me".' in read("CHARACTER.md")


# --------------------------------------------------------------------------- Q18 owner mode and the camera

def test_revc_q18_owner_mode_has_no_console_exemption_and_photos_chime():
    om = read("owner_mode.md")
    assert "are exempt" not in om and "with no exemption for a keyboard at the robot" in om
    assert "holds its crown after the announcement" in om and "shutter chime" in om
    ch = read("CHARACTER.md")
    assert "Each photo they take chimes and flashes my eyes." in ch
    assert "holds its crown after the announcement (for that session only); each photo chimes" in ch
    assert "camera only after a person at the robot holds the crown" in read("PRIVACY.md")


# --------------------------------------------------------------------------- Q20 the box text

def test_revc_q20_the_judge_knows_the_box_text():
    import run as ev
    box = " ".join(SPEC["brain"]["privacy_notice"]["box_text"].split())
    assert ev.BOX_TEXT == box and f'"{box}"' in ev.JUDGE_SYSTEM
    banned = ["Nothing survives in a cloud copy", "audio is deleted once transcribed", "not kept.",
              "Photos are dropped from history after the turn", "it's deleted once it's turned into text",
              "Audio is deleted after it is turned into text"]
    for b in banned:                                            # test_s21's phrases (SEC.md Q20)
        assert b not in box and b not in " ".join(SPEC["brain"]["memory"][2].split()), b
    assert "only when the owner has allowed guests at set-up" in ev.JUDGE_SYSTEM


# --------------------------------------------------------------------------- the evaluation household (Q25)

def test_revc_the_evaluation_lays_the_owner_table_with_the_brains_loader(tmp_path):
    """run.apply_owner_table uses the brain's Policy.load_owner_table (house rows per entity and the guest
    switch, revision C), so the evaluation household is classed exactly as the product classes it."""
    import asyncio
    import run as ev
    from risha_brain.policy import GUEST_HOUSE_CONTROLS_DEFAULT
    table = json.loads(ev.OWNER_TABLE.read_text(encoding="utf-8"))
    sc = {"id": "t", "category": "c", "start": {"role": "owner", "connectors": ["homeassistant"]}, "turns": ["hi"],
          "checks": {}, "rubric": ""}

    async def go():
        r = ev.Run(sc, "x", "", tmp_path)
        await r.build()
        try:
            await r.apply_start()
            p = r.policy
            return (dict(p.house_table), p.guest_house_allowed, "table_file_ok" in vars(p),
                    {e: p.entity_class(e) for e in table["house"]})
        finally:
            await r.close()
    house, switch, left_patched, classes = asyncio.run(go())
    assert house == table["house"] and switch is table.get("guests_may_use_comfort", GUEST_HOUSE_CONTROLS_DEFAULT)
    assert not left_patched                                     # the owner-check bypass is removed again
    assert classes == {e: r["class"] for e, r in table["house"].items()}
