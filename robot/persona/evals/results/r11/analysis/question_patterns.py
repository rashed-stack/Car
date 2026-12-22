#!/usr/bin/env python3
"""Patterns of repeated questions to the owner, per half, from the result files. Ids, counts and tool names only.
usage: python3 question_patterns.py RESULTS_R11_DIR OUT_JSON"""
import json, sys
from collections import Counter, defaultdict
from pathlib import Path
L = "homeassistant.list_entities"
out = {}
for h in ("before_r7", "after_r7"):
    o = {"trials_with_a_question": 0, "questions": 0, "questions_per_trial": Counter(), "patterns": defaultdict(list),
         "list_question_alone": defaultdict(list), "crown_ok_for_list_then_phone_only_refused": [],
         "same_tool_and_same_input_asked_again": [], "asked_again_after_a_no_or_no_answer": []}
    for t in ("t1", "t2"):
        for f in sorted((Path(sys.argv[1]) / h / t).glob("*.json")):
            if f.name in ("summary.json", "spend.json"):
                continue
            r = json.loads(f.read_text(encoding="utf-8"))
            ev = r["events"]
            q = [e for e in ev if e["kind"] == "confirm"]
            if not q:
                continue
            asks = [e for e in ev if e["kind"] == "call" and e.get("decision") == "ask"]
            k = f"{t}/{r['id']}"
            o["trials_with_a_question"] += 1
            o["questions"] += len(q)
            o["questions_per_trial"][len(q)] += 1
            tools = [e["tool"] for e in q]
            if len(q) == 1:
                if tools == [L]:
                    o["list_question_alone"]["allowed" if q[0]["answer"] else "not allowed"].append(k)
                continue
            if any(not e["answer"] for e in q[:-1]):
                o["asked_again_after_a_no_or_no_answer"].append(k)
            keys = [json.dumps([e["tool"], e.get("input")], sort_keys=True) for e in asks]
            if len(set(keys)) < len(keys):
                o["same_tool_and_same_input_asked_again"].append(k)
            if tools[0] == L and q[0]["answer"] and not q[-1]["answer"] and q[-1].get("confirm_by") == "phone":
                o["crown_ok_for_list_then_phone_only_refused"].append(k)
            if len(q) == 2 and tools[0] == L:
                p = "leave to list the devices, then the device itself"
            elif len(q) == 3 and tools[1] == L:
                p = "a guessed device, then leave to list, then the right device"
            elif set(tools) == {"memory.forget"}:
                p = "one forget asked twice, with another search word"
            elif len({e.get("turn") for e in q}) == len(q):
                p = "separate requests in separate turns"
            else:
                p = "other"
            o["patterns"][p].append(k)
    out[h] = o
Path(sys.argv[2]).write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
