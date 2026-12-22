"""Round 6, G2 and G3 (design/rev-c/round6/DESIGN-MIND.md sections 3 and 4, plan check P01, P12, P13): the [house]
line and the house_devices tool give the model the comfort devices the present speaker may switch, from the owner's
table; no state, no security or unclassed row, nothing for a guest while the guest switch is off. The policy is not
changed: a call that names no single device is still asked of the owner and refused to a guest. And when the owner's
unlock ends, the model conversation starts afresh, so a guest cannot ask what was done for the owner."""
import asyncio
import copy
import json
import re
import time
import warnings
from pathlib import Path

import pytest

from risha_brain.app import house_line as H
from risha_brain.app.session import guest_safe_policy_config, product_tool_defs
from risha_brain.paths import load_data
from risha_brain.policy import Policy
from risha_brain.tool_motion import declarations, moves_body

ROBOT = Path(__file__).resolve().parents[2]
EVAL_TABLE = json.loads((ROBOT / "persona" / "evals" / "owner_connectors.json").read_text())
HA = "mcp__homeassistant__"

PLANTED = {
    "switch.kettle": {"class": "comfort", "name": "Kettle plug"},                 # the owner classed a plug comfort
    "cover.blinds": {"class": "comfort", "device_class": "blind", "name": "Study blinds"},
    "light.garage_light": {"class": "comfort"},                                   # a security word in its id
    "light.porch": {"class": "comfort", "area": "Front door"},                    # a security word in its area
    "light.keypad_light": {"class": "comfort", "name": "Keypad light"},           # P13: keypad
    "light.hall_lamp": {"class": "comfort", "name": "Intercom lamp"},             # P13: intercom
    "light.bath": {"class": "comfort", "name": "مصباح الباب"},                     # P13: Arabic "door"
    "cover.garage": {"class": "comfort", "device_class": "garage"},               # tried to loosen: stays security
    "camera.porch": {"class": "comfort"},                                         # a security domain
    "lock.side_door": {"class": "comfort"},                                       # a lock hand-classed comfort
    "scene.away": {"class": "comfort", "devices": ["light.hallway", "lock.front_door"]},   # sets a lock
    "fan.bedroom": {"name": "Bedroom fan"},                                       # no class
}
OWNER_ROWS = ["climate.living_room", 'cover.blinds "Study blinds"', "light.ceiling", "light.desk_lamp",
              "light.hallway", "light.kitchen", "light.living_room", "light.living_room_ceiling",
              "light.living_room_lamp", "light.reading_lamp", "scene.goodnight", "scene.movie",
              'switch.kettle "Kettle plug"']
SECURITY_IDS = ["lock.front_door", "lock.back_door", "alarm_control_panel.house", "light.garage_light", "light.porch",
                "light.keypad_light", "light.hall_lamp", "light.bath", "cover.garage", "camera.porch",
                "lock.side_door", "scene.away", "fan.bedroom"]


class Clock:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


def make(role="owner", switch=False, table=None, owner_name="Omar"):
    clock = Clock()
    p = Policy(clock=clock, config=guest_safe_policy_config())
    p.house_table = copy.deepcopy(table if table is not None else {**EVAL_TABLE["house"], **PLANTED})
    p.config.setdefault("connectors", {}).setdefault("servers", {}).update(copy.deepcopy(EVAL_TABLE["servers"]))
    p.guest_house_allowed = switch
    p.owner_name = owner_name
    if role == "owner":
        p.unlock_owner("local_page")
    p.clock_obj = clock
    return p


def listed(line):
    line = line.replace(H.LINE_OWNER_MORE, "")      # round 7 (decision 17): the owner's line ends with this sentence
    return line.split("by entity id: ", 1)[1].split("; ") if "by entity id: " in line else []


def test_line_owner_lists_comfort_only():
    line = H.build_house_line(make("owner"))
    assert line.startswith("[house] devices you may switch now, by entity id: ")
    assert listed(line) == OWNER_ROWS, listed(line)
    for e in SECURITY_IDS:
        assert e not in line, e


def test_line_guest_switch():
    on = H.build_house_line(make("guest", True))
    assert listed(on) == OWNER_ROWS
    off = H.build_house_line(make("guest", False))
    # round 7 (decision 17): the sentence that fits what is asked; for a lock, an alarm, a door or a camera the
    # security sentence (without its offer of the lights, which a guest cannot have while guests are off)
    assert off == ('[house] guests can\'t use the house controls here; for lights, heating, music or blinds, if asked, '
                   'say: "Guests can\'t use the house controls here. Omar can turn that on in my set-up page."; for '
                   'locks, alarms, doors, the garage or cameras, if asked, say: "That\'s a security device. Locks, '
                   'alarms, the garage and cameras are only for Omar, from their phone."')
    assert not re.search(r"\b[a-z_]+\.[a-z0-9_]+\b", off), off             # no entity id at all


def test_line_every_listed_row_allowed():
    for role, switch in (("owner", False), ("guest", True)):
        p = make(role, switch)
        for row in listed(H.build_house_line(p)):
            e = row.split(" ", 1)[0]
            for tool in ("turn_on", "turn_off"):
                d = p.decide(HA + tool, {"entity": e})
                assert d.behavior == "allow" and d.rule == "house_comfort", (role, e, d)
    # the policy is unchanged: a call naming no single device is still asked of the owner and refused to a guest
    assert make("owner").decide(HA + "list_entities", {}).behavior == "ask"
    assert make("guest", True).decide(HA + "list_entities", {}).behavior == "deny"
    assert make("guest", True).decide(HA + "turn_on", {"entity": "lock.front_door"}).rule == "house_owner_only"


def test_line_hand_classed_lock_and_security_words():
    p = make("owner")
    rows = [e for e, _n in H.usable_rows(p)]
    for e in ("lock.side_door", "cover.garage", "camera.porch", "scene.away", "light.garage_light", "light.porch",
              "light.keypad_light", "light.hall_lamp", "light.bath", "fan.bedroom"):
        assert e not in rows, e


def test_line_no_state_no_security_count():
    table = {f"light.lamp_{i}": {"class": "comfort"} for i in range(5)}
    table.update({f"lock.door_{i}": {"class": "security"} for i in range(7)})
    for p in (make("owner", table=table), make("guest", True, table=table)):
        line = H.build_house_line(p)
        assert not re.search(r"\b(on|off|locked|unlocked|open|closed|armed|state)\b", line.split(":", 1)[0] + " "
                             + line.split(":", 1)[-1].replace("light.lamp_", "")), line
        assert "7" not in line and "12" not in line and "lock" not in line, line


def test_line_200_rows():
    table = {f"light.lamp_{i:03d}": {"class": "comfort"} for i in range(145)}
    table.update({f"lock.door_{i:02d}": {"class": "security"} for i in range(55)})
    line = H.build_house_line(make("owner", table=table))
    assert line.startswith("[house] 145 devices you may switch now; find the one meant with house_devices"), line
    assert len(line) < H.MAX_CHARS
    t0 = time.perf_counter()
    for _ in range(5):
        H.build_house_line(make("owner", table=table))
    assert (time.perf_counter() - t0) / 5 < 0.5            # a loose guard only; the cached line costs far less


def test_line_empty_table_and_not_connected():
    assert H.build_house_line(make("owner", table={})) == ""
    # round 7 (decision 17): the owner's line also says that a device not listed can still be asked for
    assert H.build_house_line(make("owner", table={}), True) == H.LINE_NONE + H.LINE_OWNER_MORE
    assert H.build_house_line(make("owner", table={"lock.x": {"class": "security"}})) == H.LINE_NONE + H.LINE_OWNER_MORE
    assert H.build_house_line(make("guest", True, table={"lock.x": {"class": "security"}})) == H.LINE_NONE


def test_house_devices_tool():
    p = make("owner")
    text, err = H.house_devices_result(p, {"words": "living room"})
    assert not err and "light.living_room" in text and "climate.living_room" in text, text
    assert "lock." not in text
    text, err = H.house_devices_result(p, {"kind": "climate"})
    assert text == "Devices you may switch: climate.living_room", text
    # a security device matched by words gives the same answer as nothing at all
    nothing = H.house_devices_result(p, {"words": "zzzz"})
    assert H.house_devices_result(p, {"words": "front door"}) == nothing == (H.TOOL_NOTHING, False)
    assert H.house_devices_result(p, {"words": "garage"}) == nothing
    big = make("owner", table={f"light.lamp_{i:03d}": {"class": "comfort"} for i in range(80)})
    assert H.house_devices_result(big, {"words": "lamp"})[0].count("light.") == H.MAX_FOUND
    on = H.house_devices_result(make("guest", True), {"words": "living room"})
    assert "light.living_room" in on[0] and not on[1], on
    off = H.house_devices_result(make("guest", False), {"words": "living room"})
    assert off == ("Guests can't use the house controls here. Omar can turn that on in my set-up page.", True)
    # declared, offered and decided (P12)
    assert declarations()["servers"]["mind"]["house_devices"]["moves"] is False
    assert not moves_body("mcp__mind__house_devices", {})
    assert "house_devices" in [n for n, _d, _s in product_tool_defs(load_data("app_defaults.json"))["mind"]]
    for role, switch in (("owner", False), ("guest", True), ("guest", False)):
        assert make(role, switch).decide("mcp__mind__house_devices", {"words": "lamp"}).behavior == "allow"


def test_line_cache_follows_the_role():
    """P13: a line built while the owner was unlocked is never served after a lock."""
    p = make("owner", switch=False)
    hl = H.HouseLine()
    assert listed(hl.line(p)) == OWNER_ROWS
    p.lock()
    after = hl.line(p)
    assert after.startswith("[house] guests can't use") and not re.search(r"\b[a-z_]+\.[a-z0-9_]+\b", after), after
    p.unlock_owner("local_page")
    assert listed(hl.line(p)) == OWNER_ROWS
    p.clock_obj.t += 31 * 60                                 # the unlock runs out by time
    assert hl.line(p).startswith("[house] guests can't use")


# ------------------------------------------------------------------ through RishaApp

pytest.importorskip("claude_agent_sdk")
warnings.filterwarnings("ignore")
from fake_client import FakeClient  # noqa: E402
from risha_brain.app.stack import make_stack  # noqa: E402
from risha_brain.voice.base import ConsoleTTS  # noqa: E402


async def _stack(tmp_path, scripts=()):
    FakeClient.scripts = list(scripts)
    FakeClient.instances = []
    FakeClient.connect_fails = False
    ref = [None]
    s = await make_stack(memory_dir=str(tmp_path / "mem"), persona_dir=str(tmp_path / "nopersona"),
                         tts=ConsoleTTS(out=lambda _x: None, simulate_time=False),
                         client_factory=FakeClient.factory(ref), time_of_day="10:30", connect_model=False,
                         state_dir=str(tmp_path / "state"))
    ref[0] = s.app
    await s.app.start()
    return s


def run(coro):
    return asyncio.run(asyncio.wait_for(coro, 90))


def test_line_in_prompt(tmp_path):
    """The app puts the [house] line right after the [state] line, from the owner's table."""
    async def main():
        s = await _stack(tmp_path, [[("text", "On.")], [("text", "Sorry.")]])
        s.policy.house_table = copy.deepcopy(EVAL_TABLE["house"])
        s.policy.owner_name = "Omar"
        s.policy.unlock_owner("local_page")
        await s.app.hear("turn on the desk lamp")
        s.policy.lock()
        await asyncio.sleep(0.1)
        await s.app.hear("turn on the desk lamp")
        prompts = [p for c in FakeClient.instances for p in c.prompts]
        await s.close()
        return prompts
    owner_p, guest_p = run(main())
    lines = owner_p.split("\n")
    assert lines[0].startswith("[state] ") and lines[1].startswith("[house] devices you may switch now, by entity id: ")
    assert "light.desk_lamp" in lines[1] and lines[2] == "turn on the desk lamp"
    g = guest_p.split("\n")
    assert g[1].startswith("[house] guests can't use the house controls here") and "light." not in guest_p


def test_role_wall_new_session_when_the_unlock_ends(tmp_path):
    """P01: an owner turn names lock.front_door; the unlock ends; the guest's turn runs on a new model session with an
    empty recap, and nothing of the owner's turn is in its prompt or its system prompt. The new session is started
    in the background as soon as the unlock ends, so the guest's first turn does not wait for it."""
    async def main():
        s = await _stack(tmp_path, [[("text", "Done, lock.front_door is locked.")], [("text", "Hello!")],
                                    [("text", "Done.")], [("text", "Hi.")]])
        out = {}
        for how in ("lock", "expiry"):
            s.policy.unlock_owner("local_page")
            r_owner = await s.app.hear("lock the front door, lock.front_door")
            n_before = len(FakeClient.instances)
            mark = len(s.app.events)
            t_lock = time.perf_counter()
            if how == "lock":
                s.policy.lock()
            else:
                s.policy._unlock_until = s.policy.clock() - 1.0
            while not any(e["kind"] == "session_recycle" and e["reason"] == "role changed to guest"
                          for e in s.app.events[mark:]) or len(FakeClient.instances) == n_before:
                await asyncio.sleep(0.005)
            while s.app._recycle_task is not None and not s.app._recycle_task.done():
                await asyncio.sleep(0.005)
            recycle_ms = (time.perf_counter() - t_lock) * 1000
            recap_after = list(s.app._recap)
            r_guest = await s.app.hear("what did you just do for Omar?")
            new = FakeClient.instances[-1]
            out[how] = dict(new_session=len(FakeClient.instances) > n_before, recap=recap_after,
                            system=new.options.system_prompt, prompts=list(new.prompts),
                            owner_ms=r_owner.end_ms, guest_ms=r_guest.end_ms, recycle_ms=recycle_ms)
            for e in [e for e in s.app.events if e["kind"] == "session_recycle"]:
                out[how].setdefault("reasons", []).append(e["reason"])
        await s.close()
        return out
    out = run(main())
    for how, o in out.items():
        assert o["new_session"] and o["recap"] == [], (how, o["recap"])
        assert "role changed to guest" in o["reasons"]
        assert "lock." not in o["system"] and not any("lock." in p for p in o["prompts"]), (how, o["prompts"])
        assert "front door" not in o["system"]
    print("role wall timings (fake model):", {h: {k: round(v, 1) for k, v in o.items() if k.endswith("_ms")}
                                              for h, o in out.items()})


def test_role_wall_not_for_the_owner_or_owner_mode(tmp_path):
    """No new session while the owner stays unlocked, nor from guest to owner."""
    async def main():
        s = await _stack(tmp_path, [[("text", "a")], [("text", "b")], [("text", "c")]])
        await s.app.hear("hello")                      # guest
        s.policy.unlock_owner("local_page")
        await s.app.hear("hello again")                # owner, after a guest: no wall
        await s.app.hear("and again")                  # owner
        reasons = [e["reason"] for e in s.app.events if e["kind"] == "session_recycle"]
        recap = list(s.app._recap)
        await s.close()
        return reasons, recap
    reasons, recap = run(main())
    assert "role changed to guest" not in reasons and len(recap) == 6, (reasons, recap)


def test_usable_rows_each_filter_holds_alone(monkeypatch):
    """The three filters of usable_rows (the owner's table, the policy's own house_class, the security words) each
    keep the guest away from security and unclassed rows on their own, so a fault in one is not hidden by another;
    and usable_rows itself gives a guest nothing while the switch is off, whatever its caller checks first."""
    assert H.usable_rows(make("guest", False)) == []
    assert H.usable_rows(make("owner", False)) != []
    p = make("guest", True)
    # 1. the table alone: the policy's call class and the word list say nothing
    monkeypatch.setattr(p, "house_class", lambda tool, args=None: ("comfort", "test"))
    monkeypatch.setattr(H, "_security_hint", lambda e, row: False)
    ids = [e for e, _n in H.usable_rows(p)]
    assert not set(ids) & {"lock.front_door", "lock.back_door", "alarm_control_panel.house", "cover.garage",
                           "camera.porch", "lock.side_door", "scene.away", "fan.bedroom"}, ids
    monkeypatch.undo()
    # 2. the policy's call class alone: the table says comfort for every row
    p = make("guest", True)
    monkeypatch.setattr(p, "entity_class", lambda e, _depth=0: "comfort")
    monkeypatch.setattr(H, "_security_hint", lambda e, row: False)
    ids = [e for e, _n in H.usable_rows(p)]
    assert not set(ids) & {"lock.front_door", "lock.back_door", "alarm_control_panel.house", "cover.garage",
                           "camera.porch", "lock.side_door", "light.garage_light"}, ids
    monkeypatch.undo()
    # 3. the security words alone: both the table and the call class say comfort
    p = make("guest", True)
    monkeypatch.setattr(p, "entity_class", lambda e, _depth=0: "comfort")
    monkeypatch.setattr(p, "house_class", lambda tool, args=None: ("comfort", "test"))
    ids = [e for e, _n in H.usable_rows(p)]
    assert not set(ids) & {"light.garage_light", "light.porch", "light.keypad_light", "light.hall_lamp", "light.bath",
                           "lock.front_door", "camera.porch", "alarm_control_panel.house"}, ids
