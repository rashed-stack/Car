# DYN: motion safety for revision C

Lane dyn, 2026-12-04.

> Closeout note (2026-12-05): this is the dyn lane's record. Figures and rules it states that later lanes changed: slope-mode entry (now on the first reading, C-63), the quoted edge margins (forward 15.4 mm, single fault 11.9 mm, arcs 17.9, turning on the spot 15.2 level and 13.0 on slopes, C-70), the wheel hold during pose changes (C-62). The spec (`spec.json`) and `CHANGES.md` are current.

- **Files.**
  - `proposals/dyn.patch.json` (73 operations). It applies on top of `mech.patch.json` with `tools/apply_patch.py`.
  - `proposals/dyn_sim.diff`: the simulation changes, made against `robot/sim`.
  - `evidence/dyn/`: result JSON, two plots, and the reverse clip.
- **Clip.** `reverse_glancing_edge_revc.mp4` and `.jpg`, seen from above at half speed:
  - the glancing case at heading 102.5 deg, driving 120 mm forward and then retracing 120 mm;
  - cap mass, mu 0.5, 60 ms;
  - start 23.2 mm from the edge, closest 23.0 mm.
- **Where the numbers come from.** Every number below comes from a command run in this lane, on a private copy of the sim with the mech patch and this patch applied. The script is named next to each one.
- **Paths.** `scripts/…`, `logs/…` and `results/…` are under `evidence/dyn/`. `sim/…` files are in `dyn_sim.diff`.
- **Simulation only.** Nothing has been tested on hardware.

## In short (for the founder)

- **Problem.** In simulation, revision B could drive off a desk in three situations:
  - travelling nearly along an edge;
  - reversing;
  - turning while it moved.

  A real cliff sensor sees a spot about 21 mm wide, not a point, and it keeps "seeing desk" until the whole spot has gone past the edge. With that beam, even driving straight at the edge at 0.20 m/s stopped 9.4 mm from it. The rule is 15 mm.
- **The fix, in hardware.** Two more cliff sensors, one on a small bracket outside each drive wheel.
  - Cost: USD 16, about 7 g, and two more cables to the existing sensor multiplexer.
  - The robot becomes 204 mm wide over the brackets (176 mm before).
- **The fix, in rules:**
  - Top speed **0.15 m/s** (was 0.20). It may go up to 0.18 m/s when the depth camera confirms open floor ahead (was 0.25).
  - **Turning while moving:** at most 30 deg/s, and the outer wheel stays under the speed cap. That limits the robot to about 0.11 m/s in a turn.
  - **Turning on the spot:** **50 deg/s** (was 65). On a slope, 30 deg/s.
  - **Reversing:** only back along the line it just drove, at most 200 mm. Reversing into space it has not driven over is refused.
  - **Driving:** only when standing, never in the tall pose. Lowering first costs 0.66 s.
  - **Slope mode:** from a 2 deg slope, top speed 0.12 m/s and a softer brake.
  - **Knock:** a slow, torque-capped approach that starts 25 mm above the surface.
- **Result.** With these limits, every safety rule is met at the closest approach in every case simulated. Nothing fell. The tightest margins:
  - forward: 15.5 mm against a 15 mm rule;
  - turning on the spot on a 7 deg slope: 12.9 mm against a 10 mm rule.
- **Two problems found and fixed during this work:**
  - Turning on the spot at 65 deg/s on a slippery 7 deg slope slid the tail 28–30 mm past the edge. Even on a 2 deg slope it stopped 9.4 mm from the edge (rule 10). This is why the turn caps above are lower.
  - A finer search found 0.16 m/s left only 14.6 mm. This is why the cap is 0.15 m/s, not 0.16.
- **One function waits for a bench test.** Backing away after being set down with the nose already over an edge, with no path to retrace, stays off until the week-7 edge bench test passes.
  - **Why:** on a narrow shelf this back-off can end 8.6 mm from the back edge (rule 10).
  - **The demo still works:** set it down, it creeps forward to the edge and stops, then backs off along the few millimetres it just drove.

## Proposed limits (every value)

| Limit | Rev B | Rev C | Spec path (safety_limits.…) |
|---|---|---|---|
| Forward cap (cliff sensors only) | 0.20 m/s | **0.15 m/s** | wheels.speed_m_s |
| Forward cap, depth floor confirmed | 0.25 m/s | **0.18 m/s** | wheels.speed_floor_confirmed_m_s |
| Reverse cap | 0.05 m/s | 0.05 m/s (unchanged) | wheels.reverse_m_s |
| Reverse rule | any reverse | **retrace only**: back along the straight path just driven; at most the distance driven and at most **200 mm**; IMU heading held within **3 deg**; no reversing arcs; otherwise refused (REVERSE_NOT_RETRACE) | wheels.reverse_rule |
| Allowance cleared by | – | pick-up, sit/tuck/preen, any turn or arc, wheel slip (>10% or 3 deg), TALL, motor enable low, power-up | wheels.reverse_rule.allowance_cleared_by |
| Back-off after a cliff stop | up to 20 mm at 0.05 m/s | inside the allowance: up to **20 mm** at 0.05 m/s; beyond it (placed at an edge): **0.02 m/s, off until the bench gate** | cliff.backoff_max_mm, wheels.reverse_rule.reflex_* |
| Arc (moving and turning) | 0.20 m/s with 65 deg/s | yaw **30 deg/s**, faster wheel at the forward cap, giving a body speed of **0.112 m/s** (0.082 in slope mode); no boost | wheels.arc_rule |
| Turn on the spot | 65 deg/s | **50 deg/s**; **30 deg/s** in slope mode | wheels.yaw_rate_deg_s, wheels.slope_mode.turn_on_the_spot_yaw_deg_s |
| Travel poses | stand and tall | **stand only** (TALL refuses WHEEL_* with ERR_POSTURE) | wheels.travel_poses |
| Slope mode | none | on at **2.0 deg** (R24 figure, 200 ms; superseded by audit-fix C-63: on at the first reading, persistence 0, 200 ms start settle), off below **1.5 deg** (500 ms). In it: cap **0.12 m/s**, no boost, spin 30 deg/s, brake **1.8 m/s²** | wheels.slope_mode |
| Brake (every path) | 2.0 m/s² | 2.0 m/s²; **1.8 m/s²** in slope mode | wheels.brake_m_s2, wheels.brake_rule |
| Planned acceleration | 0.6 m/s² | 0.6 m/s² (unchanged) | wheels.accel_m_s2 |
| Stop-and-sit slope | 7 deg, 0.5 s | unchanged | slope.stop_and_sit_deg |
| Cliff sensors | 4 | **6**: side pair at (80, ±96, 12) mm. Trigger unchanged (+20 mm, two readings 10 ms apart). Side expected floor 12.0 / 33.8 / 53.0 mm seated / standing / tall | sensors, cliff.trigger, cliff.expected_floor_distance_mm.side |
| Cliff beam (assumed) | thin ray | **25 deg cone** (VL6180X ±12.5 deg, ST AN4545), worst-case partial-edge reading, bench gate | cliff.beam |
| Knock final approach | 10 mm | **25 mm** | knock.final_approach_mm |
| Knock N1 torque cap | 0.48 N·m (press only) | **0.40 N·m for the whole descent**; press 3 deg past the **measured** contact | knock.n1_cap_Nm, knock.profile |
| Knock surface tolerance | text | **10 mm** | knock.surface_tolerance_mm |

**Rules the margins are judged against (unchanged):**
- forward: 15 mm;
- single fault: 10 mm;
- reversing: 10 mm;
- turning on the spot: 10 mm;
- brake margin: 2.0 or more;
- knock: held force 8 N or less, impact 12 N or less.

## Margins at the proposed limits

**What each figure is.** The closest any wheel centre (both tyres and the tail roller) came to the edge at any moment of the stop, not only where it ended up.

**What it is the worst over.**
- design and hard-cap mass;
- tyre friction 0.3, 0.5 and 0.8;
- sensor sampling phase;
- edge-to-brake time 45 and 60 ms;
- a thin ray and the 25 deg cone (on slopes: 60 ms and the cone).

**Pose and runs.**
- Standing throughout, the only pose that travels.
- Script: `sim/exp_revc.py`.
- Runs:
  - `scripts/runall.sh`, log `full1.log`: knock, brake, backoff, hold.
  - `scripts/runall2.sh`, log `full2.log`: spin.
  - `scripts/runall3.sh`, log `full3.log`: everything that depends on the forward cap.

| Case | Worst (mm) | Rule | Where |
|---|---|---|---|
| Forward 0.15 m/s, sweep 0–89.5 deg | **16.2** | 15 | 51.25 deg, cap mass, mu 0.3 (2.5 deg steps, 1.25 near the worst, 3 phases) |
| Forward 0.15 m/s, finer start and phase (`forward_fine`, 960 runs) | **15.53** | 15 | 51.25 deg; start 1 mm short; phase 2.5 ms; cap mass; mu 0.3; 60 ms |
| Depth fault: 0.18 m/s on cliff sensors alone (sweep / fine) | 12.8 / **12.71** | 10 | 0 deg, cap mass, mu 0.3 |
| Depth sensor working: 0.18, braking to 0.15 (1.2 m run-up, 0–67.5 deg) | **16.2** | 15 | 52.5 deg, 60 ms cone |
| Reverse (retrace), headings 0–180 deg | **17.9** (45 ms) / **17.5** (60 ms) | 10 | 82.5 / 52.5 deg. The reverse leg ends at most 1.19 mm closer than the forward leg had come |
| Turn on the spot, 50 deg/s, approaches 0–90 deg | **14.8** (60 ms cone) / 16.5 (45 ms cone) / 18.4 and 19.6 (ray) | 10 | 40 deg, cap mass, mu 0.3 |
| Arcs, 0.112 m/s at 30 deg/s, left and right, headings 0–90 deg | **18.0** | 15 | turning right, 37.5 deg, 60 ms |
| Slope just under 2 deg, forward 0.15, 5 directions | **16.1** | 15 | 52.5 deg, uphill-away direction |
| Slope just under 2 deg, depth fault 0.18 | **12.5** | 10 | 0 deg, downhill towards the edge |
| Slope 7 deg (slope mode), forward 0.12 | **16.6** | 15 | 88.75 deg |
| Retrace on slopes (1.99 and 7 deg, 3 directions) | **17.5** | 10 | 1.99 deg, heading 82.5 deg |
| Spin on slopes: 1.99 deg at 50 deg/s; 7 deg at 30 deg/s (4 directions) | **14.2** / **12.9** | 10 | towards the edge; 40 / 60 deg |
| Arcs on slopes (1.99 and 7 deg, 3 directions) | **17.3** | 15 | 1.99 deg towards the edge, left, 15 deg |
| Set down with a spot up to 10 mm past the edge, then forward from rest (`placed_forward`) | **15.7** if set down at the edge or further back. The one figure under 15 is 14.5, where the person set it down; the robot moved it **0.0 mm** closer | 15 | 88.75 deg, spot 10 mm past |
| Back-off when set down with the bow row already over the edge (0–60 deg) | never moves a wheel closer (change **0.0 mm**) | – | `backoff` |
| Back-off without an allowance, on a shelf (back edge 12–25 mm behind the tail, 0.02 m/s) | **8.6** cone / 11.2 ray | 10 | **does not meet the rule with the cone: bench-gated, off by default** |

**Turning on the spot at 65 deg/s (rejected):**
- level: 10.3 mm (60 ms cone);
- 1.99 deg: 9.4 mm;
- 7 deg towards the edge at mu 0.3: −28 to −30 mm. The tail roller ends past the edge (`results/revc_spin_65_slope7_rejected.json`, `scripts/spindiag*.py`).

The level 65 deg/s figure is in `logs/full1.log`. Its per-angle file was overwritten by the 50 deg/s run.

**Things the patch refuses** (`straight` info cases, shown for comparison):
- Unrestricted reverse at 0.05 m/s with the cone: 6.1 mm at 0 deg, and under 10 mm at 0, 5, 75 and 77.5 deg.
- Forward in tall at 0.15 m/s: 12.7 mm at 88.75 deg, under 15 mm at 85 and 88.75 deg.

**Brake margin** (step brake, standing, facing downhill; `exp_revc.py brake`; first tail lift ÷ commanded brake; rule 2.0):

| Slope | Brake | Margin |
|---|---|---|
| level | 2.0 | **2.48** |
| 1.99 deg | 2.0 | **2.33** |
| 2.0 deg | 1.8 | 2.58 |
| 5 deg | 1.8 | 2.33 |
| 7 deg | 1.8 | **2.14** (design mass); 2.17 (cap mass) |

Without slope mode, 7 deg at the 2.0 brake gives 1.93, under the rule (`scripts/brakeprobe.py`).

**Held slopes, standing** (`exp_revc.py hold`, 15 s holds, 0.25 deg bisection): first failure at **14.0 / 12.0 / 9.25 deg** at friction 0.5 / 0.4 / 0.3. That is 2.0 / 1.71 / 1.32 times the 7 deg stop-and-sit slope.

**Knock** (`exp_revc.py knock`, surface 10 mm low to 12 mm high):
- At **+10 mm**: impact **7.71 N**, held **7.71 N** (limits 12 / 8).
- Worst over all surfaces: impact 7.80 N, held 7.80 N.
- 3× stiffer tip at +10 mm: 8.14 / 7.81 N.
- Light damping at +10 mm: 7.89 / 7.37 N.
- Revision B at +10 mm, from review D5: **36.7 N** impact.

## Decisions

### D-1. Two side cliff sensors on outriggers

**Problem.**
- Travelling nearly parallel to an edge, the bow sensors are only 12 mm outboard of the drive wheel, so the wheel reaches the edge first at any speed.
- With the 25 deg cone, revision B at 0.20 m/s fails at every angle: 9.4 mm square-on and 8.8 mm at 70 deg (`scripts/explore1.py`; cone, 60 ms, mu 0.3/0.8, two masses).

**Options tried:**

| Option | Result |
|---|---|
| Four sensors, any speed | near-parallel always fails (geometry) |
| Side pair at (60, ±96, 12) | 12.7 mm at 65 deg; a gap between bow and side cover |
| **Side pair at (80, ±96, 12)** | closes the gap: 0.16 m/s gives 15.7 in the coarse exploration, 0.15 m/s gives 15.53 worst in the finest search |

**Choice.** The side pair at (80, ±96, 12) mm: 20 mm ahead of and 24 mm outboard of each wheel centre, inside the mech lane's outboard envelope.

**Cost.**
- 2 × USD 8: prototype BOM USD 1360.84 → **1376.84**; first-unit budget 1565 → **1580**. The production BOM line is renamed but not re-priced.
- Mass: +2 g in the roll-up, plus 3 g brackets and 2 g leads not modelled. Roll-up 2372 g, design 2515 g (mech derive.py and budgets.py).
- Width over the brackets 176 → **204 mm** (estimate; the shell is unchanged). The brackets stick out and can catch.
- Two more mux channels and two 4-wire leads to the Glide board.

**Ripple.**
- Protocol: cliff_sensors bit field 4 → **6** bits; a CLIFF_SIDE reason (or CLIFF with a row field).
- Firmware: two more reads in the 100 Hz loop and a third expected-floor row (side: 12.0 / 33.8 / 53.0 mm).
- CAD: the brackets.

### D-2. Forward caps 0.15 / 0.18 m/s

**Problem.** With the cone, the bow sensor reports late.

**Evidence.**

Forward (`explore1.py`, then `scripts/fwdfine.py` and `exp_revc.py forward_fine`; rule 15):

| Speed | Result |
|---|---|
| 0.20 m/s | 9.4 mm |
| 0.18 m/s | 12.8 mm |
| 0.16 m/s | 15.3 mm in the sweep (`logs/full1.log`), but **14.63** with the finer start and phase grid |
| 0.155 m/s | 15.08 mm |
| **0.15 m/s** | **15.53 mm** |

Depth-fault cap (rule 10):

| Speed | Result |
|---|---|
| 0.19 m/s | 11.1 mm flat; 10.1 mm on 3 deg at mu 0.3 (too close) |
| **0.18 m/s** | **12.71 mm** |

**Choice.** 0.15 and 0.18 m/s. 0.155 m/s passes by only 0.08 mm, which is less than the spread between sampling grids.

**Cost.**
- Top speed −25% (0.20 → 0.15). The confirmed-floor speed is −28% (0.25 → 0.18).
- A 1 m trip at the cap takes about 6.7 s instead of 5.0 s.

**Ripple.**
- Firmware limits table.
- Protocol published limits.
- Brain: planning speeds.
- Joint table DL/DR speed caps.

### D-3. Reverse only by retracing (allowance 200 mm)

**Problem.** Reversing into unseen floor fails.
- At 72–80 deg a drive wheel leads every sensor.
- The stern spot is only 15.2 mm behind the tail wheel standing.
- Unrestricted reverse at 0.05 m/s with the cone gives 6.1 mm at 0 deg, and under 10 mm at 0, 5, 75 and 77.5 deg.

**Options:**
- A slower reverse. It does not fix the geometry.
- Rear-side sensors: two more parts, and the tail cannot carry outriggers.
- **Retrace.** Over ground just driven, the wheels go back where they were.

**Evidence** (`exp_revc.py retrace`: forward leg to the allowance or a cliff stop, then reverse with wheel odometry and IMU heading hold; headings 0–180 deg; reverse-leg closest approach):
- **17.9 mm** (45 ms) and **17.5 mm** (60 ms).
- Never more than 1.19 mm closer than the forward leg came.
- On slopes, worst 17.5 mm.

**Cost.**
- The duck can no longer back up freely, for example to back away from a person or to undo a turn. It turns on the spot and drives forward instead.
- Turns clear the allowance, so "turn, then back up" is not possible.

**Ripple.**
- Firmware: log the last straight leg (odometry and IMU yaw) and keep the allowance state.
- Protocol: new refusal reason **REVERSE_NOT_RETRACE**.
- Brain: plan reverses as "back out the way you came".
- Docking is not affected. It drives forward onto the pad and sits, and never reverses (brain toolbox `_go_to`, dock.behaviour).

### D-4. Arcs: 30 deg/s, outer wheel at the cap

**Problem.** In an arc the outer wheel runs faster than the body. At 0.16 m/s and 65 deg/s it runs about 0.24 m/s and stops 5.8–7.3 mm from the edge (`scripts/explore_arc.py`, cone, 60 ms; rule 15).

**Options:**

| Option | Result |
|---|---|
| 0.078 m/s at 65 deg/s | 13.9 mm |
| 0.12 m/s at 31.8 deg/s | 17.2 mm |
| **30 deg/s, faster wheel at the cap** | **18.0** level (0.112 m/s); **17.3** on slopes |

**Cost.** Turning while moving is at most 0.112 m/s and 30 deg/s. Sweeping turns are slower.

**Ripple.**
- Firmware arc limiter (yaw cap and outer-wheel cap).
- Brain motion primitives.

### D-5. Turn on the spot: 50 deg/s, 30 in slope mode

**Problem.** Found in this lane's slope run. At 65 deg/s on a 7 deg slope falling towards the edge, at friction 0.3, the braking tyres slide and the tail roller ends 28–30 mm past the edge at every approach angle (`results/revc_spin_65_slope7_rejected.json`). The sim does not count this as a fall, but it breaks the 10 mm rule by 40 mm.

**Options** (`scripts/spindiag.py`, `spindiag2.py`, `spindiag3.py`; mu 0.3, cone, 60 ms):

| Slope | Turn rate | Result |
|---|---|---|
| 1.99 deg | 65 deg/s | 9.4 mm |
| 3 deg | 65 deg/s | 9.5 mm |
| 5 deg | 65 deg/s | 5.6 mm |
| 1.99 deg | 55 deg/s | 12.4 mm |
| 1.99 deg | 50 deg/s | 14.0 mm |
| 7 deg | 40 deg/s | 5.5 mm |
| 7 deg | 30 deg/s, 1.8 brake | 13.4 mm |
| 7 deg | 25 deg/s | 16.3 mm |

**Choice.** **50 deg/s** below 2 deg, **30 deg/s** in slope mode.

**Evidence** (full sweeps):
- Level: 14.8 mm.
- 1.99 deg: 14.2 mm.
- 7 deg: 12.9 mm (four slope directions).
- Nothing fell.

**Cost.**
- A half turn takes 3.6 s instead of 2.8 s; 6.0 s on a slope.
- Turns look calmer.

**Ripple.**
- Firmware limits.
- Slope-mode state.
- Protocol limits fields.

### D-6. Wheels move only standing

**Problem.** In tall the body pitches 12.8 deg nose up.
- The stern spot is 13.1 mm behind the tail contact.
- The bow and side spots are higher and wider.
- Step tail lift is 4.65 m/s² level and 3.55 at 7 deg.
- Forward in tall at 0.15 m/s gives 12.7 mm at 88.75 deg, under 15 mm at 85 and 88.75 deg.

**Choice.** WHEEL_* is refused in TALL (ERR_POSTURE). The brain lowers first.

**Cost.**
- No driving while tall.
- 0.66 s to lower (19.5 deg at 29.5 deg/s).

**Ripple.**
- Protocol: the WHEEL_* posture becomes "STAND" (was "STAND or TALL").
- Brain: stands before driving.

### D-7. Slope mode (2 deg) and the brake

**Problem.**
- A slippery slope towards an edge lengthens the stop.
- Facing downhill, the step brake lifts the tail sooner. First tail lift: 4.95 / 4.20 / 4.00 / 3.85 m/s² at 0 / 5 / 6 / 7 deg (`scripts/brakeprobe.py`), which gives a margin of 1.93 at 7 deg with the 2.0 brake.

**Options:**
- A lower brake everywhere. Every level stop gets longer.
- **1.8 m/s² only in slope mode,** with 0.12 m/s and 30 deg/s to pay for the longer stop.

**Evidence.** Brake margins 2.14–2.58 on slopes. Edge margins as in the table.

**Cost.** On any slope of 2 deg or more the duck drives at 0.12 m/s and turns at 30 deg/s. The closed-form stop at 0.12 m/s is 9.4 mm.

**Ripple.**
- Firmware: a slope-mode state on R24, which already combines pitch and roll, with hysteresis.
- Protocol: a slope_mode status flag. This is optional; the limits apply either way.

### D-8. Knock profile

**Problem** (review D5). If the surface is 10 mm higher than the estimate, the fast move meets it at 36.7 N (limit 12). The held force is 8.1–8.4 N (limit 8).

**Choice.**
- Slow approach from 25 mm above the estimate.
- N1 capped at 0.40 N·m for the whole descent.
- Press 3 deg past the measured contact.

**Evidence.** As above: at most 7.80 N at the nominal tip; 8.14 N impact with a 3× stiffer tip.

**Cost.**
- About 0.6 s longer per knock (15 mm more at 0.025 m/s).
- The servo must report contact (load or position error).

**Ripple.**
- Firmware: contact detection on N1.
- Spec knock text.

## Functions the robot keeps

- **Docking.** It drives forward onto the pad and sits, and never reverses, so the retrace rule does not touch it. The approach is slower: 0.15 m/s straight, 0.112 m/s in arcs.
- **Turning on the spot.** Kept, at 50 deg/s (30 on slopes). Worst margin 14.8 mm level, 12.9 mm at 7 deg.
- **Week-12 desk-edge demonstration** (set down at a desk edge, asked to go forward, backs off a short way):
  - With the cone, a bow spot up to its 10.7 mm radius past the edge still reads desk, so the forward command is accepted. The robot creeps forward from rest and stops on the cliff rule.
    - Worst margin 15.7 mm when set down at the edge or further back.
    - When set down at 14.5 mm, it moved **0.0 mm** closer.
    - Peak speed 0.03–0.16 m/s (`placed_forward`).
  - It then backs off along the few millimetres it just drove. That is inside the retrace allowance, the same physics as `retrace`.
  - When set down further over the edge, so the bow row already reads drop: forward is refused. The back-off moves no wheel closer to the front edge (`backoff`, 0–60 deg).
  - But on a shelf with a second edge close behind, that back-off has no allowance. It can end **8.6 mm** from the back edge (cone; 11.2 with a ray; rule 10).
  - **Restriction (bench-gated).** Back-off with no allowance runs at 0.02 m/s and is disabled until the week-7 edge bench shows the stern sensor reports a drop within 1.2 mm past its axis. Until then the robot refuses and sits.
  - **Demo setup that works today:** set it down with the bow at or just short of the edge.

## Bench gates and residual risks

1. **Beam.** The 25 deg cone and the "any part on the desk reads desk" partial-edge rule are assumptions (ST AN4545; not measured).
   - Week-7 bench: drive each sensor type over a square edge at standing height.
   - The caps hold if each reports a drop within its spot radius past the edge: bow 10.7, stern 4.8, side 7.5 mm.
   - If not, re-derive with `exp_revc.py`.
2. **Edge-to-brake time.** Assumed 45 ms; every margin is also checked at 60 ms. If the bench measures over 60 ms, re-derive.
3. **Thinnest margins:**
   - forward 15.53 vs 15;
   - depth fault 12.5 vs 10;
   - spin on a 7 deg slope 12.9 vs 10.

   These are the worst over every combination of mass, friction, phase, delay and beam.
4. **Placement back-off on a shelf:** gated (above).
5. **Model limits.** Friction 0.3–0.8 and the tyre and contact model are not measured. Slope runs use 60 ms and the cone (the worse pair) with two sampling phases.
6. **Estimates.** Side bracket width and mass are estimates, for CAD to confirm.

## Checks changed (none loosened)

All changes are in `dyn_sim.diff`.

**Harness fixes:**
- The cone reading now tests the spot against the whole desk box, not only the edge under test. The old code could read "desk" beyond the desk's far end. Rev B baseline numbers are unchanged (`scripts/t1.py`: 24.4 / 14.0 / 3.3 / 0.9 / −9.3 mm).
- cliff_run's run-time floor changed 0.04 → 0.015. The old floor could end a near-parallel run before the edge was reached, which hid cases.

**New capability in the sim:**
- a side expected-floor row;
- cone, slope direction and brake rate in spin_edge_run;
- slope direction and brake rate in cliff_run.

**New experiment file:**
- `exp_revc.py`;
- `derive_dyn.py`;
- `plot_revc.py`;
- a rev C clip in `media.py`.

No rule, threshold or model parameter was changed to make a result pass. Two limits were tightened after first results failed: the forward cap (0.16 → 0.15) and the turn-on-the-spot cap (65 → 50/30).

## What was not done

- **Nothing was tested on hardware.** The cone beam, the edge-to-brake time, tyre friction and the contact model are assumptions. The bench gates above say how to check them.
- **Protocol, firmware, brain and app are not changed** (the lane may not edit them). The changes they need are listed under each decision:
  - new bits and reasons: CLIFF_SIDE, REVERSE_NOT_RETRACE, ERR_POSTURE for wheels in TALL;
  - new limits fields: arc, slope mode, spin caps, retrace allowance;
  - the retrace log;
  - N1 contact detection;
  - the brain standing before driving.
- **Not re-priced or re-drawn:**
  - The production BOM line is renamed only (USD 13 kept).
  - The outrigger brackets are not drawn in CAD; width and mass are estimates.
- **MASTER_SPEC.md is not synced** (editor's job; one new text-sync FAIL, see above).
- **Coverage limits:**
  - Turning on the spot is simulated turning left only; the robot is mirror-symmetric and the slope directions include both sides.
  - Slope runs use only 60 ms and the cone (the worse of each pair) and two sampling phases, at two slope levels: just under 2 deg with the level caps, and 7 deg with the slope-mode caps. Slopes between 2 and 7 deg use the same caps and were not swept one by one.
  - Approach angles stop at 89.5 deg for straight runs and 88.75 deg for placed runs. At exactly 90 deg the robot never meets the edge.
  - Tall travel is refused, so it was simulated only as information.
- **The rev B 65 deg/s level spin per-angle file was overwritten** by the 50 deg/s run. Its worst figures are in `logs/full1.log`.
- **One MuJoCo "unstable simulation" warning** was logged at 04:51, during the full1 slope and hold runs or a diagnostic run. It was not traced to a single run. No result file reports a fall.
- **The reverse clip shows the retrace case only.** No clip was made of the turn-on-the-spot slide at 65 deg/s.

## Patch: hand-set and derived values

**Hand-set:**
- sensors;
- limits and rules;
- BOM quantity and price per sensor;
- envelope width (estimate);
- texts;
- spin caps;
- knock profile.

**Derived (never typed):**

| Value | Recomputed by |
|---|---|
| Mass roll-up 2372 g, glide 1300 g, design mass 2515 g, centre of mass, tip angles | mech `derive.py` / `budgets.py` (the mech lane's derived mass ops) |
| Wheel speed needed 47.75 rpm (0.18 m/s) | budgets.py formula |
| Sit budget 90 ms brake, total 1248 ms | budgets.py |
| BOM group and totals, first-unit budget | gen_patch.py arithmetic, checked by budgets.py |
| Stop distances, tail-swing speed 0.1395 m/s, tail-swing stop 11.1 mm and margin 16.9 mm | gen_patch.py closed form, checked by budgets.py |
| Side expected floor, side lead, edge_stop_margin_mm, brake_margin(_by_slope), pitch_over_step, tail_swing_simulated_mm, held-slope figures, knock forces, cliff.bench_confirmation text | `sim/derive_dyn.py` from `results/revc_*.json` |

budgets.py (mech-patched copy) on the patched spec: 373 checks pass; 6 fail, all of them MASTER_SPEC.md text-sync checks (the mech patch alone leaves 5 of these; this patch adds one, 'document states prototype total', because MASTER_SPEC still states the old total). Updating MASTER_SPEC is the editor's job; this lane may not edit it. Log: `evidence/dyn/logs/budgets_on_patched_spec.txt`.
