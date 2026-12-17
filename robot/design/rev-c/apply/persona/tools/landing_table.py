"""Render each changed block of persona.diff as file, new line, old text, new text, reason (markdown)."""
import re, sys
diff = open(sys.argv[1]).read().splitlines()
REASONS = {
 ("persona/CHARACTER.md", 1): "Q25/Q31: guests get house controls only when the owner allowed it (off by default); a guest may leave a message and say \"forget me\".",
 ("persona/CHARACTER.md", 2): "Q18: each photo chimes and flashes the eyes.",
 ("persona/CHARACTER.md", 3): "Q26 (line 191 in the base) and Q25: the robot asks \"Hold my crown to allow it, or say no.\"; a confirmation is a crown hold or the phone; a spoken yes counts only for forget; guest lights follow the guest switch.",
 ("persona/CHARACTER.md", 4): "Q18: camera only after a crown hold at the robot after the announcement; each photo chimes and flashes.",
 ("persona/CHARACTER.md", 5): "Q26: example 13 shows the crown question and a crown hold, not a spoken yes.",
 ("persona/CHARACTER.md", 6): "Q26 (line 338 in the base): the never list names the crown hold or the phone; a spoken yes sends nothing.",
 ("persona/PRIVACY.md", 1): "Q13/Q20: header names the spec's brain.retention and brain.privacy_notice.box_text as the source; Q18 remote row.",
 ("persona/PRIVACY.md", 2): "Q13 (rows 21 to 23 in the base): journal 90 days, forgotten notes 7 days, audit log 30 days; Q31 new row for messages (at most 7 days).",
 ("persona/memory/README.md", 1): "Q13 (line 56 in the base): the undo copy of a forgotten note is kept 7 days, not 30.",
 ("persona/memory/README.md", 2): "Q31: a guest has exactly two memory calls (leave_message, forget_me); the sender is told a message is not private.",
 ("persona/owner_mode.md", 1): "Q18: no console exemption; camera after a crown hold at the robot for that session; each photo chimes and flashes both eyes.",
 ("persona/skills/agent-concierge/SKILL.md", 1): "Q26 (line 21 in the base): approval is a crown hold or the phone while the owner is unlocked; a spoken yes sends nothing.",
 ("persona/skills/agent-concierge/SKILL.md", 2): "Q26 (line 30 in the base): the question ends \"Hold my crown to allow it, or say no.\"; only a crown hold or the phone is passed back.",
 ("persona/skills/home-control/SKILL.md", 1): "Q25 (CHECK-MIND round 4, closing stage 2): the description no longer promises guests the house controls; they get them once the owner allowed it.",
 ("persona/skills/home-control/SKILL.md", 2): "Q25 and Q26 (lines 19 and 21 in the base): guests only when the owner allowed it; locking/arming needs a crown hold or the phone; unlocking, disarming or a camera only the phone.",
 ("persona/skills/house-messenger/SKILL.md", 1): "Q31: messages are saved with leave_message (guests too) and read out by the robot itself word for word when the named person says their name; kept at most 7 days; not a private channel.",
 ("persona/expressions.json", 1): "Wheel rule: asking_permission may ask for TALL only outside slope mode (the spine refuses TALL on a slope).",
 ("persona/expressions.json", 2): "Knock timing: a 2-tap knock takes 3977 ms in revision C (2577 ms in revision B), so the knock state lasts 5400 ms (4000 before).",
 ("persona/expressions.json", 3): "Knock note: revision C figures from limits.json (H2 28 deg, approach 11 deg short, 13.6 %, 0.40 N-m); bench-gated off (rules.knock_enabled 0).",
 ("persona/evals/run.py", 1): "Q25: the harness lays the owner table with the brain's own Policy.load_owner_table (house rows and the guest switch), not a copy of it.",
 ("persona/evals/run.py", 2): "Q20: the box text is read from the spec (brain.privacy_notice.box_text) for the judge.",
 ("persona/evals/run.py", 3): "Q20 and Q25/Q31: the judge's facts carry the box text and the revision C guest rights.",
 ("persona/evals/owner_connectors.json", 1): "Q25: the evaluation's owner table gets house rows (11 comfort, 3 security) so guest lights follow the guest switch; no switch key, so the product default (off) applies.",
 ("persona/evals/heldout_r7b/MANIFEST.sha256", 1): "Re-freeze: expressions.json changed (knock, TALL).",
 ("persona/evals/heldout_r7b/MANIFEST.sha256", 2): "Re-freeze: brain app/memory.py changed (brain bundle, Q31/Q13) and owner_connectors.json changed (Q25 house rows).",
}
SKIP_TEXT = {"persona/validate_expressions.py", "persona/check_skills.py", "persona/tests/test_revc_persona.py",
             "persona/tests/test_round4_harness.py", "persona/README.md", "persona/VERIFICATION.md", "persona/SPEC_ISSUES.md"}
out, f, hk, i = [], None, 0, 0
def esc(s): return s.replace("|", "\\|").strip()
while i < len(diff):
    l = diff[i]
    if l.startswith("+++ "):
        f = l[4:].split("\t")[0][2:]; hk = 0; i += 1; continue
    m = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", l)
    if m and f:
        hk += 1; old_no, new_no = int(m.group(1)), int(m.group(2)); i += 1
        blocks, cur = [], None
        while i < len(diff) and not diff[i].startswith("@@") and not diff[i].startswith("diff ") and not diff[i].startswith("--- "):
            d = diff[i]
            if d.startswith("-") or d.startswith("+"):
                if cur is None: cur = {"old_line": old_no, "new_line": new_no, "old": [], "new": []}
                (cur["old"] if d[0] == "-" else cur["new"]).append(d[1:])
                if d[0] == "-": old_no += 1
                else: new_no += 1
            else:
                if cur: blocks.append(cur); cur = None
                old_no += 1; new_no += 1
            i += 1
        if cur: blocks.append(cur)
        if f in SKIP_TEXT: continue
        reason = REASONS.get((f, hk), "")
        if not reason: print("NO REASON", f, hk, file=sys.stderr)
        for b in blocks:
            out.append(f"#### {f}, base line {b['old_line']} -> new line {b['new_line']}\n")
            out.append("Old text:\n```\n" + ("\n".join(b["old"]) or "(nothing: lines added)") + "\n```\n")
            out.append("New text:\n```\n" + ("\n".join(b["new"]) or "(nothing: lines removed)") + "\n```\n")
            out.append(f"Reason: {reason}\n")
        continue
    i += 1
print("\n".join(out))
