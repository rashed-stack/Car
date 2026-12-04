#!/usr/bin/env python3
"""Reconcile lane: write the non-derived part of proposals/reconcile.patch.json.  Every 'old' value is read from the
spec given; the new values are the lane's decisions (see evidence/RECONCILE.md).  Derived values (masses, centres of
mass, tip angles, the slope basis text) are added afterwards from the tools' output (derive.py, derive_dyn.py).

    python3 build_reconcile_patch.py <spec.json candidate> <out.json>
"""
import copy, json, sys
spec = json.load(open(sys.argv[1]))
ops = []


def find(path):
    # minimal resolver: dots and [name=..] / [n]
    import re
    cur = spec
    for key, sel in re.findall(r"\.?([^.\[\]]+)|\[([^\]]*)\]", path):
        if key:
            cur = cur[key.strip('"')]
        elif "=" in sel:
            f, v = sel.split("=", 1)
            cur = next(x for x in cur if str(x.get(f)) == v)
        else:
            cur = cur[int(sel)] if not sel.startswith('"') else cur[sel.strip('"')]
    return copy.deepcopy(cur)


def setp(path, new, why, src):
    ops.append({"op": "set", "path": path, "old": find(path), "new": new, "why": why, "source": src})


def addp(path, new, why, src):
    ops.append({"op": "add", "path": path, "new": new, "why": why, "source": src})


# ---- F-4 (prove-cad): Wade side of the keel-screw access rule, built into the Wade model
for side, s in (("left", 1), ("right", -1)):
    p = "undercarriages.wade.parts[name=servo_hip_roll_%s].position_mm" % side
    old = find(p)
    setp(p, [old[0], s * 52.0, old[2]], "Hip roll servo 1.5 mm further outboard (inner face y %+.1f) so the 8 mm driver column reaches the rear keel screws; "
         "built into cad wade.py and proved by wade_keel.py (4 of 4 clear)" % (s * 29.5), "F-4")
setp("keel_interface.mechanical.wade_side_access",
     "Revision C, Wade side of the keel-screw access rule (built into the Wade envelope model, cad/risha_cad/wade.py; cad/wade_keel.py: all 4 screws clear "
     "from the floor, battery removed): a 9 mm clearance hole in the pelvis deck and the pelvis shroud under each of the four screws; two 10 mm holes in "
     "the gait controller board at (+40, +/-8) (about 6.5% of its area); the hip roll servos 1.5 mm further outboard (inner faces at y +/-29.5, "
     "position y +/-52.0); a notch in each foot's inner edge to y +/-13 over x 35 to 45 (2 mm corner radius) under the front screw column, so a "
     "straight driver reaches the front pair from the floor with the kit standing. The feet keep their 56 mm width (links_mm.foot_width) and outline elsewhere",
     "The rule now says what the model carries: a local notch instead of moving the whole inner edge, so the foot width, stance and tip figures are unchanged", "F-4")

# ---- F-1: side outriggers drawn (printed with the fenders); width measured; mass moved from the cliff part to the fenders
for side, s in (("left", 1), ("right", -1)):
    setp("parts[name=fender_%s].role" % side,
         "Wheel arch over the %s wheel, carries the %s bow cliff sensor (with a conical sight window) and, on an outrigger printed with it, the %s side cliff sensor" % (side, side, side),
         "The side sensor's outrigger is now drawn as part of the fender (cad body.py)", "F-1")
    setp("parts[name=fender_%s].mass_g" % side, 21.5,
         "check.py estimate with the outrigger and sight window: 19.4 g modelled + 2 g inserts and bow bracket not modelled = 21.4 g (was 19.2)", "F-1")
setp("parts[name=cliff_sensors_x4].mass_g", 8,
     "6 sensors at 1 g + 2 g of leads not modelled: the candidate left the 5 g it listed as not modelled out of mass_g (every other row includes it); "
     "the 3 g of brackets are now modelled in the fenders", "F-1")
setp("parts[name=cliff_sensors_x4].mass_not_modelled_g", {"two 4-wire leads to the Glide board, 0.25 m each (estimate)": 2},
     "The side outrigger brackets are modelled now (in the fenders: about 2.2 g each)", "F-1")
setp("envelope_mm.notes.width_basis",
     "Revision C: 204 mm over the two side cliff-sensor outriggers (the revision C CAD measures 204.4: cad/check.py, reconcile lane); the shell and fenders are 176 mm wide",
     "The outriggers are drawn; the measured width is within 0.4 mm of the 204 mm estimate, so the figure stays", "F-1")
for side, s in (("left", 1), ("right", -1)):
    old = find("sensors[name=cliff_side_%s].note" % side)
    new = old.replace("On an outrigger bracket on the %s fender" % side,
                      "On an outrigger printed with the %s fender (drawn in the revision C CAD: a beam outboard of the tyre, 1.6 mm clear of it, from the sensor pocket to the fender nose; the pocket is open underneath)" % side)
    assert new != old
    setp("sensors[name=cliff_side_%s].note" % side, new, "Say where the bracket is now that it is drawn", "F-1")
old = find("open_decisions[20]")
new = old.replace("USD 16 more in the prototype and about 7 g", "USD 16 more in the prototype and about 9 g (two sensors 2 g, outriggers about 4.4 g, leads 2 g)")
assert new != old
setp("open_decisions[20]", new, "The outriggers are drawn and weighed in the CAD", "F-1")

# ---- F-2 and F-5: sight windows under the bow sensors (fender) and the stern sensors (skeg)
for side in ("left", "right"):
    p = "sensors[name=cliff_bow_%s].note" % side
    old = find(p)
    a = "Revision C: the fender needs a sight window for the sensor's 25 deg cone (cad/cliff.py on the revision C trial model found 112.7 mm3 of fender inside the cone in every pose)"
    assert a in old
    setp(p, old.replace(a, "Revision C: a conical sight window through the fender (the sensor's 25 deg cone, its radius grown by 1 mm; the trial model had 112.7 mm3 of fender in the cone): cad/cliff.py and the sensor-view probe find the cone clear sitting, standing and tall"),
         "The window is drawn and proved", "F-2")
for side in ("left", "right"):
    p = "sensors[name=cliff_stern_%s].note" % side
    old = find(p)
    setp(p, old + ". Revision C: a conical sight window through the skeg's aft edge (25 deg cone + 1 mm; the revision B skeg clipped the cone by 2.8 mm3): view clear in every pose",
         "The revision B clip is cut away and proved", "F-5")

# ---- prove-sim F1: TALL refused in slope mode, so the standing held-slope figures cover every pose held on a slope
setp("safety_limits.wheels.slope_mode.rule", find("safety_limits.wheels.slope_mode.rule") +
     ". While slope mode is on the robot holds only SIT or STAND (poses_allowed): the spine refuses TALL (ERR_POSTURE) and, if the robot is in TALL when slope "
     "mode starts, lowers it to STAND (19.5 deg of hip travel, 0.66 s at the 29.5 deg/s posture rate), because tall slides first on a held side slope "
     "(sim/results/lowmu_tilt.json); it may rise to TALL again once slope mode has cleared",
     "Close finding D3: the spec's held-slope figures are standing figures, and tall held less", "prove-sim F1 / D3")
addp("safety_limits.wheels.slope_mode.poses_allowed", ["sit", "stand"],
     "Machine-readable form of the rule (read by sim exp_glide.lowmu_tilt and, later, the firmware)", "prove-sim F1 / D3")

json.dump(ops, open(sys.argv[2], "w"), indent=1, ensure_ascii=False)
print("wrote %d operations" % len(ops))
