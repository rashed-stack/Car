"""Build design/rev-b/spec.json from revision A (design/spec.json) by applying the
mechanical decisions of revision B part 1.  Re-runnable: always starts from
revision A.  Values marked MEASURED are filled from the rev-B CAD check by
fill_measured() (see measured.json)."""
import json, os, sys, copy

A = "/home/user/Car/robot/design/spec.json"
B = "/home/user/Car/robot/design/rev-b/spec.json"
W = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(A))
M = json.load(open(os.path.join(W, "measured.json"))) if os.path.exists(os.path.join(W, "measured.json")) else {}

def part(n):
    return next(p for p in S["parts"] if p["name"] == n)
def joint(n):
    return next(j for j in S["joints"] if j["name"].startswith(n + "_"))
def lm(prefix):
    return next(l for l in S["landmarks"] if l["feature"].startswith(prefix))
def sensor(n):
    return next(s for s in S["sensors"] if s["name"] == n)
def control(item):
    return next(c for c in S["controls_and_ports"] if c["item"].startswith(item))

S["revision"] = "B (part 1: mechanical)"
S["date"] = "2026-12-02"

# ---------------------------------------------------------------- head
hs = part("head_shell")
hs["bbox_mm"] = [130, 98, 88]
hs["position_mm"] = [27, 0, 246]
L = lm("Head")
L["x"] = "-38 to +92"; L["z"] = "202 to 290"
L["note"] = ("Smooth egg 130 long, 98 wide, 88 tall, blunt end to the rear (revision B: 10 mm longer at the rear and 4 mm taller "
             "than revision A, front, eyes and bill unchanged); the rear 40 mm is the speaker chamber. The eye bezels stand up to "
             "8 mm proud of the egg (about 114 across the eyes)")

ch = part("head_frame_speaker_chamber")
ch["bbox_mm"] = [42, 90, 60]
ch["position_mm"] = [-17, 0, 242]
ch["role"] = ("Inner frame and sealed speaker chamber in the rear 40 mm of the head, outside the reach of the neck and the "
              "head-pitch servo; the crest groove is moulded into its roof")
drv = part("speaker_driver")
drv["position_mm"] = [-19, 0, 244]
S["audio"]["speaker"]["chamber"] = "sealed, in the rear 40 mm of the head, outside the reach of the neck and the head-pitch servo"
S["audio"]["speaker"]["grille_position_mm"] = [-35, 0, 242]
control("Speaker grille")["position_mm"] = [-35, 0, 242]

mic = part("mic_array")
mic["position_mm"] = [36, 0, 271]
sensor("microphones_x4")["position_mm"] = [36, 0, 288]
sensor("touch_crown")["position_mm"] = [36, 0, 289]
control("Crown touch zone")["position_mm"] = [36, 0, 289]

# camera: split module (sensor head at the brow, USB bridge board on the left wall)
cam = part("camera_module")
cam["bbox_mm"] = [10, 10, 10]
cam["position_mm"] = [78, 0, 255]
cam["mass_g"] = 3
cam["role"] = ("Wide-angle USB (UVC) camera, split type: sensor and lens head at the brow behind the crest-driven shutter, "
               "on a flex to its bridge board (camera_bridge_board)")
cam["material"] = "Lens and sensor head on flex (module class, listing not yet chosen; unverified)"
i = S["parts"].index(cam)
part("tail")["material"] = "TPU 95A print, 60% infill"
S["parts"].insert(i + 1, {"name": "camera_bridge_board", "assembly": "core", "group": "head",
    "role": "USB (UVC) bridge board of the split camera, standing on the left inner wall behind the eye",
    "material": "PCB module (size assumed from 32 x 32 mm UVC boards; unverified)",
    "bbox_mm": [32, 5, 32], "position_mm": [20, 36, 244], "mass_g": 5})
sensor("camera")["position_mm"] = [89, 0, 255]
sensor("camera")["note"] = ("10 mm aperture on the brow, lens 5 mm behind it; covered by the shutter slide and unpowered unless "
                            "the crest is up")
sensor("camera")["fov_deg"] = {"horizontal": 80, "vertical": 60,
    "basis": "Assumed for a wide-angle module; the 10 mm aperture with the lens 5 mm behind it clears 90 degrees. Confirm with the chosen module"}
sensor("depth_8x8")["fov_deg"] = {"horizontal": 45, "vertical": 45, "diagonal": 65,
    "basis": "VL53L8CX figure from memory, unverified; check the datasheet"}
c = control("Camera window")
c["position_mm"] = [89, 0, 255]
c["note"] = ("10 mm aperture on the brow; behind it a 1 mm shutter slide, pulled open by a steel wire in a PTFE sleeve from the "
             "crest cam and closed by a spring, so a broken wire leaves the camera covered; shows saffron when shut")

amp = part("amplifier"); amp["bbox_mm"] = [30, 6, 20]; amp["position_mm"] = [20, -35.5, 236]
hub = part("usb_hub_head"); hub["bbox_mm"] = [30, 5, 20]; hub["position_mm"] = [20, -35.5, 258]
amp["role"] += "; stands on the right inner wall"
hub["role"] += "; stands on the right inner wall above the amplifier"

# crest
cl = part("crest_lever_assembly")
cl["bbox_mm"] = [24, 12, 10]
cl["position_mm"] = [6, 0, 282]
cl["role"] = ("Manual three-detent privacy lever: cam, detent, two rail switches, three LEDs in a 10 mm housing above the microphone "
              "board; the cam pulls the camera shutter wire")
C1 = joint("C1")
C1["origin_mm"] = [6, 0, 287]
C1["zero"] = ("blade top edge along the crown reference line, which falls 31 degrees below horizontal toward the rear with the "
              "head level; angles are measured upward from that line")
C1["crown_reference_deg_below_horizontal"] = 31
C1["blade_mm"] = {"length_pivot_to_tip": 40, "height_root": 12, "height_tip": 4, "thickness": 5}
C1["detents_deg"] = {"up": 65, "half": 35, "flat": 5}
C1["shutter"] = ("Camera shutter slide closed at half and flat, open only at up; driven by the cam through a wire, "
                 "spring-closed (fail-safe covered)")
control("Crest privacy lever")["position_mm"] = [6, 0, 287]
sensor("crest_position")["position_mm"] = [6, 0, 282]
Lc = lm("Crest")
Lc["x"] = "pivot at +6; blade sweeps back"
Lc["z"] = "287; tip at %s when up" % M.get("crest_tip_up_z", 309.4)
Lc["note"] = ("Blade 40 long, 12 tall at the root, 5 thick. Detents at 65, 35 and 5 degrees above a crown line 31 degrees below "
              "horizontal. Lies in a groove in the crown when flat, inside the head outline")
S["envelope_mm"]["height"] = M.get("height_sit", 309.4)
S["envelope_mm"]["notes"]["height_sitting_crest_flat"] = M.get("height_sit_flat", 290)

# head servos
h2 = part("servo_H2_head_pitch")
h2["bbox_mm"] = [34, 26, 20]
h2["position_mm"] = [29.5, 0, 240]
h2["role"] = ("Head pitch actuator at the wrist, shaft along y, body lying rearward from the pitch axis (shaft 9.5 mm from its "
              "front end), clear of the roll servo over the whole pitch range")
H2 = joint("H2")
H2["axis"] = [0, -1, 0]
H2["range_deg"] = M.get("H2_range", [-30, 35])
H2["zero"] = "bill level; positive looks up (right-hand rule about the stated axis, which points to the robot's right)"
h3 = part("servo_H3_head_roll")
h3["position_mm"] = [65, 0, 239]
h3["role"] = "Head roll actuator inside the head, ahead of the pitch axis with its output face 15 mm in front of it, shaft along x"
H3 = joint("H3")
H3["origin_mm"] = [40, 0, 239]
H3["range_deg"] = M.get("H3_range", [-20, 20])

h1 = part("servo_H1_head_yaw")
h1["position_mm"] = [28.5, 0, 204]
H1 = joint("H1")
H1["range_deg"] = M.get("H1_range", [-150, 150])

# ---------------------------------------------------------------- neck
N2 = joint("N2")
N2["origin_mm"] = [23.6, 0, 173.9]
N2["range_deg"] = M.get("N2_range", [-45, 90])
N2["zero"] = "upper link in line with lower link; positive folds forward; neutral S-pose is +25.3"
N1 = joint("N1")
N1["range_deg"] = M.get("N1_range", [-50, 75])
# N1 axis lowered 7 mm (z 120 -> 113) so the N1 servo box (shaft 10 mm below its top face) sits under the back
# surface; the elbow and head stay where they are, the lower link grows to 62.6 mm
N1["origin_mm"] = [38, 0, 113]
N1["zero"] = "lower link vertical; positive leans forward; neutral S-pose is -13.3"
part("servo_N1_neck_base")["position_mm"] = [38, 0, 100.5]
cn0 = lm("Neck collar"); cn0["z"] = "113"
n2s = part("servo_N2_neck_elbow")
n2s["position_mm"] = [23.6, 0, 160.9]
nl = part("neck_lower_link")
nl["role"] = "Lower neck link, 62.6 mm pivot to pivot, with breakaway clutch K1 at the collar"
nl["bbox_mm"] = [36, 44, 63]; nl["position_mm"] = [30.8, 0, 143.5]
nu = part("neck_upper_link")
nu["role"] = "Upper neck link, 57.4 mm pivot to pivot, with clutch K2 and the wrist bracket"
nu["bbox_mm"] = [36, 44, 57]; nu["position_mm"] = [29.6, 0, 202]
for lk in S["links"]:
    if lk["link"] == "Lower neck link": lk["size_mm"] = "62.6 pivot to pivot"
    if lk["link"] == "Upper neck link": lk["size_mm"] = "57.4 pivot to pivot"
e = lm("Neck elbow"); e["x"] = "+23.6"; e["z"] = "173.9"
e["note"] = "Lower link 62.6 long, leaning 13.3 degrees back"
w = lm("Wrist"); w["note"] = ("Upper link 57.4 long, leaning 12 degrees forward. Neck is 44 wide at the two pitch joints and 36 "
                              "between them, inside its knit sleeve")
cn = lm("Neck collar")
cn["note"] = ("Pitch axis along y. The collar slot runs forward down the chest (48 wide) so the lower link can lean to +75 "
              "degrees; a knit gaiter closes it")

# ---------------------------------------------------------------- torso
T1 = joint("T1"); T1["origin_mm"] = [-70, 0, 112]
t1 = part("servo_T1_tail"); t1["position_mm"] = [-70, 0, 112]
fan = part("fan_and_duct"); fan["position_mm"] = [-72, 0, 89]
pb = part("power_board"); pb["position_mm"] = [-16.5, 0, 96]
sb = control("Stop button"); sb["position_mm"] = [-55, 0, 129]
sb["note"] = "14 mm, saffron, on the back ahead of the tail root, clear of the tail servo below; hardware cut"
tb = sensor("touch_back"); tb["position_mm"] = [-15, 0, 130]
control("Back touch zone")["position_mm"] = [-15, 0, 130]
control("Back touch zone")["note"] = "60 x 60 under the shell, wired to the spine; ends 3 mm ahead of the stop button"
sbp = part("stop_button_power_usbc")
sbp["bbox_mm"] = [12, 40, 16]
sbp["position_mm"] = [-80, 0, 76]
sbp["role"] = ("Hardware stop button (on the back at x = -55), power switch and USB-C port (stern panel, this box); the box "
               "bounds the stern panel only")
ds = part("depth_sensor")
ds["bbox_mm"] = [4, 18, 13]
ds["position_mm"] = [76, 0, 84]
ds["role"] = "VL53L8CX 8x8 time-of-flight sensor behind the chest window, board facing forward and tilted 25 degrees down"
sensor("depth_8x8")["position_mm"] = [76, 0, 84]

# ---------------------------------------------------------------- glide
gb = part("glide_board"); gb["bbox_mm"] = [60, 10, 20]; gb["position_mm"] = [-28, -45, 22]
gb["role"] += "; stands on edge along the right hull wall"
bo = part("boost_18v_and_motor_switch"); bo["position_mm"] = [26, 0, 16]
bo["role"] += "; on the hull floor between the hip servos"
bay = part("battery_bay_and_hatch"); bay["bbox_mm"] = [72.6, 105.8, 27.2]; bay["position_mm"] = [-37, 13.1, 24.3]
bay["role"] = "Battery tunnel liner (0.5 mm flame-rated sheet), latch, coin-turn hatch and hatch switch"
for nm in ("front_pad_left", "front_pad_right"):
    part(nm)["mass_g"] = 2
bb = part("bow_skirt_bumper"); bb["bbox_mm"] = [17, 96, 24]; bb["position_mm"] = [79.5, 0, 18]; bb["mass_g"] = 11
bb["role"] = "Soft bow lip, 96 wide, following the bow inside the wheels, that presses the two bumper switches"
for jn in ("HL", "HR"):
    J = joint(jn)
    J["range_deg"] = [-14, 35]
    J["poses_deg"]["tall"] = 33.0
S["stability"]["hip_arm_deg"]["tall"] = 33.0
S["stability"]["rise_at_collar_mm"]["tall"] = M.get("rise_tall", 28.1)
S["stability"]["wheelbase_note"] = ("Tail-wheel axle to drive-wheel axle along x: 160.0 mm standing (wheel_contact_x 60.0), "
                                     "160.9 mm sitting (60.9). wheelbase_mm is the standing figure")
S["stability"]["wheelbase_sitting_mm"] = 160.9
S["stability"]["ground_clearance_standing_note"] = ("Stern 7.6 mm is for a square stern corner at z = 6; the CAD stern is rounded and "
    "measures 9.1 mm standing (11.7 tall). The skeg figures are in parts[stern_skeg].clearance_mm")
sk = part("stern_skeg")
sk["role"] = ("Fairing around the tail wheel, carries the two stern cliff sensors; underside raked from 6 mm at the front to 22 mm "
              "at the rear so the stern clears the floor when the chest rises")
sk["clearance_mm"] = M.get("skeg_clearance", {"sitting": 9.2, "standing": 11.4, "tall": 13.3,
    "basis": "lowest skeg point measured in the revision B CAD; the revision A text '15 mm or more in every pose' was wrong"})

# ---------------------------------------------------------------- dock and keel definitions
S["dock"]["profile"] = {
    "basis": ("Revision B definition. Revision A gave a 12 degree ramp from 9 to 2 mm, which would start at R97.1, inside the wheel "
              "groove (R88 to R104); the diameter is kept and the ramp is made steeper"),
    "top_z_mm": 9, "flat_top_to_radius_mm": 105.6, "rim_ramp_deg": 16, "rim_height_mm": 2, "rim_radius_mm": 130,
    "groove": "R88 to R104 (16 wide), floor 2 mm below the flat top (z = 7), 1 mm chamfers at both edges",
    "boss": "No raised boss: the two sprung contacts stand 3 mm proud of the flat top at the dock point; magnet under the top",
}
S["dock"]["size_mm"]["rim_ramp_deg"] = 16
S["keel_interface"]["connector_layout"] = {
    "pitch_mm": 3.0, "row_spacing_mm": 3.0, "rows": 2, "per_row": 7,
    "numbering": "Seen from below the core plate, x forward: row 1 (inboard, y = +24.5) pins 1 to 7 from front to back; row 2 (outboard, y = +27.5) pins 8 to 14 from front to back",
    "pin_1_mm": [9.0, 24.5], "pin_8_mm": [9.0, 27.5],
    "basis": "Micro-Fit 3.0 class pitch (3.0 mm, from memory, unverified); the 24 x 12 window at (0, +26) holds the housing",
}
S["keel_interface"]["mechanical"]["numbers"] = {"dowel_x_mm": [30, -30], "dowel_d_mm": 4, "core_plate_t_mm": 4,
                                                 "undercarriage_plate_t_mm": 3, "connector_window_mm": [24, 12, 0, 26]}

# heights (measured in the rev-B CAD; rigid rotation about the tail-wheel axle)
S["envelope_mm"]["notes"]["height_standing_crest_up"] = M.get("height_stand", 316.0)
S["envelope_mm"]["notes"]["height_tall_pose_crest_up"] = M.get("height_tall", 332.0)
S["envelope_mm"]["notes"]["height_basis"] = ("Measured in the revision B CAD: the whole body turns about the tail-wheel axle; "
                                              "neck and head in the neutral pose; crest up")

# mass rows that were more than 25% away from the CAD estimate: state what the CAD does not model, and set the row to
# the CAD estimate plus those items (cad/check.py compares like with like)
MASSFIX = {
    "glide_tub": (98, {"ribs and hip-mount bosses (estimate)": 14, "battery-rail bosses (estimate)": 4, "12 M3 heat-set inserts": 4}),
    "fender_left": (14, {"cliff-sensor bracket and two heat-set inserts (estimate)": 2}),
    "fender_right": (14, {"cliff-sensor bracket and two heat-set inserts (estimate)": 2}),
    "neck_upper_link": (30, {"clutch K2: detent balls, springs and plate (estimate)": 8, "H2 idler bearing and pin (estimate)": 3}),
    "torso_frame": (75, {"N1 collar bearing seat, tray bosses and ten heat-set inserts (estimate; CAD frame is a placeholder)": 16}),
    "battery_bay_and_hatch": (22, {"hatch latch spring and pin, hatch switch (estimate)": 3}),
    "swing_arm_left": (20, {"steel shaft 6 x 40 mm (estimate)": 9, "outboard bearing (estimate)": 4}),
    "swing_arm_right": (20, {"steel shaft 6 x 40 mm (estimate)": 9, "outboard bearing (estimate)": 4}),
}
for nm, (mg, nm_items) in MASSFIX.items():
    part(nm)["mass_g"] = mg
    part(nm)["mass_not_modelled_g"] = nm_items

for k, v in M.get("mass_g", {}).items():
    part(k)["mass_g"] = v
for k, v in M.get("stability", {}).items():
    S["stability"][k] = v
for k, v in M.get("centre_of_mass_mm", {}).items():
    S["centre_of_mass_mm"][k] = v


# follow-on fields
S["undercarriages"]["wade"]["envelope_with_duck_mm"]["height_ready_stance"] = round(200 + S["envelope_mm"]["height"] - 44, 1)
look = next(b for b in S["body_tools"] if b["name"] == "look")
look["args"]["yaw_deg"] = "%d..%d" % tuple(H1["range_deg"])
look["args"]["pitch_deg"] = "%d..%d" % tuple(H2["range_deg"])
sensor("battery_monitor")["position_mm"] = list(pb["position_mm"])

S["expressive_poses_deg"] = json.load(open(os.path.join(W, "poses_final.json")))
S["expressive_poses_deg"]["_basis"] = ("Revision B: named sitting poses (degrees; joints not listed stay at the neutral S-pose, head "
    "joints at 0). Each is inside the controller clamp (range less 2 degrees) and free of collision in the revision B CAD "
    "(cad/expressive.py). Other N1 x N2 x head combinations can put the head into the body (cad/check.py, sweep_neck): "
    "the kinematic dry run must refuse them")

# ---------------------------------------------------------------- part 2 (dynamics, limits, conventions)
sys.path.insert(0, W)
import apply_part2
apply_part2.before_totals(S)

# ---------------------------------------------------------------- derived totals (same sums as budgets.py)
import math as _m
_grp = {}
for q in S["parts"]:
    _grp[q["group"]] = _grp.get(q["group"], 0) + q["mass_g"]
_core = sum(q["mass_g"] for q in S["parts"] if q["assembly"] == "core")
_glide = sum(q["mass_g"] for q in S["parts"] if q["assembly"] == "glide")
MR = S["mass_rollup_g"]
MR.update({"head": _grp["head"], "neck": _grp["neck"], "torso": _grp["torso"], "core": _core, "glide": _glide, "rollup": _core + _glide})
MR["design_mass"] = int(5 * _m.ceil(MR["rollup"] * (1 + MR["contingency_fraction"]) / 5.0))
S["mass_g_target"] = MR["design_mass"]
MR["head_share_of_design_mass"] = round(_grp["head"] / MR["design_mass"], 3)
S["undercarriages"]["glide"]["mass_g"] = _glide
_le = {"Torso": _grp["torso"], "Head": _grp["head"],
       "Lower neck link": part("neck_lower_link")["mass_g"] + part("servo_N2_neck_elbow")["mass_g"],
       "Upper neck link": part("neck_upper_link")["mass_g"] + part("servo_H1_head_yaw")["mass_g"] + part("servo_H2_head_pitch")["mass_g"]}
_le["Glide chassis"] = _glide - 2 * part("swing_arm_left")["mass_g"] - 2 * part("hub_motor_left")["mass_g"] - part("tail_wheel")["mass_g"]
for ln in S["links"]:
    if ln["link"] in _le:
        ln["mass_g"] = _le[ln["link"]]
WM = S["undercarriages"]["wade"]["mass_g"]
WM["duck_core"] = _core
WM["rollup_with_duck"] = WM["kit"] + _core
WM["design_mass_with_duck"] = int(5 * _m.ceil(WM["rollup_with_duck"] * (1 + WM["contingency_fraction"]) / 5.0))
WM["head_share"] = round(_grp["head"] / WM["design_mass_with_duck"], 3)

_kg = MR["design_mass"] / 1000.0
S["stability"]["kinetic_energy_J"] = {k: round(0.5 * _kg * float(k) ** 2, 3) for k in S["stability"]["kinetic_energy_J"]}
S["stability"]["fall_energy_from_0.75m_desk_J"] = round(_kg * 9.81 * 0.75, 1)

apply_part2.after_totals(S)
import apply_audit                      # after the independent audit (AUDIT.md): MF1-MF3 and should-fix (CHANGES.md "After audit")
apply_audit.after_audit(S)
S = apply_part2.scrub(S)
json.dump(S, open(B, "w"), indent=2, ensure_ascii=False)
print("wrote", B)
