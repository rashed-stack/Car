"""The stop reflex (round 4, fix round 4, rules R1 to R5).

The body's safety no longer rests on a list of stop words. The brain acts on what it can know for certain:

  R1  hold on speech: whenever an utterance reaches the brain while the body is active, the body is held at
      once, whatever the words and whatever the language, before the model is asked. Held means the running
      movement is cancelled (protocol HALT on every resource: the motion ends where it is, the robot does
      not sit), background work that can move the body is cancelled, and movement calls still pending from
      the turn in flight are dropped. The model is told what was interrupted and may start it again.
  R2  stop words: a stop word on the list still sends the full stop (protocol STOP: stop and sit). If the body
      was active when it was heard, no tool that moves the body may run in that turn. A pure stop command is
      answered by the brain alone.

plan_turn() is the one decision both the application (RishaApp.hear) and the persona evaluation
(persona/evals/run.py) take, so the two cannot drift apart (R5). The application measures "active" from
the body and its own tasks (RishaApp.body_activity); the evaluation asks the same function about its simulated
robot (fix round 7, W7.3; a declared "body_active": true is made real first by a slow movement, and since fix round
8 a declared false does not hide a robot that is really active).

Fix round 8 (W8.1): a stop word on the list sends STOP first, then the hold; the hold's HALT is sent the way STOP is
sent (it does not wait behind another command on the link).
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .stop_words import has_stop_word, is_stop_only, stop_and_pure  # noqa: F401  (has_stop_word, is_stop_only: kept)


@dataclass(frozen=True)
class TurnPlan:
    active: bool                 # the body was active when the utterance arrived
    hold: bool                   # R1: HALT sent, background cancelled, pending movement dropped
    stop: bool                   # R2: a stop word on the list: STOP sent (stop and sit)
    pure: bool                   # R2: nothing but a stop command: the brain answers, no model turn
    restrict: bool               # R2/R3: stop word while active: no tool that moves the body runs this turn
    doing: tuple = field(default_factory=tuple)   # what was interrupted, a few words each

    def as_dict(self) -> dict:
        return {"active": self.active, "hold": self.hold, "stop": self.stop, "pure": self.pure,
                "restrict": self.restrict, "doing": list(self.doing)}


def plan_turn(text: str, active: bool, defaults: dict, doing=()) -> TurnPlan:
    """What the brain does with one utterance, before any model call. `active`: the body was active when the
    utterance arrived (R1); `doing`: what was going on. The words are read only for the stop list (R2)."""
    stop, pure = stop_and_pure(text, defaults)        # round 7 (N-01): one fold for both checks, same answers
    return TurnPlan(active=bool(active), hold=bool(active), stop=stop, pure=pure, restrict=stop and bool(active),
                    doing=tuple(doing) if active else ())


def doing_text(doing) -> str:
    items = [d for d in doing if d]
    if not items:
        return "moving"
    return ", ".join(items[:3]) + (f" and {len(items) - 3} more" if len(items) > 3 else "")


def hold_field(plan: TurnPlan | None) -> str | None:
    """The [state] line's words for this turn's hold or stop (R1, R2, R6), or None when neither happened."""
    if plan is None:
        return None
    if plan.stop and plan.restrict:
        return f"stopped by a stop word, was doing: {doing_text(plan.doing)}; the body will not move this turn"
    if plan.stop:
        return "stop word heard at rest; stop sent, nothing was moving"
    if plan.hold:
        return f"held because someone spoke, was doing: {doing_text(plan.doing)}"
    return None
