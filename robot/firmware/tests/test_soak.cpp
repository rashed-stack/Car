// Soak: one hour of simulated operation (720,000 control ticks) with a scripted random brain that
// sends only valid commands, plus occasional hazards (bumper, cliff, tilt, grip, back touch, hatch,
// stop button), the battery and servo temperature models switched on, and docking when the battery
// is low. On every tick the harness checks the motor outputs against the limit table (soft range,
// per-tick joint step at the speed cap, torque and current caps, body speed and yaw caps, wheel step
// at the brake rate, no wheel speed without torque, no power while ESTOP is latched, MOTOR_ENABLE only
// for GLIDE, and half the joint speed caps while the thermal step is SLOW or higher).
#include <algorithm>
#include <map>
#include <random>

#include "harness.h"

using namespace risha;
using namespace risha::msg;

TEST(soak_one_hour_random_valid_commands) {
  std::mt19937 g(0x50A4u);
  auto rnd = [&](int lo, int hi) { return lo + (int)(g() % (uint32_t)(hi - lo + 1)); };
  t::Rig r;
  r.hal.plant_models = true;
  r.hal.battery_pct = 45;
  r.hal.heat_C_per_s = 4.0f;  // hotter than real so that the thermal ladder is exercised up to CUT (was 3.0 C/s; with the revision B speeds 3.0 only reached SLOW_SIT)
  std::vector<uint32_t> hist;
  hist.reserve(800000);
  r.tick_hist = &hist;
  r.boot();
  r.hello();
  const long kTicks = 3600L * 1000 / kTickMs;
  long state_ticks[8] = {};
  std::map<int, long> reflexes, results;
  long motions = 0, hazards = 0, faults_cleared = 0, link_losses = 0;
  int min_pct = 100, max_temp = 0, max_thermal = 0;
  uint8_t run_mask = 0;      // resources the brain is renewing
  long run_until = 0;        // tick when the brain stops renewing
  long next_action = 100, hazard_end = -1, dock_until = -1;
  bool vel_run = false;
  int16_t vel_v = 0, vel_w = 0;
  for (long tk = 0; tk < kTicks; ++tk) {
    // ---- brain: link and faults
    if (!r.c.link_up() && tk % 50 == 0) r.hello();
    uint16_t f = r.c.faults();
    if (f && tk % 100 == 0) {
      if (hazard_end < 0) r.hal.sim_bits &= (1u << sim_inputs::DOCK_POWER);
      FaultClear fc;
      fc.faults = f;
      if (r.cmd(fc) == result::OK) ++faults_cleared;
    }
    // ---- brain: battery low -> go and charge for 15 simulated minutes
    if (r.c.battery_step() >= battery_step::LOW && dock_until < 0) {
      r.hal.sim_bits |= 1u << sim_inputs::DOCK_POWER;
      dock_until = tk + 15L * 60 * 1000 / kTickMs;
    }
    if (dock_until >= 0 && tk >= dock_until) {
      r.hal.sim_bits &= ~(1u << sim_inputs::DOCK_POWER);
      dock_until = -1;
    }
    // ---- brain: hazards, a few per minute, each cleared after 50 to 400 ms
    if (hazard_end >= 0 && tk >= hazard_end) {
      r.hal.sim_bits &= (1u << sim_inputs::DOCK_POWER);
      for (unsigned i = 0; i < kCliffSensors; ++i) r.hal.cliff_mm[i] = 0;
      r.hal.pitch_err_cdeg = 0;
      r.hal.roll_err_cdeg = 0;
      r.hal.depth_floor_mm = (uint16_t)kSimDefaultDepthFloorMm;
      r.hal.depth_present = true;
      hazard_end = -1;
    }
    if (hazard_end < 0 && g() % 4000 == 0) {
      ++hazards;
      long len = rnd(10, 80);
      switch (rnd(0, 11)) {
        case 0: r.hal.sim_bits |= 1u << sim_inputs::BUMPER_LEFT; break;
        case 1: r.hal.cliff_mm[rnd(0, (int)kCliffSensors - 1)] = (uint8_t)rnd(100, 255); break;  // revision C: six
        case 2: r.hal.pitch_err_cdeg = (int16_t)(rnd(0, 1) ? 2000 : -2000); break;
        case 3: r.hal.sim_bits |= 1u << sim_inputs::GRIP_LEFT; break;
        case 4: r.hal.sim_bits |= 1u << sim_inputs::TOUCH_BACK; break;
        case 5: r.hal.sim_bits |= 1u << sim_inputs::HATCH_OPEN; break;
        case 6: r.hal.sim_bits |= 1u << sim_inputs::LOW_ACCELERATION; break;
        case 7: if (g() % 4 == 0) r.hal.sim_bits |= 1u << sim_inputs::STOP_BUTTON; break;
        case 8: r.stop_heartbeat(); break;  // the brain stalls; it says HELLO again later
        // revision B: a slope of 7.5 to 12 deg for 0.6 to 1.5 s (R24), the floor ahead lost, frames stop
        case 9:
          r.hal.pitch_err_cdeg = (int16_t)rnd(750, 1200);
          r.hal.roll_err_cdeg = (int16_t)rnd(-300, 300);
          len = rnd(120, 300);
          break;
        case 10: r.hal.depth_floor_mm = (uint16_t)(rnd(0, 1) ? 65535 : rnd(100, 290)); break;
        case 11: r.hal.depth_present = false; break;
      }
      hazard_end = tk + len;
    }
    // ---- brain: a new behaviour every 0.5 to 4 s
    if (tk >= next_action && r.c.link_up()) {
      next_action = tk + rnd(100, 800);
      int pick = rnd(0, 11);
      // a driving behaviour on a robot that is not standing stands up first (revision C: the wheels move only
      // standing, rules.travel_posture_mask; revision B also drove in TALL)
      bool to_stand = false;
      if (pick >= 3 && pick <= 5 && r.c.posture() != posture::STAND) { pick = 0; to_stand = true; }
      uint8_t mask = 0;
      int res = -1;
      if (pick <= 2) {
        mask = 0xC0;
        r.lease(mask);
        Posture p;
        // revision B: 0..7 (TUCK, PREEN_LEFT and PREEN_RIGHT are spine-owned; 4 and 5 are refused)
        p.pose = (uint8_t)(to_stand ? pose::STAND : (pick == 0 ? rnd(1, 2) : rnd(0, 7)));
        if (p.pose >= pose::TUCK) { mask = 0xFF; r.lease(mask); }
        p.ttl_ms = 250;
        p.flags = dock_until >= 0 ? 1 : 0;
        res = r.cmd(p);
      } else if (pick <= 4) {
        mask = 0xC0;
        r.lease(mask);
        WheelMove wm;
        wm.distance_mm = (int16_t)rnd(-400, 800);
        wm.turn_cdeg = (int16_t)(rnd(0, 2) ? 0 : rnd(-18000, 18000));
        // revision C (PROTOCOL.md 13.4): a reverse is a straight retrace inside the allowance the spine reports
        // (SIM_STATUS); with none left the brain drives forward instead
        if (wm.distance_mm < 0) {
          const int allow = (int)r.c.retrace_allowance_mm();
          wm.turn_cdeg = 0;
          wm.distance_mm = (int16_t)(allow >= 1 ? -rnd(1, allow) : -wm.distance_mm);
        }
        wm.speed_mm_s = (uint16_t)rnd(1, lim::k_wheel_speed_fwd_confirmed_mm_s);  // revision A: 350
        wm.yaw_rate_dps = (uint8_t)rnd(1, lim::k_yaw_rate_dps);
        wm.ttl_ms = 250;
        res = r.cmd(wm);
      } else if (pick <= 5) {
        mask = 0xC0;
        r.lease(mask);
        vel_run = true;
        vel_v = (int16_t)rnd(-lim::k_wheel_speed_rev_mm_s, lim::k_wheel_speed_fwd_confirmed_mm_s);  // revision A: -100 to 350
        vel_w = (int16_t)rnd(-lim::k_yaw_rate_dps * 100, lim::k_yaw_rate_dps * 100);  // revision A: 9000
        if (vel_v < 0 && (vel_w != 0 || r.c.retrace_allowance_mm() < 1.0f)) {
          // revision C: reversing only straight and with a retrace allowance left
          if (r.c.retrace_allowance_mm() >= 1.0f) vel_w = 0;
          else vel_v = (int16_t)-vel_v;
        }
        res = 0;
      } else if (pick <= 8) {
        mask = (uint8_t)rnd(1, 63);
        r.lease(mask);
        JointMove jm;
        jm.mask = mask;
        jm.flags = (uint8_t)((mask & 0x1C) == 0x1C ? rnd(0, 1) : 0);  // WORLD_HOLD needs H1 H2 H3
        jm.duration_ms = (uint16_t)rnd(0, 3000);
        jm.ttl_ms = 250;
        for (int j = 0; j < 6; ++j)
          if (mask & (1u << j)) jm.target_cdeg[j] = (int16_t)rnd(lim::kJoints[j].hard_min_cdeg, lim::kJoints[j].hard_max_cdeg);
        res = r.cmd(jm);
      } else if (pick == 9) {
        mask = 0x1F;
        r.lease(mask);
        Knock k;
        k.taps = (uint8_t)rnd(1, 5);
        k.ttl_ms = 250;
        res = r.cmd(k);
      } else if (pick == 10) {
        Lights l;
        l.pattern = (uint8_t)rnd(0, 10);
        l.colour = (uint8_t)rnd(0, 3);
        l.brightness_pct = (uint8_t)rnd(0, 100);
        l.duration_ms = (uint16_t)rnd(0, 5000);
        res = r.cmd(l);
      } else {
        Halt h;
        h.mask = (uint8_t)rnd(1, 255);
        res = r.cmd(h);
        vel_run = false;
      }
      ++motions;
      ++results[pick * 100 + res];  // key: behaviour * 100 + result code
      run_mask = mask;
      run_until = tk + rnd(100, 1000);
      if (pick != 5) vel_run = false;
    }
    // ---- brain: keep the behaviour alive (RENEW at 10 Hz, LEASE at 1 Hz) until it loses interest
    if (tk < run_until && run_mask) {
      if (tk % 20 == 0) {
        if (vel_run) {
          WheelVelocity wv;
          wv.v_mm_s = vel_v;
          wv.yaw_rate_cdps = vel_w;
          wv.ttl_ms = 250;
          r.post(wv);
        } else {
          Renew rn;
          rn.mask = run_mask;
          rn.ttl_ms = 250;
          r.post(rn);
        }
      }
      if (tk % 200 == 100) { Lease l; l.mask = run_mask; l.lease_ms = 2000; r.post(l); }
    }
    bool was_up = r.c.link_up();
    r.tick();
    if (was_up && !r.c.link_up()) ++link_losses;
    // ---- observations
    ++state_ticks[r.c.state() & 7];
    for (const auto& e : r.rx)
      if (e.id == ID_EVENT && e.v[1] == event::REFLEX) ++reflexes[(int)e.f("reason")];
    r.clear();
    min_pct = std::min(min_pct, (int)r.hal.battery_pct);
    for (unsigned j = 0; j < kJoints; ++j) max_temp = std::max(max_temp, (int)lroundf(r.hal.temp_model_C[j]));
    max_thermal = std::max(max_thermal, (int)r.c.thermal_step());
  }
  CHECK_EQ(r.inv.violations, 0);
  if (r.inv.violations) fprintf(stderr, "  first violation: %s\n", r.inv.first.c_str());
  CHECK(r.hal.travelled_mm > 10000.0f);  // the robot really did drive
  const char* sn[8] = {"BOOT", "SAFE_SIT", "READY", "MOVING", "HELD", "DOCKED", "FAULT", "ESTOP"};
  fprintf(stderr, "  %ld ticks = %.0f s simulated; %ld behaviours; %ld hazards; %ld faults cleared; %ld link losses\n",
          kTicks, kTicks * kTickMs / 1000.0, motions, hazards, faults_cleared, link_losses);
  fprintf(stderr, "  time in state:");
  for (int s = 0; s < 8; ++s) fprintf(stderr, " %s %.0f s", sn[s], state_ticks[s] * kTickMs / 1000.0);
  fprintf(stderr, "\n  reflexes by reason:");
  for (auto& kv : reflexes) fprintf(stderr, " %d:%ld", kv.first, kv.second);
  fprintf(stderr, "\n  command results:");
  for (auto& kv : results) fprintf(stderr, " %d:%ld", kv.first, kv.second);
  fprintf(stderr, "\n  travelled %.1f m; battery min %d %%; hottest servo %d C; highest thermal step %d\n",
          r.hal.travelled_mm / 1000.0, min_pct, max_temp, max_thermal);
  fprintf(stderr, "  output-limit violations %ld\n", r.inv.violations);
  // coverage: the soak must reach every thermal step and the slope reflex (reason 22), or it proves less
  CHECK_EQ(max_thermal, (int)thermal_step::CUT);
  CHECK(reflexes.count(reason::SLOPE) == 1);
  std::sort(hist.begin(), hist.end());
  if (!hist.empty())
    fprintf(stderr, "  Controller::tick() wall time over %zu ticks: mean %.2f us, p99 %.2f us, p99.99 %.2f us, worst %.2f us\n",
            hist.size(), r.tick_ns_total / 1000.0 / r.tick_count, hist[hist.size() * 99 / 100] / 1000.0,
            hist[hist.size() * 9999 / 10000] / 1000.0, hist.back() / 1000.0);
  fprintf(stderr, "  sizeof(Controller) %zu bytes, sizeof(SimHal) %zu bytes\n", sizeof(Controller), sizeof(SimHal));
}
