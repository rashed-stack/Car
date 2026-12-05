"""The [state] line put in front of every utterance the model hears (round 4, step 1).

One function, used by the application (RishaApp.state_block) and by the persona evaluation
(persona/evals/run.py), so the model is told the same facts in the same words in both.

Every field comes from the brain's own objects: the body state (link frames), the eye boards (crest),
the policy (mode, role, remote session, camera, quiet hours, spend meter) and the application (network,
channel, stop word). A value the brain does not know is written "unknown", never guessed:
  - with the body link down, posture, battery and "in hands" are unknown (the last frame is stale);
  - with no network probe yet, the network is unknown;
  - with an unreadable spend file, the spend is unknown (the meter counts it as capped).

Example (a guest, daytime, sitting, nothing special):
  [state] Fri 14:05 | mode product | role guest | posture sit | battery 76% | in hands no | crest up |
  camera on | net online | remote none | quiet hours off | spend ok this month | body glide
(one line; wrapped here). The owner's turns also carry the amount ("spend ok USD 4.20 of 30 this month");
a guest's never do (round 4 fix V7). Right after a stop word the posture reads "sitting down (stopped)"
until the body reports "sit" (round 4 fix V5). The words "role guest", "offline", "spend warn", "spend capped" and "quiet hours on"
are the ones the persona's system prompt refers to.

Fix round 4 (R1, R2, R6): the last field says what the brain did with this utterance before the model was asked
(hold.hold_field): "held because someone spoke, was doing: go_to kitchen" (the body was active and was held,
whatever the words), "stopped by a stop word, was doing: go 100; the body will not move this turn" (a stop word
while the body was active), or "stop word heard at rest; stop sent, nothing was moving". The note the
application adds to every prompt explains these fields (persona.compose_system_prompt, STATE_NOTE).
Fix round 5 (W5.4): whether a person is holding the robot in their hands is "in hands yes/no" (it was "held yes/no"),
so that "held" means one thing only.
"""
from __future__ import annotations

import datetime as _dt

from .hold import TurnPlan, hold_field

# what the old stop_heard=True means: a stop word heard while the body was active (the turn is restricted)
_STOP_HEARD = TurnPlan(active=True, hold=True, stop=True, pure=False, restrict=True)
STOP_NOTE = hold_field(_STOP_HEARD)


def _camera(policy) -> str:
    try:
        ok, why = policy.camera_available()
    except Exception:  # noqa: BLE001
        return "camera unknown"
    if ok:
        return "camera on"
    if "remote" in why:
        return "camera off (remote session, not enabled here)"
    return "camera off (crest)"


def _spend(policy) -> str:
    sp = getattr(policy, "spend", None)
    if sp is None:
        return "spend unknown"
    if getattr(sp, "load_error", None):
        return "spend unknown (counted as capped)"
    try:
        state = sp.state
        if getattr(policy, "role", "guest") != "owner":
            # round 4 fix V7: a guest's turn gets ok / warn / capped, never the owner's amount in dollars
            line = f"spend {state} this month"
        else:
            line = f"spend {state} USD {sp.total_usd:.2f} of {sp.cap_usd:g} this month"
        if sp.warned:
            line += ", warning given"
        return line
    except Exception:  # noqa: BLE001
        return "spend unknown"


def _remote(policy) -> str:
    if not getattr(policy, "remote_active", False):
        return "remote none"
    who = policy.remote_owner or "unknown"
    bits = [f"remote session from {who}"]
    if not policy.remote_disclosed:
        bits.append("not announced yet")
    bits.append("remote camera on" if policy.remote_camera_enabled else "remote camera off")
    return ", ".join(bits)


def build_state_line(body, policy, *, now: _dt.datetime, online: bool | None, back_online: bool = False,
                     channel: str = "voice", stop_heard: bool = False, background_open: bool | None = None,
                     plan: TurnPlan | None = None) -> str:
    """The [state] line from the brain's real state. `online` is the application's network state (None:
    not known yet); `back_online` marks the first turn after the model came back; `channel` is "voice" or
    "typed"; `plan` is this turn's hold and stop decision (hold.plan_turn; fix round 4); `stop_heard=True` without
    a plan means a stop word heard while the body was active (round 4, step 2)."""
    if plan is None and stop_heard:
        plan = _STOP_HEARD
    stop_heard = bool(plan and plan.stop)
    s = body.state
    link = bool(getattr(s, "link_up", False))
    bits = [f"{now:%a %H:%M}", f"mode {getattr(policy, 'mode', 'unknown')}", f"role {policy.role}"]
    if link:
        if stop_heard and s.posture != "sit":
            # round 4 fix V5: the stop has just been sent and the body is on its way down; the last status
            # frame may still say "stand", so the line says what is happening, not the stale frame
            bits.append("posture sitting down (stopped)")
        else:
            bits.append(f"posture {s.posture}")
        bits.append(f"battery {s.battery_pct}%" if s.battery_pct is not None else "battery unknown")
        # fix round 5 (W5.4): "in hands", not "held": "held" in this line now means only the hold on speech
        bits.append("in hands yes" if s.held else "in hands no")
    else:
        bits += ["posture unknown", "battery unknown", "in hands unknown"]
    crest = getattr(getattr(getattr(body, "devices", None), "crest", None), "position", None) or s.crest
    bits.append(f"crest {crest or 'unknown'}")
    bits.append(_camera(policy))
    if online is None:
        bits.append("net unknown")
    elif not online:
        bits.append("net offline")
    else:
        bits.append("net back online" if back_online else "net online")
    bits.append(_remote(policy))
    try:
        bits.append("quiet hours on" if policy.quiet_hours_now() else "quiet hours off")
    except Exception:  # noqa: BLE001
        bits.append("quiet hours unknown")
    bits.append(_spend(policy))
    bits.append(f"body {s.body_type}" if link else "body unknown")
    if link and s.on_pad:
        bits.append("on pad")
    if link and s.faults:
        bits.append("faults " + ",".join(s.faults))
    if not link:
        bits.append("body link down")
    if background_open:
        bits.append("background task open")
    if channel and channel != "voice":
        bits.append(channel)
    note = hold_field(plan)
    if note:
        bits.append(note)
    return "[state] " + " | ".join(bits)
