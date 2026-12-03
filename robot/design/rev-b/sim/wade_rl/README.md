# Wade learning scaffold

**NO WALKING POLICY HAS BEEN TRAINED.** Nothing in this directory makes the robot walk, in
simulation or on hardware. It is the environment a walking policy would be trained in, written
so that it runs and can be checked.

## What is here

| File | What it is |
|---|---|
| `env.py` | `WadeEnv`: one Wade robot (duck core on the leg kit) on the CPU MuJoCo model from `../gen_mjcf.py`. `reset()` and `step(action)` with no gym dependency. |
| `smoke_test.py` | Steps the environment with random actions and reports policy steps per second. Also checks that zero action holds the ready stance. |
| `smoke_test_result.json` | The last smoke-test output from this container. |

## How it follows MASTER_SPEC.md section 9 (spec `undercarriages.wade.policy`)

- **Policy rate:** 50 Hz; 20 physics steps of 1 ms each per action.
- **Actions:** 10 leg joint targets = ready pose + 0.25 x action, action clipped to [-1, 1]. The targets go through the same servo model as the experiments: speed-capped setpoint, 80% torque cap.
- **Observations (46):** gyro (3), projected gravity (3), velocity command (3), 10 leg joint positions relative to the ready pose, 10 leg joint speeds, last action (10), gait phase as sin/cos (2), foot contacts (2), neck pose N1, N2, H1 (3).
- **Reward terms:** linear-velocity tracking, yaw-rate tracking, imitation of a reference gait, torque penalty, action-rate penalty, alive bonus. Weights are placeholders.
- **The reference gait is a stand-in** (a sinusoidal hip and knee pattern at two steps a second). The spec's own parametric walk generator does not exist yet.
- **Termination:** torso tilt over 45 degrees, centre of mass below 120 mm, or any part other than a sole touching the floor; truncation after 20 s.
- **Domain randomisation, parsed from the spec text at run time:** floor friction 0.5-1.0; link masses +/-10%; torso mass +/-0.15 kg; centre of mass +/-5 cm (applied to the torso's x and y, as written; it is large); servo gain +/-10%; command delay 0-40 ms; pushes every 5-10 s; pack voltage 9.6-12.6 V (torque limits scaled by V/12, the spec's assumption); neck pose anywhere in its range; sensor noise (levels are estimates, the spec gives none).
- **Not modelled yet:** backlash of 0.5-1 degree as a passive hinge, and the bench (BAM) servo fits. Both are spec items that need bench data that does not exist yet.

## Measured here

```
python wade_rl/smoke_test.py 1500
```

On this container (one CPU core, shared): about 600 policy steps per second, about 12 simulated
seconds per wall second, for one robot. Zero action without randomisation held the ready stance
for the full 5 s check. With random actions, episodes end after about one second because the
robot falls, which is what random actions should do. See `smoke_test_result.json` for the numbers
from the last run.

## What training would take (from the spec, not measured)

The spec plans mjlab 1.6.1 on MuJoCo Warp, PPO with a small MLP, 4,096 parallel robots, and
expects "a usable gait in 1-2 hours on one GPU" (brief 02, quoting Microduck's README; GPU model
not stated), about USD 150 of rented time (estimate). At the 600 steps per second measured here on
one CPU core, the same number of samples would take months, so this CPU class is for checking the
environment's definitions, not for training. The spec's simulation gate GL3 is "policy tracks
0.10 m/s with full randomisation"; that gate has not been attempted.
