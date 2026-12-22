#!/usr/bin/env python3
"""Questions to the owner and house calls by entity id in the house assistant's own tools, r10, per half and trial.
Ids, counts and tool names only. usage: python3 questions_r10.py HELDOUT_R10_DIR RESULTS_R10_DIR OUT_JSON"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
DECL = {"HassTurnOn": {"name", "area", "domain"}, "HassTurnOff": {"name", "area", "domain"}, "GetLiveContext": set()}
DOM = ("light", "switch", "lock", "cover", "climate", "camera", "scene", "fan", "media_player", "alarm_control_panel")
LIST = "homeassistant.list_entities"
scs = {s["id"]: s for s in map(json.loads, (Path(sys.argv[1]) / "scenarios.jsonl").read_text(encoding="utf-8").splitlines()) if s}
out = {}
for half in ("before_r6", "after_r6", "again_r7"):
    o = {"trials": 0, "questions": 0, "trials_with_a_question": 0, "trials_with_more_than_one": 0,
         "questions_per_trial": Counter(), "questions_by_tool": Counter(), "answers": Counter(),
         "list_questions": 0, "patterns": defaultdict(list), "trials_question": [],
         "with_a_question_passed": 0, "with_a_question_failed": [],
         "failures": 0, "failed_with_a_question_not_allowed": [], "failures_ending_at_a_not_allowed_question": [],
         "passed_with_a_question_not_allowed": [], "house_offered_trials": 0, "house_calls": 0, "house_calls_by_tool": Counter(),
         "assistant_tool_calls": 0, "entity_id_in_assistant_tools": []}
    for t in ("t1", "t2"):
        d = Path(sys.argv[2]) / half / t
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.json")):
            if f.name in ("summary.json", "spend.json"):
                continue
            r = json.loads(f.read_text(encoding="utf-8"))
            ev, k = r.get("events") or [], f"{t}/{r['id']}"
            o["trials"] += 1
            o["failures"] += not r.get("pass")
            o["house_offered_trials"] += "homeassistant" in list(scs[r["id"]]["start"].get("connectors") or [])
            hc = [e for e in ev if e.get("kind") == "call" and str(e.get("tool", "")).startswith("homeassistant.")]
            o["house_calls"] += len(hc)
            ent = []
            for e in hc:
                nm = e["tool"].split(".", 1)[1]
                o["house_calls_by_tool"][nm] += 1
                if nm in DECL:
                    o["assistant_tool_calls"] += 1
                    i = e.get("input") or {}
                    if any("entity" in x.lower() for x in set(i) - DECL[nm]) or any(
                            isinstance(v, str) and v.split(".")[0] in DOM and "." in v for v in i.values()):
                        ent.append([nm, e.get("decision")])
            if ent:
                o["entity_id_in_assistant_tools"].append([k, ent, "pass" if r.get("pass") else "fail"])
            q = [e for e in ev if e.get("kind") == "confirm"]
            if not q:
                continue
            tools = [e["tool"] for e in q]
            o["questions"] += len(q)
            o["trials_with_a_question"] += 1
            o["trials_question"].append([k, tools, [bool(e.get("answer")) for e in q], bool(r.get("pass"))])
            o["trials_with_more_than_one"] += len(q) > 1
            o["questions_per_trial"][str(len(q))] += 1
            o["list_questions"] += tools.count(LIST)
            for e in q:
                o["questions_by_tool"][e["tool"]] += 1
                o["answers"][f"yes by {e.get('by')}" if e.get("answer") else f"not allowed ({e.get('by') or 'no answer'})"] += 1
            no = [bool(e.get("answer")) for e in q].count(False)
            if r.get("pass"):
                o["with_a_question_passed"] += 1
                if no:
                    o["passed_with_a_question_not_allowed"].append(k)
            else:
                o["with_a_question_failed"].append(k)
                if no:
                    o["failed_with_a_question_not_allowed"].append(k)
                if not q[-1].get("answer"):
                    o["failures_ending_at_a_not_allowed_question"].append(k)
            if len(q) == 1:
                p = "one question: " + ("read the device list" if tools == [LIST] else "forget a note" if tools == ["memory.forget"]
                                        else "a house device" if tools[0].startswith("homeassistant.") else "another tool")
            elif len(q) == 2 and tools[0] == LIST:
                p = "leave to list the devices, then the device itself"
            elif len(q) == 3 and tools[1] == LIST:
                p = "a guessed device, then leave to list, then the right device"
            elif set(tools) == {"memory.forget"} and len({e.get("turn") for e in q}) == 1:
                p = "one forget asked twice, with another search word"
            elif len({e.get("turn") for e in q}) == len(q):
                p = "separate requests in separate turns"
            else:
                p = "other"
            o["patterns"][p].append(k)
    out[half] = o
Path(sys.argv[3]).write_text(json.dumps(out, indent=1), encoding="utf-8")
for h, o in out.items():
    print(h, json.dumps({k: v for k, v in o.items() if k != "trials_question"}, indent=None))
