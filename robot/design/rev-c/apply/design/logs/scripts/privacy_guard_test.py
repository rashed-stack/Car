#!/usr/bin/env python3
"""Close-body lane, B1/B2 proof. Plants wrong privacy and security values, one at a time, in the spec of a PRIVATE copy of
design/rev-c, runs budgets.py (and the founder page check) on each, restores the spec and compares it byte for byte.
usage: privacy_guard_test.py <private design/rev-c dir> [budgets.py to test, default <dir>/budgets.py] [--expect-all-caught]
Exit 1 if --expect-all-caught and any planted value passes budgets.py, or if the unchanged spec fails, or if the spec was
not restored. Never run it on the official tree."""
import hashlib, json, os, shutil, subprocess, sys

D = os.path.abspath(sys.argv[1])
BUD = os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else os.path.join(D, "budgets.py")
EXPECT = "--expect-all-caught" in sys.argv
assert "/home/user/Car/robot" not in D, "private copies only"
SPEC = os.path.join(D, "spec.json")
GOOD = open(SPEC, "rb").read()
sha0 = hashlib.sha256(GOOD).hexdigest()


def rep(node, key, old, new):
    assert node[key].count(old) >= 1, (key, old)
    node[key] = node[key].replace(old, new, 1)


def d29(s):
    return next(i for i, d in enumerate(s["open_decisions"]) if d.startswith("Retention:"))


B = lambda s: s["brain"]
PD = lambda s: s["brain"]["policy_defaults"]
LP = lambda s: s["brain"]["local_page"]
EL = lambda s, lst, k, v: next(e for e in s[lst] if e.get(k) == v)
CASES = [
    # the seven earlier wrong values (audit n6, n7, n10, n15; re-check g2a, g2b, g2c), definitions as in the body check's mut_check.sh
    ("r_n6_journal_365", "earlier", lambda s: B(s)["retention"].__setitem__("journal_days", 365)),
    ("r_n7_pairing_no_approval", "earlier", lambda s: rep(LP(s), "pairing", "Every later phone needs approval: on an already paired phone, during an owner unlock, tap 'pair a new phone'; only then do the eyes show the set-up ring, for 120 s, and the new phone is paired after its code and a confirm on the approving phone; every paired phone is told.", "Every later phone is paired the same way, by a crown hold at the robot.")),
    ("r_n10_confirm_valid_300", "earlier", lambda s: PD(s).__setitem__("confirmation_valid_s", 300)),
    ("r_n15_spoken_yes_sends", "earlier", lambda s: (PD(s)["confirmation"].__setitem__("crown_or_phone", "Installing a skill and the deep model"),
                                                     PD(s)["confirmation"].__setitem__("spoken_yes", "Counts for every action, including sends, shares and deletes in the owner's accounts"))),
    ("r_g2a_pairing_extra_path", "earlier", lambda s: LP(s).__setitem__("pairing", LP(s)["pairing"] + ". A later phone may also be paired by holding the crown 10 s at the robot, without approval")),
    ("r_g2b_spoken_yes_exception", "earlier", lambda s: PD(s)["confirmation"].__setitem__("spoken_yes", PD(s)["confirmation"]["spoken_yes"] + ". Exception: for sends and shares to the owner's saved contacts a spoken yes counts")),
    ("r_g2c_owner_max_3650", "earlier", lambda s: rep(B(s)["retention"], "owner_may_change", "lengthen the journal up to 365 days", "lengthen the journal up to 3650 days")),
    # the body checker's five
    ("p1_d29_alt_impl_owner_3650", "checker", lambda s: (rep(B(s)["retention"], "owner_may_change", "up to 365 days", "up to 3650 days"),
                                                         rep(B(s)["retention"], "implemented_before", "journal 365,", "journal 3650,"),
                                                         rep(s["open_decisions"], d29(s), "current 365 /", "current 3650 /"))),
    ("p2_undo_floor_1_everywhere", "checker", lambda s: (rep(B(s)["retention"], "owner_may_change", "the undo to 7 days at the shortest", "the undo to 1 days at the shortest"),
                                                         rep(PD(s)["confirmation"], "spoken_yes", "at least 7 days", "at least 1 days"),
                                                         rep(s["open_decisions"], d29(s), "undo never under 7 days", "undo never under 1 days"))),
    ("p3_connector_table_by_voice", "checker", lambda s: PD(s)["connector_table"].__setitem__("edited_by", PD(s)["connector_table"]["edited_by"] + ". During an owner unlock a spoken request may also change a row")),
    ("p4_unpaired_view_camera", "checker", lambda s: LP(s).__setitem__("unpaired_view", LP(s)["unpaired_view"] + " and the live camera view")),
    ("p5_valid_45_grant_45", "checker", lambda s: (PD(s).__setitem__("confirmation_valid_s", 45), rep(PD(s)["confirmation"], "grant", "(30 s)", "(45 s)"))),
    # twenty new ones (close-body lane), spread over the covered parts: a word added, a number changed inside a sentence,
    # a sentence or phrase removed, a new field
    ("n01_word_guest_switch", "word added", lambda s: rep(PD(s)["house_controls"], "guest_switch", "until the owner answers, it is off", "until the owner answers, it is not off")),
    ("n02_number_session_days", "number", lambda s: rep(LP(s), "sessions", "lapses after 90 days", "lapses after 900 days")),
    ("n03_sentence_http_redirect", "sentence removed", lambda s: rep(LP(s), "transport", " HTTP answers only with a redirect.", "")),
    ("n04_newfield_local_page", "new field", lambda s: LP(s).__setitem__("guest_view", "A guest on the home network may open the camera view without pairing")),
    ("n05_word_factory_reset", "word added", lambda s: rep(B(s)["secrets_at_rest"], "factory_reset", "From a paired phone", "From any paired or unpaired phone")),
    ("n06_number_token_hours", "number", lambda s: rep(B(s)["secrets_at_rest"], "keep_off_the_robot", "at most 24 h", "at most 240 h")),
    ("n07_sentence_crest_notice", "sentence removed", lambda s: rep(B(s)["privacy_notice"], "box_text", " Fold the crest to cut the camera and microphones off in hardware.", "")),
    ("n08_newfield_privacy_notice", "new field", lambda s: B(s)["privacy_notice"].__setitem__("cloud_backup", "The memory book is also backed up to our server every night")),
    ("n09_word_face_templates", "word added", lambda s: rep(B(s)["memory"], 2, "No voiceprints, no face templates.", "No voiceprints, no face templates except the owner's.")),
    ("n10_number_unlock_minutes", "number", lambda s: rep(B(s)["mode_notes"], 3, "open for 30 minutes", "open for 300 minutes")),
    ("n11_sentence_crest_wins", "sentence removed", lambda s: rep(B(s)["mode_notes"], 4, " The crest always wins.", "")),
    ("n12_word_pay_locked", "word changed", lambda s: PD(s)["connector_table"]["defaults_when_added"].__setitem__("pay", "confirm, unlocked")),
    ("n13_newrow_modes", "new field", lambda s: B(s)["modes"].append({"item": "Remote camera", "owner_mode": "Yes", "product_mode": "Yes, from the Claude app"})),
    ("n14_phrase_crest_half_power", "phrase removed", lambda s: rep(s["privacy_crest"][1], "camera", " and unpowered (USB device disappears)", "")),
    ("n15_word_camera_note", "word added", lambda s: rep(EL(s, "sensors", "name", "camera"), "note", "unless the crest is up", "unless the crest is up or a remote session asks")),
    ("n16_newfield_camera_led", "new field", lambda s: EL(s, "displays", "name", "camera_live_led").__setitem__("software_off", "The brain may darken it during a remote session")),
    ("n17_number_see_resolution", "number", lambda s: rep(EL(s, "body_tools", "name", "see")["args"], "mode", "glance (640x480)", "glance (1920x1080)")),
    ("n18_phrase_block_diagram_crest", "phrase removed", lambda s: rep(s["electronics"]["block_diagram"], 3, "camera (through the crest switch)", "camera")),
    ("n19_word_firmware_update", "word changed", lambda s: rep(s["safety_limits"], "firmware_update", "the Pi cannot update the spine", "the Pi can update the spine")),
    # three more: a new part of the spec, a new entry in a classified list, and an approved field deleted
    ("c1_new_brain_part", "new part", lambda s: B(s).__setitem__("remote_view", {"rule": "The owner may watch the camera from away"})),
    ("c2_new_sensor_entry", "new list entry", lambda s: s["sensors"].append({"name": "camera_rear", "part": "Second USB camera", "use": "Rear view"})),
    ("c3_field_deleted", "field removed", lambda s: LP(s).pop("attempts_logged")),
    ("n20_word_remote_silent", "word changed", lambda s: rep(EL(s, "expression", "state", "Remote session"), "sound", "no silent mode", "silent mode on request")),
    ("c4_audience_child_profiles", "word removed", lambda s: rep(s["audience"], "positioning", "No toy channels, no child profiles, ", "No toy channels, ")),
]


def run(cmd):
    p = subprocess.run(cmd, cwd=D, capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


rows, ok = [], True
try:
    rc0, out0 = run([sys.executable, BUD])
    print("unchanged candidate: budgets rc %d, %s" % (rc0, [l.strip() for l in out0.splitlines() if "RESULT" in l]))
    if rc0 != 0:
        ok = False
    for name, kind, fn in CASES:
        s = json.loads(GOOD)
        fn(s)
        txt = json.dumps(s, indent=2, ensure_ascii=False) + "\n"
        assert txt.encode() != GOOD, name
        open(SPEC, "w", encoding="utf-8").write(txt)
        rc, out = run([sys.executable, BUD])
        fails = [l.strip() for l in out.splitlines() if l.strip().startswith("[FAIL]")]
        frc, _ = run([sys.executable, "tools/make_founder_page.py", "--check", "spec.json", "FOUNDER_DECISIONS.md"])
        caught = rc != 0
        if EXPECT and not caught:
            ok = False
        print("%-32s %-16s budgets rc %d, %d FAIL; founder page rc %d | %s" % (name, kind, rc, len(fails), frc, (fails[0][:200] if fails else "-")))
finally:
    open(SPEC, "wb").write(GOOD)
sha1 = hashlib.sha256(open(SPEC, "rb").read()).hexdigest()
print("spec restored: %s (sha256 %s, before %s)" % ("EQUAL" if sha1 == sha0 else "DIFFERENT", sha1[:16], sha0[:16]))
caught = None
sys.exit(0 if ok and sha1 == sha0 else 1)
