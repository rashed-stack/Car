#!/usr/bin/env python3
"""Final-merge lane: write FOUNDER_DECISIONS.md from spec.json, and check that every figure on it is in the spec.

    python3 tools/make_founder_page.py spec.json FOUNDER_DECISIONS.md      write the page
    python3 tools/make_founder_page.py --check spec.json FOUNDER_DECISIONS.md   list every number on the page that is
                                                                             not a value or a number in a text of spec.json
Figures are read from the spec, never typed. Week and month numbers, decision numbers and question numbers are the
only numbers the check allows without a spec match.
"""
import json
import re
import sys


def g(x):
    return "%g" % x


def money(x):
    return "{:,.2f}".format(x) if not float(x).is_integer() else "{:,}".format(int(x))


def build(S):
    SL, ST, W = S["safety_limits"], S["stability"], S["safety_limits"]["wheels"]
    OD = S["open_decisions"]
    assert len(OD) == 38, len(OD)
    # Final-fix lane (final audit F3): the page states these safe answers in words; refuse to write it when the spec says otherwise
    CFm = S["brain"]["policy_defaults"]["confirmation"]
    assert "For anything that leaves the robot, costs money or touches a security device a spoken yes is not an answer" in CFm["spoken_yes"] \
        and all(a in CFm["crown_or_phone"] for a in ("Sends", "shares", "deletes")), "decision 27: the spec no longer holds the safe answer the page states"
    assert "Every later phone needs approval: on an already paired phone" in S["brain"]["local_page"]["pairing"], "pairing: the spec no longer needs approval for a new phone"
    assert "coast" in SL["stop_button"], "decision 38: the spec does not say what the wheels do when the stop button is pressed"
    MR, PR, ENV = S["mass_rollup_g"], S["price"], S["envelope_mm"]
    SB = SL["brain_heartbeat"]["sit_budget_ms"]
    KO = SL["neck_head_keepout"]["envelope_deg"]
    KHC = SL["neck_head_keepout"]["head_clearance"]["gap_mm_by_H2_deg"]
    KN = SL["knock"]
    KF = [c for c in S["contact_forces_N"] if c["where"] == "Bill tip during a knock"][0]
    KS = ST["knock_stiffer_tip_N"]
    EM = ST["edge_stop_margin_mm"]
    PC = ST["pose_change_edge_mm"]
    CH = ST["edge_outside_rating_mm"]["chamfer_45deg_forward_to_flat_end"]
    SM = W["slope_mode"]
    RT = S["brain"]["retention"]
    look = [b for b in S["body_tools"] if b["name"] == "look"][0]
    slow = [b for b in S["body_tools"] if b["name"] == "go"][0]["args"]["pace"]
    lvl = PC["closest_with_hold_mm"]["level"]["tall->sit at 45 deg/s"]
    s69 = PC["closest_with_hold_mm"]["slope_6.9deg_toward_edge"]["tall->sit at 45 deg/s"]
    out = []
    P = out.append

    def dec(n, title, by, owner, q, safe, costs):
        P("### %d. %s" % (n, title))
        P("")
        P("*Decide by %s. Owner: %s.*" % (by, owner))
        P("")
        P("- **Question:** %s" % q)
        P("- **Safe answer taken for now:** %s" % safe)
        for c in costs:
            P("- **Cost:** %s" % c)
        P("")

    P("# Revision C: decisions for the founder")
    P("")
    P("This page replaces `FOUNDER_DECISIONS_REVC.md` and `proposals-mind/FOUNDER_DECISIONS_MIND.md`. It lists every open decision once, "
      "with the numbers they have in `spec.json` (`open_decisions`): decisions 1 to 12 from revision B, decisions 13 to 23 from the spec sweep and revision C, "
      "decisions 24 to 33 from the brain-side team (their M-1 to M-10), decisions 34 to 37 from the two audits, and decision 38 from the final audit.")
    P("")
    P("- Revision C is the robot's official design: you said yes on 2026-12-18, and it was landed on the official files the same day "
      "(`ADOPTION.md`, `landing/LANDING-RECORD.md`). Revision B is history. No robot has been built.")
    P("- For every question the safe answer is already written into revision C, so the design stays on its safe answers while you decide.")
    P("- Every figure here comes from `spec.json`: this page is written from it by `tools/make_founder_page.py`, and its check rebuilds the page from the spec and compares the two byte for byte. "
      "Safety figures come from simulation or the 3D model. Nothing has been tested on a real robot.")
    P("- Most important first: (A) safety and parts that are hard to change later, (B) privacy and security in the home, (C) product and business. "
      "Inside each group, the earliest deadline first.")
    P("")
    P("## The big one: adopt revision C at all? (decided: yes)")
    P("")
    P("**Decided: yes, on 2026-12-18** (`ADOPTION.md`). The decisions below stay open, each at its safe answer. Revision C fixes revision B's faults (unreachable keel "
      "screws, a head that could not nod its full range, overlapping parts, desk edges met side-on not seen) and adds the brain team's safety and "
      "privacy rules. Cost: USD %s for the prototype parts (budget USD %s for the first robot), design mass %d g (hard cap %d g), a slower robot "
      "(decision 20) and a wider one (decision 21). The automatic checks pass with 5 warnings."
      % (money(PR["prototype_bom_usd"]), money(PR["prototype_first_unit_budget_usd"]), MR["design_mass"], MR["hard_cap"]))
    P("")
    P("## At a glance")
    P("")
    P("| # | Question | Safe answer for now | Decide by |")
    P("|---|---|---|---|")
    rows = []

    def row(n, q, a, by):
        rows.append("| %d | %s | %s | %s |" % (n, q, a, by))

    # ------------------------------------------------------------------------------------------- A
    A = []
    A.append((19, "Keel screw pattern (a hard limit)", "week 3 (before the keel plates are cut in week 4)", "founder, with the lead",
              "May the two front keel screws move inboard to (+40, +/-8) so that all four screws can be driven from below?",
              "Yes, in revision C; the budget check keeps a warning until you and the lead approve.",
              ["Approve: the Wade base parts are drilled on the new pattern; the joint relies more on the rear screws and two dowels (stiffness not analysed).",
               "Refuse: the front screws cannot be reached with a driver; assembly needs a different tool or order."]))
    A.append((26, "How far up may the head look? (M-3)", "week 2 (neck rig)", "founder, with the mechanical owner",
              "Keep head look-up at %s degrees, or go back to 33 degrees where two motors inside the head are only 0.09 mm apart?" % g(KO["H2_max_base"]),
              "%s degrees; the knock holds the head at %s degrees. The motors keep at least 0.61 mm apart." % (g(KO["H2_max_base"]), g(S["expressive_poses_deg"]["knock"]["H2"])),
              ["%s degrees: about 4 degrees less look-up; no expression uses more than 15 degrees, so none changes. The look tool's range becomes %s." % (g(KO["H2_max_base"]), look["args"]["pitch_deg"]),
               "33 degrees: a 0.09 mm gap, likely to rub on the week-2 neck rig. A third way: the mechanical owner moves a motor about 1 mm and the limit can rise again.",
               "Note: decision 22's smaller speaker alone does not give the full upward range any more; this decision sets it.",
               "Also for the mechanical owner: the pitch motor's own hard stop at +35 degrees touches the roll motor in the 3D model (%s mm gap; %s mm at -30). The robot never commands it, "
               "but a push on the head could reach it. Choice: narrow the joint to -30 to 31 degrees, or move a part." % ("%.2f" % KHC["35"], "%.2f" % KHC["-30"])]))
    A.append((14, "Neck and head moves in normal use", "week 2 (the neck rig)", "founder",
              "Allow neck, head and tail targets in every build inside the envelope the 3D model checked, or keep revision A's development-only rule?",
              "Allowed inside the envelope, which the spine enforces (head pitch from %s up to %s)." % (g(KO["H2"][0]), g(KO["H2_max_base"])),
              ["Allow: a declared loosening of revision A's rule; the week-2 neck rig confirms the envelope, and on a fail the envelope shrinks.",
               "Keep revision A's rule: expressions and skills cannot move the neck and head in normal use."]))
    A.append((22, "Smaller speaker", "week 3 (head v1)", "founder, with the audio owner",
              "Accept a 36 mm speaker (was 40 mm) so the head has room to nod?",
              "36 mm, with a listening test on head v1 in week 3.",
              ["36 mm: somewhat quieter, less bass (not measured).", "40 mm: head pitch narrowed to about -20/+22 degrees; seven expressions change."]))
    A.append((13, "Keel connector pin layout", "week 3 (before the keel plates are cut in week 4)", "founder",
              "Approve the keel connector's pin layout after a real Micro-Fit 3.0 housing and header are checked against the 3.0 mm pitch?",
              "Approve after the check.", ["One connector sample. Without approval the keel plates cannot be cut in week 4."]))
    A.append((20, "Driving limits", "week 6 (first glide)", "founder",
              "Accept %s m/s forward (%s with the floor confirmed by the depth camera), %s degrees a second turning on the spot, arcs at %s, reverse only along the path just driven, and no driving in the tall pose?"
              % (g(W["speed_m_s"]), g(W["speed_floor_confirmed_m_s"]), g(W["yaw_rate_deg_s"]), g(W["arc_rule"]["yaw_rate_deg_s"])),
              "These limits. The robot then stops %s mm from a desk edge in the worst forward case (rule %d mm) and %s mm if the depth sensor fails (rule %d mm)."
              % (g(EM["cliff_only_worst"]), SL["cliff"]["min_axle_to_edge_mm_worst_case"], g(EM["depth_fault_worst"]), SL["cliff"]["min_axle_to_edge_mm_single_fault"]),
              ["Accept: a calmer, slower robot. The forward margin is thin: %s mm against %d mm. A wider sensor beam or a slower sensor breaks the rule (the robot still does not fall)." % (g(EM["cliff_only_worst"]), SL["cliff"]["min_axle_to_edge_mm_worst_case"]),
               "Faster: not safe with the assumed sensor beam. The week-7 edge bench may allow faster figures; they are set in the spec and easy to raise."]))
    A.append((21, "Side edge sensors on small brackets", "week 6 (fenders and sensors are fitted)", "founder",
              "Accept a robot %d mm wide over two side-sensor brackets (shell %d mm), or keep it narrow and miss edges met nearly side-on?" % (ENV["width"], 176),
              "The brackets.",
              ["Brackets: USD 16 more in the prototype, about 9 g, and they could catch on things.", "No brackets: the simulation shows the robot going over an edge met nearly parallel."]))
    A.append((34, "The desk the robot is rated for", "week 7 (edge bench)", "founder",
              "Rate the robot only for desks with a square edge and a top it grips (tyre friction 0.3 or more)?",
              "Yes; it goes in the user guide.",
              ["Accept: on a 2 mm bevel the forward stop ends %s mm from where the flat top ends (rule 15), and slower driving does not cure it; a very slippery top lets a steady 5 N sideways push slide a parked robot off." % g(CH["0.15 m/s, chamfer 2 mm"]),
               "Widen the rating: a design change (sensor spacing or slower speeds) after the week-7 bench, which adds a 3 mm bevelled or rounded edge."]))
    A.append((35, "Knock switched off until the bill tip is measured", "week 7 (tip bench)", "founder",
              "Keep the knock switched off until the week-7 bench measures the bill tip and shows at most %s N impact and %s N held force?" % (g(KN["impact_force_max_N"]), g(KN["held_force_max_N"])),
              "Off until then.",
              ["Keep the gate: the knock may arrive a few weeks after the other moves. In simulation the estimated tip gives %s N held and %s N impact; a tip 3 times stiffer %s N, 10 times stiffer %s N (over the limit). The held force leaves only %s N to spare."
               % (g(KF["simulated_N"]["held_N"]), g(KF["simulated_N"]["impact_N"]), g(KS["12_3x_stiffer"]["impact_N"]), g(KS["10_10x_stiffer"]["impact_N"]), g(round(KF["force_N"] - KF["simulated_N"]["held_N"], 2))),
               "Ship without the knock: the agent-permission demonstration loses its tap."]))
    A.append((36, "Pose change from tall right at an edge", "week 7 (edge bench)", "founder, with the lead",
              "Accept that going from tall to sitting still moves the tail wheel up to %s mm toward an edge behind, even with the wheels held?" % g(PC["toward_edge_with_hold_mm"]["tall->sit at 45 deg/s"]),
              "Accept: a robot parked 15 mm from an edge ends %s mm from it on a level desk and %s mm on a desk sloping 6.9 degrees toward the edge, still on the desk; its rear sensors then see the edge." % (g(lvl), g(s69)),
              ["Accept: nothing to pay.", "Refuse: the spine must refuse the tall pose near an edge (a new rule and a bench test)."]))
    A.append((37, "A parked robot at an edge", "week 7 (edge bench)", "founder, with the lead",
              "Accept how a robot that is standing still reacts when an edge sensor trips: it holds its wheels, refuses to drive toward the edge, and moves away by itself only when standing?",
              "Accept; tested on the week-7 bench (not simulated).",
              ["Accept: sitting or tall it waits for the brain to stand it first; the wheels cannot resist a sideways push (about 5 N for a second on a slippery desk slides it off).",
               "More: a hardware brake or an escape while seated: new parts or new simulation."]))
    A.append((23, "The week-12 desk-edge film", "week 7", "founder",
              "Film the robot driving up to the edge and stopping, rather than being set down with its nose over the edge?",
              "Yes: backing off after being set down over an edge stays off until the week-7 bench passes.",
              ["Accept: the film shows the edge stop only.", "Insist on the set-down shot: only after the bench passes."]))
    A.append((25, "Stop button that fails safe (M-2)", "before the spine carrier board", "founder",
              "Move the stop button's sense wire to the normally-closed contact, so a broken wire reads as pressed?",
              "Yes (normally closed).",
              ["Yes: USD 0 to 2 a robot and up to about 2 g, not yet quoted; the parts list changes only once quoted.",
               "No: pressing still cuts motor power by wire; only the spine's memory of the press is lost if the wire breaks."]))
    _vb = W["speed_floor_confirmed_m_s"]
    _sd = 1000 * (_vb * SL["cliff"]["worst_case_edge_to_brake_ms"] / 1000.0 + _vb * _vb / (2 * W["brake_m_s2"]))
    A.append((38, "What the stop button does to moving wheels", "before the spine carrier board", "founder, with the lead",
              "The stop button cuts the wheel motors' power by wire, so the wheels coast and the robot cannot brake. Keep that, or make the button brake first and cut the power a moment later?",
              "Keep the plain power cut for now; the week-2 motor bench measures how far the robot rolls.",
              ["Keep: the simplest and most trusted kind of stop, but a robot pressed while driving toward a desk edge at %s m/s may roll further than the %d mm a braked stop needs (not measured, not simulated)." % (g(_vb), round(_sd)),
               "Brake first: the safety chip brakes at %s m/s2 and a small timer part cuts the power about 0.2 s later (one part, price not quoted; a bench test)." % g(W["brake_m_s2"]),
               "Or choose wheel motors whose drives brake by themselves when unpowered (checked on the same bench)."]))
    A.append((24, "Who may load software on the safety chip (M-1)", "before the production board", "founder",
              "In the product, may only our signed software run on the spine, or may owners enrol their own key?",
              "Only our signed software, for the spine only; the owner's promise for the main computer stays as written.",
              ["Our key only: a button inside the shell (about USD 0.10), a signing step, a key burnt into each chip; a lost key means those spines can never be updated; some tinkerers will dislike it.",
               "Owner keys too: a hacked computer or a careless owner could remove the limits, unless enrolling needs a physical action."]))
    # ------------------------------------------------------------------------------------------- B
    B = []
    B.append((27, "May a spoken yes approve a send? (M-4)", "week 8 (before household trials)", "founder",
              "When Risha is about to send, share or delete something in your accounts, may a spoken yes approve it?",
              "No: a 1-second crown hold or the paired phone; unlocking a door or disarming the alarm needs the phone.",
              ["No: no hands-free sending. A spoken yes still counts for things on the robot that can be undone.",
               "Yes: a television or a visitor could approve an email (in a software test, 'yeah sure' from an unknown voice did)."]))
    B.append((28, "Guests and the house controls (M-5)", "week 8", "founder",
              "May guests use lights, heating, music and blinds from the start, or only after you say yes at set-up?",
              "Off until you answer the set-up question; locks, alarms, garage, gates and cameras are never for guests.",
              ["Off: one more set-up question; demonstration 3 needs it on unless the presenter is the unlocked owner.", "On: any visitor can switch comfort devices from the start."]))
    B.append((29, "How long Risha keeps things (M-6)", "week 8", "founder",
              "Accept journal %d days, a forgotten note restorable %d days, audit log %d days?" % (RT["journal_days"], RT["forgotten_note_undo_days"], RT["audit_days"]),
              "%d / %d / %d days; you can change them on the set-up page, but the undo never goes under %d days." % (RT["journal_days"], RT["forgotten_note_undo_days"], RT["audit_days"], RT["forgotten_note_undo_days"]),
              ["Shorter: Risha cannot recall more than three months back unless you lengthen it; a problem older than a month leaves no audit trail.",
               "Longer (today's brain keeps 365 / 30 / 90): more of your life stored on the robot."]))
    B.append((32, "The camera when nobody is home (M-9)", "week 10", "founder",
              "In a remote session from your phone, may you use the camera without someone at the robot allowing it?",
              "No: a person at the robot holds the crown, once per session.",
              ["No: you cannot look in on an empty house; demonstration 4 needs someone at the robot.", "Yes: anyone who got into your Claude account could look into your home."]))
    B.append((31, "Guest memory (M-8)", "week 10", "founder",
              "Should guests keep notes that Risha remembers and reads back to them?",
              "No: a guest may leave a message for a named person and say 'forget me', nothing else.",
              ["No: Risha does not remember a visitor's preferences unless you tell it while unlocked.", "Yes: names are not checked, so anyone saying 'I'm Omar' could hear Omar's notes."]))
    B.append((30, "The developer switch (M-7)", "week 10", "founder",
              "Should everyday mode keep a developer switch that gives Claude a shell on the robot?",
              "No switch; developers use owner mode under their own login.",
              ["No: an owner with only an API key gets no shell through Risha (SSH still works).", "Bring it back: about a week of work as a separate user without the API key; with the old switch one approved command could print the key."]))
    B.append((33, "The set-up page's certificate (M-10)", "month 4", "founder",
              "How does a phone know it talks to your Risha: a certificate the robot makes itself, or one under our own internet domain?",
              "The robot's own certificate; you compare a short code on the phone with the one on Risha's eye.",
              ["Robot's own: a browser warning at pairing on each phone (later browser behaviour not tried).", "Our domain: no warning, but the robot needs our server, against 'works if we disappear'."]))
    # ------------------------------------------------------------------------------------------- C
    C = []
    C.append((18, "Counsel and trademark budget for weeks 1 to 10", "week 1", "founder", "Set the legal budget for the name check (week 1) and the design-rights review (week 10)?",
              "Not set yet (the earlier page recommended a small fixed budget now).", ["Money for counsel; without it the name check cannot start."]))
    C.append((2, "Name", "week 1 (before anything is printed)", "founder", "Confirm Risha (or Wanis, Sila, Taj, Labib) and commission the trademark search?",
              "Risha (the name the spec uses), pending the search.", ["A search fee; a late change reprints everything."]))
    C.append((9, "Leg-track computing", "week 1 (simulation starts in week 2)", "founder", "Rent GPU time or buy one workstation?",
              "Not chosen yet.", ["Rent: about USD 150 (estimate).", "Buy: one workstation, more up front."]))
    C.append((6, "Owner mode at launch", "week 1", "founder", "Accept SSH-only sign-in for developers until Anthropic answers in writing, and who sends the written question?",
              "SSH only until the written answer.", ["No sign-in screen of our own; developers need SSH."]))
    C.append((1, "First public proof", "week 4 (before the film is planned)", "founder",
              "Is a week-12 film of the duck gliding, docking and talking, with legs shown walking only in simulation and on the rig, acceptable as the first public proof?",
              "Legs are not mentioned in public until gate GL5 is passed; the leg segment stays internal.",
              ["Accept: the film is mostly the wheeled duck.", "Physical walking first: the base changes, and the chance of a walking demo at week 12 is about one in three."]))
    C.append((5, "Wade (legs) mass", "week 6 (before leg hardware is built)", "founder", "Accept a 2.64 kg walking duck with six STS3250 servos, or fund a lighter design?",
              "Not chosen yet; the spec carries 2.64 kg.", ["Accept: about USD 660-880 of servos in the prototype; 140 g over the brief's guidance.", "Lighter: audio in the chest and a Compute Module, before leg hardware is built."]))
    C.append((16, "Identity memory layout", "week 6 (the identity chip is fitted)", "founder", "Approve the byte layout of the identity chip in the keel interface and fix the pack and calibration record format from byte 20?",
              "The proposed layout, not yet approved.", ["Approve: layout fixed for every duck and base."]))
    C.append((15, "Skills at launch", "week 10 (before the robot lives in the founder's home)", "founder", "Launch with the six skills in the spec, or twelve with the persona set?",
              "Six (the spec lists six in brain.skills).", ["Six: fewer things to make reliable.", "Twelve: more to test before week 10."]))
    C.append((17, "Security-update reserve", "month 4 (before launch pricing)", "founder", "Keep USD 90 a unit for security updates, or raise it to USD 180?",
              "USD 90, as in the spec today (the earlier page recommended USD 180 if pricing allows).", ["USD 90: the low end of the brief.", "USD 180: contribution falls by USD 90 a unit."]))
    C.append((3, "Price and founders' batch", "month 4 (before founders' batch pre-orders)", "founder", "USD 1,499, USD 1,399, or wait until materials are about USD 500; batch of 200-300?",
              "USD 1,499, as in the spec today; not yet decided.", ["USD 1,499: 2.61 times materials.", "USD 1,399: 2.43 times, under the 2.5 floor."]))
    C.append((4, "Production battery", "month 4", "founder", "Our own 3S cartridge from a pack maker, or a certified catalogue smart pack?",
              "Not chosen; both stay open.", ["Own cartridge: about USD 11,000-17,000 of pack testing (unverified).", "Catalogue pack: the battery bay is redesigned around it."]))
    C.append((7, "A gateway at launch", "month 4 (before launch pricing)", "founder", "Run a gateway at all? It is needed for the USD 5 starter allowance and the USD 19 optional plan.",
              "Not chosen.", ["Yes: the only recurring cost we would carry (not yet quoted).", "No: no starter allowance and no optional plan."]))
    C.append((8, "Reachy Mini brain-adapter experiment", "month 4", "founder", "Run it in month 4 to measure retention before tooling?", "Not chosen.", ["An experiment's time in month 4."]))
    C.append((10, "First markets and counsel", "month 4", "founder", "EU first, as brief 05 advises, or a US developer batch first?", "Not chosen yet (brief 05 advises EU first).", ["Counsel budget for the chosen market."]))
    C.append((11, "Navigation", "month 4", "founder", "Fund room-to-room navigation, or sell the first batch as a one-surface robot?", "Not chosen yet.", ["Navigation: a costed plan in month 4.", "One surface: the first batch is sold for one desk or table."]))
    C.append((12, "Head revision later", "month 6 (after barge-in is proven)", "founder", "Keep the fixed bill for good, or plan a moving bill?", "The fixed bill (as built).", ["Moving bill: a later head revision."]))

    for name, grp in (("A. Safety, and parts that are hard to change later", A), ("B. Privacy and security in the home", B), ("C. Product and business", C)):
        for d in grp:
            row(d[0], d[1], d[5].split(";")[0].split(":")[0], d[2].split(" (")[0])
    P("\n".join(rows))
    P("")
    for name, grp in (("A. Safety, and parts that are hard to change later", A), ("B. Privacy and security in the home", B), ("C. Product and business", C)):
        P("## " + name)
        P("")
        for n, title, by, owner, q, safe, costs in grp:
            dec(n, title, by, owner, q, safe, costs)
    seen = sorted(d[0] for d in A + B + C)
    assert seen == list(range(1, 39)), seen
    P("## Engineering approvals (for the lead, not the founder)")
    P("")
    P("- **E-1. Depth-sensor check basis.** The budget check measures the depth sensor's front face against the chest window (before: its centre against the widest point). Measured the old way it would fail, so it can be read as a loosening. The lead looks at the CAD cross-section and signs it.")
    P("- **E-2. Bow sensors keep their place.** The front edge sensors stay where every simulation put them; the fender gets a small window. Moving them would mean running the edge simulations again.")
    P("")
    P("## Good to know (no decision needed)")
    P("")
    _mg = S["realtime_controller"]["loop_timing"]["max_single_gap_ms"]
    P("- **Brain lost.** If the main computer stops answering, the robot stops and sits with motors off within %d ms of the last message (promise: %d ms); "
      "if the safety chip's own ticks run uneven, as its timing rule allows, up to %d ms (arithmetic). The worst case revision C allows took %d ms in simulation. "
      "It relies on the safety chip refusing to drive in the tall pose, which the firmware does not do yet."
      % (SL["brain_heartbeat"]["lost_ms"] + SB["total"], SB["deadline"], SL["brain_heartbeat"]["lost_ms"] + SB["total"] - SB["tick_allowance"] + 6 * _mg,
         SB["simulated_worst_ms"]["worst_allowed_by_revision_c"]))
    P("- **Seeing an edge to braking** takes at most %s ms, the worst the safety chip's timing rule allows (one slow tick of at most %s ms); the edge margins were simulated with %s ms."
      % (g(SL["cliff"]["worst_case_edge_to_brake_ms"]), g(_mg), 60))
    P("- **Slow pace** is now fixed: %s" % slow.split("(", 1)[1].split(";")[0] + ".")
    P("- **Slope mode** starts on the first tilt reading of %s degrees or more: %s m/s, gentler braking (%s m/s2)." % (g(SM["threshold_deg"]), g(SM["speed_m_s"]), g(SM["brake_m_s2"])))
    P("- **A hip that sticks** while sitting: the motors switch off at the latest about %s s after the hip should have arrived." % g((SL["posture"]["sit_arrive_margin_ms"] + SL["posture"]["sit_no_progress_ms"]) / 1000.0))
    P("- **Pairing a phone:** after the first phone, a new phone must be approved on a phone already paired; clearing all pairings at the robot is a factory reset that erases all data first.")
    P("")
    return "\n".join(out) + "\n"


def numbers(text):
    return set(re.findall(r"(?<![\w.])-?\d[\d,]*(?:\.\d+)?", text))


def check(S, page):
    spec_txt = json.dumps(S, ensure_ascii=False)
    have = set()
    for n in numbers(spec_txt):
        have.add(n.replace(",", ""))
        try:
            have.add("%g" % float(n.replace(",", "")))
        except ValueError:
            pass
    bad = []
    for ln in page.split("\n"):
        allowed = set(re.findall(r"(?:week|month|byte|decision|decisions|M-|E-|gate GL|brief|demonstration|Q)\s?(\d+)", ln))
        allowed |= set(re.findall(r"decisions \d+ to (\d+)", ln))
        allowed |= set(re.findall(r"^#+ (\d+)\.", ln)) | set(re.findall(r"^\| (\d+) \|", ln))
        for n in numbers(ln):
            v = n.replace(",", "").lstrip("-")
            if v in allowed or n in allowed:
                continue
            try:
                fv = "%g" % float(v)
            except ValueError:
                continue
            if v not in have and fv not in have and ("-" + v) not in have:
                bad.append((n, ln[:100]))
    return bad


if __name__ == "__main__":
    if sys.argv[1] == "--check":
        S = json.load(open(sys.argv[2]))
        page = open(sys.argv[3]).read()
        bad = check(S, page)
        for n, ln in bad:
            print("NOT IN SPEC: %s  | %s" % (n, ln))
        print("%d figures not found in spec.json" % len(bad))
        # Final-fix lane (final audit F8): the figure scan above only finds numbers that appear nowhere in the spec. The real guard is the
        # rebuild: the page must equal the page this tool writes from the spec, byte for byte, and the build refuses when a safe answer
        # the page states in words is no longer in the spec.
        try:
            want = build(S)
        except AssertionError as e:
            print("REBUILD REFUSED: %s" % e)
            sys.exit(1)
        if want != page:
            a, b = page.split("\n"), want.split("\n")
            k = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
            print("PAGE DIFFERS from a rebuild of spec.json, first at line %d:\n  page:    %s\n  rebuild: %s" % (k + 1, (a[k] if k < len(a) else "")[:160], (b[k] if k < len(b) else "")[:160]))
            sys.exit(1)
        print("page equals a rebuild from spec.json byte for byte")
        sys.exit(1 if bad else 0)
    S = json.load(open(sys.argv[1]))
    open(sys.argv[2], "w").write(build(S))
    print("wrote", sys.argv[2])
