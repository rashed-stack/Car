#!/usr/bin/env python3
"""Reconcile lane: turn the three mind-lane patches into the fixed lane patches and one mind.patch.json.

    python3 reconcile_lanes.py <candidate spec.json> <proposals-mind folder>

Reads the lane patches as the lanes left them (evidence-reconcile/lanes-before/*.patch.json), applies every change the
verifiers asked for (CTRL-verdicts.md, POSES-verdicts.md, SEC-verdicts.md) and the conflict resolutions, re-bases
every "old" value on the candidate as it is now, and writes:
    ctrl.patch.json, poses.patch.json, sec.patch.json   (the fixed lane patches, each valid on its own on the candidate)
    mind.patch.json                                     (control, then poses, then security, one ordered file)
    evidence-reconcile/rebase_log.json                  (every "old" value that moved)
The knock forces at H2 28 come from this lane's re-run on the current candidate (evidence-reconcile/revc_knock_h2_28.json).
"""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools"))
import apply_patch as AP  # noqa: E402  (design/rev-c/tools/apply_patch.py)

SPEC, FOLDER = sys.argv[1], sys.argv[2]
BEFORE = os.path.join(FOLDER, "evidence-reconcile", "lanes-before")
EVID = os.path.join(FOLDER, "evidence-reconcile")


def load(name):
    return json.load(open(os.path.join(BEFORE, name)))


def find(ops, path):
    hits = [o for o in ops if o["path"] == path]
    if len(hits) != 1:
        raise SystemExit("expected exactly one op at %s, found %d" % (path, len(hits)))
    return hits[0]


def drop(ops, path):
    ops[:] = [o for o in ops if o["path"] != path]


def insert_after(ops, path, new_op):
    i = [k for k, o in enumerate(ops) if o["path"] == path][0]
    ops.insert(i + 1, new_op)


def note(op, text):
    op["reconcile"] = (op.get("reconcile", "") + " " + text).strip()


# ---------------------------------------------------------------- control lane
ctrl = load("ctrl.patch.json")
HB = "safety_limits.brain_heartbeat"

# Q21 (a): keep brake_from_floor_confirmed_cap (sim/exp_glide.py and gen_limits read it); it is the level figure, not in total.
drop(ctrl, HB + ".sit_budget_ms.brake_from_floor_confirmed_cap")
o = find(ctrl, HB + ".sit_budget_ms.basis")
o["new"] = ("Conservative sum, worst case of every revision C mode: brake from the highest wheel rim speed allowed (0.18 m/s; "
            "arcs and spins are lower) at the lowest brake rate (1.8 m/s2, slope mode), 100 ms; then the hips from TALL to SIT at "
            "the reflex rate; then motor enable off; plus six ticks of the 7 ms design-limit loop (total_terms). "
            "brake_from_floor_confirmed_cap (90 ms, the level brake at 2.0 m/s2) is kept for the body-side tools (sim/exp_glide.py) "
            "and is not part of total. Revision C drives only standing, so braking and a tall-to-sit never happen in the same sit; "
            "the sum covers both. It holds only while the spine enforces wheels.travel_poses and wheels.arc_rule: in simulation a "
            "spine that still lets the outer wheel reach 0.24 m/s in TALL took 1428 ms (72 ms to spare), and over the TCP host "
            "build a tall arc took 1403 to 1412 ms, over this budget. A slow or jammed hip servo can miss the deadline; "
            "safety_limits.posture.sit_done_rule bounds how long the motors then stay on")
note(o, "Q21 verifier (a), (c): brake_from_floor_confirmed_cap kept, not deleted; TCP tall-arc figure added.")
insert_after(ctrl, HB + ".sit_budget_ms.basis", {
    "op": "add", "path": HB + ".sit_budget_ms.total_terms",
    "new": ["brake_from_highest_wheel_speed", "hips_tall_to_sit_at_45_deg_s", "motor_enable_off_after_sit", "tick_allowance"],
    "why": "Names the terms of total, so that the kept level figure brake_from_floor_confirmed_cap is not added by mistake.",
    "source": "Q21", "reconcile": "Added by the reconcile lane (Q21 verifier item a)."})
o = find(ctrl, HB + ".sit_budget_ms.simulated_worst_ms")
o["new"]["basis"] = ("Firmware host simulation (test_ctrl_revc, 2026-12-04), last heartbeat to seated with motor enable low, worst "
                     "over 5 to 7 loop alignments, loop periods 5, 6 and 7 ms; brake 2.0 m/s2 build (re-run by the verifier, "
                     "byte-identical) and a private 1.8 m/s2 build for the slope-mode rows (control lane only, not repeated). "
                     "Simulation only; nothing has run on hardware")
note(o, "Basis says which rows were repeated.")
o = find(ctrl, HB + ".deadline_basis")
o["new"] = ("The 1.5 s runs from the last heartbeat the spine received: detection (lost_ms, 100 ms, two heartbeat periods: one "
            "missed beat brings the link down when the next beat is due and even slightly late) plus sit_budget_ms.total (1300 ms, "
            "tick allowance included) is 1400 ms, which must stay at or under the 1500 ms deadline (100 ms to spare at loop "
            "periods up to the 7 ms design limit, realtime_controller.loop_timing). The budget is claimed only once the spine "
            "refuses wheels in TALL and enforces the arc rule")
note(o, "Q21 verifier (b), (c).")
o = find(ctrl, HB + ".lost_after_missed_beats")
o["path"] = HB + ".lost_after_heartbeat_periods"
o["why"] = ("lost_ms is two heartbeat periods (2 x 50 ms). It is not 'two missed beats': the spine checks the link timer before "
            "it reads the next frame, so one missed beat with the next beat 1 ms late already brings the link down (verifier test)")
note(o, "Q21 verifier (b): renamed from lost_after_missed_beats.")

# Q1: honest 'why', cliff sampling on a time base.
o = find(ctrl, "realtime_controller.loop_timing")
o["new"]["why"] = ("The brain-lost budget (tick_allowance) was measured in the firmware host simulation at loop periods of 5, 6 "
                   "and 7 ms. The edge margins were simulated with a 60 ms edge-to-brake time, not with a loop period; at a 7 ms "
                   "loop the edge-to-brake time is about 53 ms by arithmetic (cliff readings up to 14 ms apart), inside the 60 ms, "
                   "not simulated. Above 7 ms the spine stops and sits instead of running on figures that were never checked")
o["new"]["cliff_sampling_rule"] = ("Each cliff sensor is read on a 10 ms time base (safety_limits.cliff.sensor_sample_period_ms), "
                                   "not on every second loop tick: a read falls on the first tick at or after its 10 ms mark, so "
                                   "at a 7 ms loop two readings are at most 14 ms apart and 10 ms apart on average. Today's "
                                   "firmware reads them every second tick (14 ms apart at a 7 ms loop): that changes")
note(o, "Q1 verifier: why reworded; cliff sampling rule added.")

# Q2: an upper bound for a hip that never arrives.
o = find(ctrl, "safety_limits.posture.sit_done_rule")
o["new"] = ("A sit (reflex or commanded) counts as done only when both hips are measured within 3 deg of the sit angle; motor "
            "enable goes low 200 ms after that. If a hip is not there sit_arrive_margin_ms (300 ms) after the planned arrival, the "
            "spine raises SERVO_STALL for that hip and keeps driving the hips while they still move. Motor enable goes low at the "
            "latest, and never before the planned arrival plus sit_arrive_margin_ms, when a hip has moved less than 1 deg in "
            "sit_no_progress_ms (500 ms), when the stall rule makes a hip limp (torque.stall_ms_to_limp), or sit_give_up_ms "
            "(10000 ms) after the planned arrival, whichever comes first; the robot then rests unpowered where the hips stopped. A "
            "jammed hip so keeps the motors on at most about 0.8 s past the planned arrival, a slow hip at most 10 s. What the body "
            "does when the hips lose power part-way down is not simulated: bench check")
note(o, "Q2 verifier: upper bound added.")
insert_after(ctrl, "safety_limits.posture.sit_arrive_margin_ms", {
    "op": "add", "path": "safety_limits.posture.sit_no_progress_ms", "new": 500,
    "why": "A hip that moves less than 1 deg in 500 ms after the stall margin is treated as jammed: motor enable goes low.",
    "source": "Q2", "reconcile": "Added by the reconcile lane (Q2 verifier)."})
insert_after(ctrl, "safety_limits.posture.sit_no_progress_ms", {
    "op": "add", "path": "safety_limits.posture.sit_give_up_ms", "new": 10000,
    "why": "Upper bound for a slow hip: the review fixers' slowest case (5 deg/s) arrived at 8245 ms, inside it.",
    "source": "Q2", "reconcile": "Added by the reconcile lane (Q2 verifier)."})

# Q4: stale time as readings; corrected why; bench gate; P-14 depth cross-check answered.
o = find(ctrl, "safety_limits.cliff.stale_reading")
o["new"] = {
    "stale_after_readings": 2,
    "stale_after_ms": 20,
    "rule": ("A cliff sensor whose reading counter has not advanced over two scheduled readings (20 ms at the 10 ms sampling, up "
             "to 28 ms at a 7 ms loop) counts as giving no reading: the cliff reflex runs (reason NO_FLOOR) under the normal "
             "trigger, and if it stays stale for 50 ms more the spine raises CLIFF_SENSOR"),
    "driver_contract": "Each cliff sensor reading carries a counter (or a fresh flag) set by the driver only when the sensor delivers a new range",
    "why": ("Today a stale sensor reaches the brake only through the fault path, 65 ms after its last update: 5 ms (0.9 mm at "
            "0.18 m/s) beyond the 60 ms edge-to-brake time the revision C margins were simulated with. Through the no-reading "
            "trigger it brakes within about 50 ms (arithmetic, not simulated)"),
    "bench_gate": ("At a 7 ms loop with every bus running, one hour of driving on a safe floor: no stop caused by a stale reading. "
                   "If there are false stops, the counter rule moves to three readings and the figures are re-checked"),
    "depth_cross_check": ("Not added in revision C (review P-14 leftover): a sensor that keeps updating with a wrong range is not "
                          "cross-checked by the depth camera. It stays an open point for the week-7 edge bench, which decides "
                          "whether it is needed. Brown-out behaviour is also left to the bench"),
}
note(o, "Q4 verifier (a), (b), (c) and X5.")

# Q7 / X3 / poses C3: one knock approach figure (11, poses lane, safety_limits.knock.approach_n1_deg).
o = find(ctrl, "safety_limits.knock.firmware_figures")
ff = o["new"]
ff.pop("approach_n1_deg")
ff.pop("approach_basis")
ff = {"approach": ("safety_limits.knock.approach_n1_deg (11 deg of N1, measured on the revision C 3D model at the knock pose; "
                   "limits.json knock_approach_cdeg 1100)"), **ff}
ff["reach_rule"] = ("KNOCK is refused when the depth sensor's surface is more than surface_tolerance_mm (10 mm) from the knock "
                    "pose's reach, either way. Inside that band a surface more than about 2 mm below the reach is a harmless miss: "
                    "the spine never drives N1 past 73 deg, so the bill does not touch it (safety_limits.knock.reach_band_mm). "
                    "The 25 mm approach starts 15 mm above the highest surface admitted")
o["new"] = ff
note(o, "Q7 verifier, X3, poses C3: approach figure removed here; the one figure is safety_limits.knock.approach_n1_deg = 11.")

# Q10: shell opened, RP2350 facts marked, no narrowing of the owner key before the founder decides.
o = find(ctrl, "safety_limits.firmware_update")
o["new"] = ("Prototype: the spine is updated only with its BOOTSEL button held at power-up (physical presence; the button is "
            "reached only with the shell opened, factory and repair, electronics.service_access); the USB reset paths (1200-baud "
            "and vendor reset interface) are compiled out and the build fails if they come back, so no program on the Pi can put "
            "the spine into its bootloader. Production: RP2350 secure boot (signed images, key hash and anti-rollback version in "
            "one-time memory: from memory, to confirm on the chip), images signed with a key held off the robot; the Pi cannot "
            "update the spine. Whether an owner may also enrol a signing key for the spine is an open founder decision; until it "
            "is answered brain.no_brick is unchanged")
note(o, "Q10 verifier (a), (b), (c); also resolves the hatch/shell clash with the security lane (Q30).")

# Q24: light state in SIM_STATUS; SIM_STATUS is new.
o = find(ctrl, "realtime_controller.host_build_telemetry")
o["new"]["scope"] = ("Host and simulated builds only (the differential test between the C++ spine and the brain's virtual "
                     "controller); none of it is sent by the chip build. SIM_INPUT exists and gains bits; SIM_STATUS is a new "
                     "message (protocol minor version step)")
o["new"]["required"][3] = "SIM_STATUS: the light state (pattern, colour, timer left), to compare lights"
note(o, "Q24 verifier: light state moved from STATUS to SIM_STATUS.")

# Founder questions as open decisions (the spec carries the question; the default stays as written).
ctrl.append({"op": "add", "path": "open_decisions[+]",
             "new": ("Spine firmware signing: production spines accept only images signed with the company key, so owners cannot "
                     "load their own safety-controller software (the owner-key promise in brain.no_brick then covers the Pi's "
                     "software only); or an owner may enrol a key for the spine too. Default until decided: company key only for "
                     "the spine, brain.no_brick text unchanged. [Decide before the production board. Owner: founder.]"),
             "why": "Control lane founder question F-1 (Q10), carried in the spec as a question, not as a decision.",
             "source": "Q10", "reconcile": "Added by the reconcile lane (Q10 verifier a)."})
ctrl.append({"op": "add", "path": "open_decisions[+]",
             "new": ("Stop button sense contact: change it to normally closed so that a broken sense wire reads as 'pressed' "
                     "(cost 0 to 2 USD a robot and up to about 2 g, to be quoted; CAD must check the 14 mm hole), or keep today's "
                     "contact (the hardware cut is the same; only the software latch is lost if the wire breaks). Default: "
                     "normally closed. [Decide before the spine carrier board. Owner: founder.]"),
             "why": "Control lane founder question F-2 (Q8).", "source": "Q8",
             "reconcile": "Added by the reconcile lane (Q8 verifier: cost as an unquoted range)."})

# ---------------------------------------------------------------- poses lane
poses = load("poses.patch.json")
KO = "safety_limits.neck_head_keepout"
o = find(poses, KO + ".head_clearance")
o["new"]["joint_end_stops"] = ("The joint table keeps the H2 hard range -30 to 35 (soft -28 to 33). Between the H2 and H3 servo "
                               "cases the 3D model gives 0.44 mm at -30 and 0.00 mm at +35, so the servo's own stop at +35 is a "
                               "touch. Commanded pitch is held to -28 to 29. Whether the joint range becomes -30 to 31 (soft -28 "
                               "to 29) or the parts move is the mechanical owner's call (open)")
note(o, "Poses C5: end-stop gaps written down for the mechanical owner.")
o = find(poses, KO + ".single_source")
o["new"]["today"] = ("Not yet true everywhere: the brain still keeps its own expressions file "
                     "(brain/risha_brain/data/expressions.json) and its revision B range (tool_defaults.json head_pitch_rev_b), and "
                     "integration keeps collision_free.json. The brain loader and the cross_check comparison are not written yet "
                     "(brain and integration owners' to-do)")
note(o, "Poses X2.")
o = find(poses, "safety_limits.knock.tip_speed_basis")
o["new"] = ("Revision C model, N2 52, H2 28: at 10 deg/s of N1 the bill tip moves 29 mm/s along its arc (166 mm from the N1 axis) "
            "and 21 to 24 mm/s towards a flat surface (24.4 at the start of the slow phase, 21.2 at contact); tip_speed_max_m_s "
            "(0.025) is the speed towards the surface")
note(o, "Poses Q16 verifier: 21 to 24 mm/s.")
o = find(poses, "contact_forces_N[where=Bill tip during a knock].simulated_N")
rows = json.load(open(os.path.join(EVID, "revc_knock_h2_28.json")))["rows"]
bys = {k: {"impact_N": round(v["peak_N"], 2), "held_N": round(v["steady_N"], 2)} for k, v in rows.items()}
o["new"] = {"held_N": max(v["held_N"] for v in bys.values()), "impact_N": max(v["impact_N"] for v in bys.values()),
            "by_surface_error_mm": bys,
            "basis": ("Revision C profile with the poses lane's knock pose (N2 52, H2 28): sim/exp_revc.py knock (DYN's script, "
                      "unchanged) re-run by the reconcile lane on the current candidate (2522 g) with only "
                      "expressive_poses_deg.knock.H2 set to 28; 25 mm slow approach, N1 capped at 0.40 N-m for the whole descent, "
                      "press 3 deg past measured contact (the sim does not apply the spine's N1 73 deg clamp, so its press is "
                      "deeper than the spine's on surfaces at or below nominal: conservative); surface 10 mm low to 12 mm high; "
                      "contact stiffness and damping are estimates. Held force 7.74 N against the 8 N limit is a margin of "
                      "0.26 N (3 percent) in a model whose head mass at the tip is unverified: the force plate at the safety week "
                      "must confirm it. The same run at H2 32 gives 7.81 N held and 8.12 N impact (the candidate's row)")}
note(o, "Re-based: old value moved (other team's reconcile, 8.14 -> 8.12); new value re-run on the current candidate (8.42 -> 8.39).")
poses.append({"op": "add", "path": "open_decisions[+]",
              "new": ("Revision C head look-up limit: accept 29 degrees (the pitch and roll motors keep at least 0.61 mm apart in "
                      "the 3D model; look up and the knock's head angle drop by 4 degrees) until the mechanical owner makes room, or "
                      "keep 33 degrees with a 0.09 mm gap that the neck rig will probably find rubbing. Default: 29 degrees. [Decide "
                      "by week 2 (neck rig). Owner: founder, with the mechanical owner.]"),
              "why": "Poses lane founder question F-1 (Q23).", "source": "Q23",
              "reconcile": "Added by the reconcile lane: the lane put it only in MASTER_SPEC edit E-9."})

# ---------------------------------------------------------------- security lane
sec = load("sec.patch.json")
PD = "brain.policy_defaults"
o = find(sec, PD + ".house_controls")
hc = o["new"]
hc["classes"]["comfort"] = ("Lights, climate (heating, cooling, fans), media players, covers whose device class is blind, shade, "
                            "curtain or awning, and scenes whose every device is comfort. A guest may use them when the owner "
                            "allows guests; the unlocked owner uses them without being asked")
hc["scenes"] = ("A scene, script or automation is comfort only if every device it sets is a comfort row. setupd reads the devices "
                "a scene sets from the house server; a scene that sets a lock, alarm panel, garage or gate cover, camera or any "
                "security row, or whose devices it cannot read, is security")
hc["named_calls"] = ("A call that names a device by name or area instead of by entity (Home Assistant's assistant tools, for "
                     "example HassTurnOn {name: 'Porch'}) is resolved against the house server's device list to the owner's "
                     "table rows: exactly one comfort row makes it comfort; no match, several matches or any security row makes "
                     "it security")
hc["offline"] = ("The offline intent grammar follows the same classes: offline a guest gets comfort devices only and security "
                 "devices are refused to guests; the owner uses the paired phone on the home network (setupd needs no internet)")
hc["tests"] = ("The brain test runs the lane's 16 calls against a fixture owner table (guest switch off and on), plus a scene "
               "containing lock.front (refused to a guest), a name call that matches one comfort light (allowed with the switch "
               "on) and a name call that matches two devices (refused)")
note(o, "Q25 verifier (a), (b), (c).")
o = find(sec, PD + ".confirmation")
c = o["new"]
c["physical"] = ("Crown hold: a touch held at least 1.0 s on the crown zone, started after the question has finished while the "
                 "eyes show the confirm ring. A stroke or tap (petting) does not count. While the confirm ring shows, such a hold "
                 "is an answer and does not wake Risha or interrupt it; outside the confirm ring a touch keeps its wake and "
                 "interrupt meaning (sensors touch_crown)")
c["spoken_yes"] = ("Counts only for actions that stay on the robot and can be undone: forgetting a note (kept restorable at least "
                   "7 days, brain.retention). For anything that leaves the robot, costs money or touches a security device a spoken "
                   "yes is not an answer; the robot repeats how to answer once")
c["phone_only"] = "Unlocking, disarming or opening a security device, and viewing or switching off a house camera, need the paired phone"
note(o, "Q26 verifier (b), (c), (d).")
o = find(sec, PD + ".connector_table")
t = o["new"]
t["money_lock"] = ("A tool is locked to never, and the page offers no other choice for it, when its name or description has a "
                   "payment word in any supported language (pay, buy, order, checkout, transfer, charge, invoice, subscribe, top up, "
                   "donate, bet and the like), when its input has a money field, or when the owner marks the server as a shop, "
                   "bank or payment service (then every tool of it; setupd asks this for every server). At every call mindd refuses "
                   "again any call whose name has a payment word, whose input has a money field, or whose input holds a value that "
                   "looks like money (an IBAN pattern, or a number with a currency code or sign such as '500 EUR' or '$20'), "
                   "whatever the table says")
t["money_fields"] = ("Matched on the whole field name, normalised to lower-case snake_case (paymentMethod becomes payment_method): "
                     "amount, price, total, total_price, total_amount, currency, currency_code, payment_method, card_number, "
                     "iban, bic, swift, account_number, and their translations. A part of a name does not count, so card_id, "
                     "total_results and quantity stay ordinary. A bare number in a field named value on a server not marked as a "
                     "bank is not caught at call time; it is caught at add time only (payment word in the description, or the "
                     "server marked as a bank)")
t["tests"] = ("Deny for the unlocked owner, even with a table row 'allow': finalize {amount, currency}, submit {payment_method, "
              "total}, a call with an IBAN string, and bank__move {from, to, value} on a server marked as a bank. Stay as the "
              "table says: a card_id tool, a search with total_results and a shopping-list quantity. A table written by the "
              "risha user is refused at load. A mutant that drops the field rule is caught")
t["local_servers"] = ("MCP servers the owner adds that run on the robot run as their own user (mcp), with no access to the API "
                      "key file, the state folder or the memory book. mindd starts each one through a systemd template unit "
                      "(one instance per server, User=mcp) that a polkit rule lets the risha user start and stop, and nothing "
                      "else; not yet built or tested. Servers reached over the network are preferred")
note(o, "Q17 verifier (a), (b), (c).")
o = find(sec, "brain.unix_users")
o["new"] = o["new"] + (" setupd as `setup` gets, through polkit rules and nothing more, control of the Wi-Fi connection and the "
                       "set-up access point (NetworkManager) and start and stop of the product-mode and owner-mode units; "
                       "docs/RUN_ON_ROBOT names the rules and directory owners (not yet written).")
note(o, "Q17 verifier (c).")
o = find(sec, "brain.local_page")
lp = o["new"]
lp["pairing"] = ("The first phone is paired at the robot: while no phone is paired (first boot, or after a factory reset) the eyes "
                 "show the set-up ring; hold the crown 3 s and the page on the phone asks for the 6-digit code the left eye then "
                 "shows (never spoken). Every later phone needs approval: on an already paired phone, during an owner unlock, tap "
                 "'pair a new phone'; only then do the eyes show the set-up ring, for 120 s, and the new phone is paired after its "
                 "code and a confirm on the approving phone; every paired phone is told. The code is single-use, valid 120 s; 5 "
                 "wrong codes end pairing for 15 minutes. At most 4 paired phones, each named and removable on the page")
lp["transport"] = ("HTTPS only, with a per-device certificate made on first boot and again after a factory reset; its fingerprint "
                   "is shown on the eye during pairing (not printed on the card, which is printed before first boot). The "
                   "browser warns at pairing and the guide says what to compare; how each browser behaves later has not been "
                   "tried, and some may warn again. HTTP answers only with a redirect. The page listens on the home network and "
                   "the set-up access point only, and refuses requests from public addresses")
lp["lost_phone"] = ("Unpair it from another paired phone. With none left, the only way at the robot is a factory reset "
                    "(brain.secrets_at_rest.factory_reset), which erases keys, memory and every pairing; no gesture removes the "
                    "pairings and keeps the data")
note(o, "Q27 verifier (a), (b), (c), (d).")
o = find(sec, "brain.secrets_at_rest")
s = o["new"]
s["product"] = ("Compute Module 5 with eMMC (no removable card), signed boot locked at the factory so only our signed software (or "
                "software signed with an owner key enrolled under brain.no_brick) runs and can use the OTP key")
s["owner_key_enrol"] = ("Enrolling an owner signing key (brain.no_brick) first erases the data partition's key slots, as a factory "
                        "reset does, so software signed with a new key never sees the old data. From memory, to confirm in week 1: "
                        "on the Pi the boot key hash in OTP can be written only once, so an owner key would be checked in a later "
                        "boot stage")
s["what_a_thief_can_still_do"] = s["what_a_thief_can_still_do"] + (". A thief cannot pair a phone without a factory reset, which "
                                                                   "erases the data first (brain.local_page)")
s["factory_steps"] = ("OTP provisioning, the signing-key ceremony and printing the password card are factory process steps with a "
                      "cost to be quoted (not a BOM line)")
note(o, "Q28 verifier (b), (c); X5.")
o = find(sec, "electronics.eye_board_radio")
e = o["new"]
e["production"] = ("The eye driver on the head board is a microcontroller without any radio (RP2350 class with QSPI memory for "
                   "the frames, or another radio-less part the eye designer proves at 60 fps). Two 466 x 466 frames at 2 bytes a "
                   "pixel are 868 KB, more than the RP2350's 520 KB on-chip memory, so the single-driver design is unproven. "
                   "Fallback: one radio-less driver per eye (cost estimate needed). Line 'Eyes: two bare 1.43 in AMOLED panels, "
                   "driver, domes' keeps its USD 28 estimate, unverified. Its firmware is signed and its USB update path is closed "
                   "in production")
e["gate"] = ("Production eye driver shown at 60 fps on two panels on the bench before the head board is laid out (no date yet)")
note(o, "Q29 verifier.")
o = find(sec, "brain.memory[2]")
o["new"] = o["new"].replace("are discarded at once.", "are discarded at once (a visiond requirement; visiond is not yet built or tested).")
note(o, "Q20 verifier (c).")
o = find(sec, "brain.retention")
o["new"]["owner_may_change"] = ("On the local page the owner may shorten the journal to 0 days, the undo to 7 days at the "
                                "shortest (a forget and a guest's 'forget me' must stay undoable; the owner can still delete one "
                                "forgotten note at once from the paired phone) and the audit to 7 days; lengthen the journal up to "
                                "365 days, the undo up to 30 and the audit up to 90. 'Erase everything' empties memory, journal, "
                                "undo copies, messages and the audit log at once")
note(o, "Q13 verifier: undo minimum 7 days.")
o = find(sec, "brain.privacy_notice")
o["new"]["box_text"] = ("Risha keeps no audio or video recordings, and photos you ask for are not kept in everyday mode. To "
                        "understand you, what it hears is sent as text, with a few of its notes and any photo it takes when asked "
                        "to look, to Claude by Anthropic, and to a speech service if you turn on cloud voice. It keeps short "
                        "written notes in a memory book you can read, change and erase. Fold the crest to cut the camera and "
                        "microphones off in hardware.")
note(o, "Q20 verifier (a), (b).")
o = find(sec, PD + ".guest_memory")
g = o["new"]
g["leave_message"] = ("A guest may leave a message for a named person. It is kept in the memory book's messages section, outside "
                      "the memory excerpt that goes into the prompt; on delivery the robot reads it out word for word and says it is "
                      "a guest's message; it never takes part in a turn that can use the owner's tools. It is given to whoever "
                      "later says that name (names are not checked, and the robot tells the sender so), deleted once delivered, and "
                      "kept at most brain.retention.undelivered_message_days")
g["forget_me"] = ("A guest may say 'forget me'. Notes under the name they give are moved to the undo copies (restorable for "
                  "brain.retention.forgotten_note_undo_days), out of the prompt at once, and the owner gets a notice on the local "
                  "page with a one-tap restore. 'Forget me' never applies to the owner's own name")
note(o, "Q31 verifier (b), (c).")
mem0 = {"op": "set", "path": "brain.memory[0]", "old": None,
        "new": ("Plain Markdown on the robot under /var/lib/risha/memory/ on the encrypted data partition (brain.secrets_at_rest): "
                "people.md, places.md, preferences.md, a dated journal/, and the persona in CLAUDE.md."),
        "why": "The memory lives on the encrypted partition; the old path under /home/risha contradicted brain.secrets_at_rest.",
        "source": "Q28", "reconcile": "Added by the reconcile lane (Q28 verifier a)."}
insert_after(sec, "brain.secrets_at_rest", mem0)
offl = {"op": "set", "path": "brain.offline", "old": None, "new": None,
        "why": "Offline, a guest could queue notes and recall memory by keyword; the guest memory rule must hold offline too.",
        "source": "Q31", "reconcile": "Added by the reconcile lane (Q31 verifier a)."}
insert_after(sec, PD + ".guest_memory", offl)
o = [x for x in sec if x["path"] == "open_decisions[+]" and "Retention" in x["new"]][0]
o["new"] = ("Retention: journal 90 days, forgotten notes restorable 7 days, audit log 30 days; the owner may shorten or lengthen "
            "them within limits (undo never under 7 days). Accept, or keep the brain's current 365 / 30 / 90? [Decide by week 8. "
            "Owner: founder.]")
note(o, "Q13 verifier.")
o = [x for x in sec if x["path"] == "open_decisions[+]" and "certificate" in x["new"]][0]
o["new"] = ("Local page certificate: a per-device certificate made by the robot, with a browser warning at pairing and the "
            "fingerprint compared on the eye (no dependency on us; browser behaviour not yet tried), or a certificate under our own "
            "domain (no warning, needs our server). [Decide by month 4. Owner: founder.]")
note(o, "Q27 verifier (b), (d).")

# ---------------------------------------------------------------- re-base on the candidate and write
cand = json.load(open(SPEC))
offline_old = AP.get(cand, "brain.offline")
offl["old"] = offline_old
offl["new"] = offline_old.replace(
    "dictated notes queued for Claude, recall of stored memory by keyword,",
    "dictated notes queued for Claude (from the unlocked owner only; a guest's 'remember' is refused, or kept as a message for "
    "a named person: brain.policy_defaults.guest_memory), recall of stored memory by keyword (for the unlocked owner only),")
assert offl["new"] != offline_old
mem0["old"] = cand["brain"]["memory"][0]

rebase = []


def rebase_patch(name, ops, base):
    """Re-read every 'old' value from the spec the ops are applied to, in order; log what moved."""
    spec = copy.deepcopy(base)
    for i, op in enumerate(ops):
        if op["op"] in ("set", "delete"):
            cur = AP.get(spec, op["path"])
            if not AP._eq(cur, op["old"]):
                rebase.append({"lane": name, "index": i, "path": op["path"], "lane_old": op["old"], "candidate_old": cur})
                op["old"] = cur
        spec = AP.apply_ops(spec, [op])
    return spec


for name, ops in (("ctrl", ctrl), ("poses", poses), ("sec", sec)):
    rebase_patch(name, ops, cand)            # each lane alone on the candidate
mind = ctrl + poses + sec
rebase_patch("mind", mind, cand)             # and in order, one after the other

for name, ops in (("ctrl", ctrl), ("poses", poses), ("sec", sec), ("mind", mind)):
    with open(os.path.join(FOLDER, name + ".patch.json"), "w") as f:
        json.dump(ops, f, indent=1, ensure_ascii=False)
        f.write("\n")
with open(os.path.join(EVID, "rebase_log.json"), "w") as f:
    json.dump(rebase, f, indent=1, ensure_ascii=False)
print("ctrl %d, poses %d, sec %d, mind %d operations; %d re-based old values" % (len(ctrl), len(poses), len(sec), len(mind), len(rebase)))
for r in rebase:
    print("  re-based %s#%d %s" % (r["lane"], r["index"], r["path"]))
