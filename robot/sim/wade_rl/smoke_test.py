#!/usr/bin/env python3
"""Step the Wade environment with random actions and report policy steps per second.
This checks that the environment runs; it does not train anything."""
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from env import WadeEnv  # noqa: E402


def zero_action_check(steps=250):
    """Sanity: with zero action (hold the ready stance) and no randomisation the robot should stand."""
    env = WadeEnv(seed=1, randomise=False)
    env.reset()
    for i in range(steps):
        _, _, term, _, info = env.step(np.zeros(env.act_dim))
        if term:
            return dict(stood_s=i / env.policy_hz, terminated=True)
    return dict(stood_s=steps / env.policy_hz, terminated=False, final_tilt_deg=round(info["tilt_deg"], 2))


def main(steps=1500, seed=0):
    zc = zero_action_check()
    env = WadeEnv(seed=seed, randomise=True)
    rng = np.random.default_rng(seed)
    obs = env.reset()
    assert obs.shape == (env.obs_dim,) and np.all(np.isfinite(obs))
    episodes, ep_len, lens, terms_sum = 0, 0, [], {}
    t = time.time()
    for i in range(steps):
        obs, r, term, trunc, info = env.step(rng.uniform(-1, 1, env.act_dim))
        assert np.all(np.isfinite(obs)) and np.isfinite(r)
        for k, v in info["terms"].items():
            terms_sum[k] = terms_sum.get(k, 0.0) + v
        ep_len += 1
        if term or trunc:
            episodes += 1
            lens.append(ep_len)
            ep_len = 0
            obs = env.reset()
    dt = time.time() - t
    out = dict(zero_action_no_randomisation=zc, policy_steps=steps, wall_s=round(dt, 2), policy_steps_per_s=round(steps / dt, 1),
               sim_seconds_per_wall_second=round(steps / env.policy_hz / dt, 2), obs_dim=env.obs_dim, act_dim=env.act_dim,
               substeps=env.substeps, episodes_ended=episodes, mean_episode_len_steps=float(np.mean(lens)) if lens else None,
               mean_reward_terms={k: round(v / steps, 4) for k, v in terms_sum.items()},
               note="Random actions on one CPU core: episodes end quickly because the robot falls.  No policy has been trained.")
    print(json.dumps(out, indent=1))
    (Path(__file__).resolve().parent / "smoke_test_result.json").write_text(json.dumps(out, indent=1) + "\n")
    return out


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 1500)
