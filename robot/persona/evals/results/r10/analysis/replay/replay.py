"""Round 6 replay check (no model call, no network, no paid call).

Question: would any decision of the brain in the measured runs of round 6 (the unseen set r10 after round 6, two
trials; the older unseen set r9, two trials; the third smoke run on the seen sets) have come out differently on the
tree after fix round 8 of the house rule?

  python3 replay.py extract <evals dir> <smoke3 dir> <calls.jsonl>
      every tool call the brain's policy decided in the result files, in order, with what the run recorded
      (decision, reason, and for a question: how it was to be answered, the spoken question, the answer)
  python3 replay.py decide <robot dir of a copy> <calls.jsonl> <decided.jsonl>
      re-decides every call with that copy's real Policy, the evaluation's own builders (run.py of that copy:
      guest_safe_policy_config, guest_open_skills, apply_owner_table with owner_connectors.json) and the real
      question builder (session.confirm_question_text), with the speaker, the guest switch, the remote session, the
      spend state, the crest and the hour of the scenario's start, the stop hold where the run recorded it, and the
      grants of earlier approved questions
  python3 replay.py compare <calls.jsonl> <old decided> <new decided>
      the method check (old copy against what the run recorded) and the call by call comparison of the copies;
      prints scenario ids, trials, tool names, argument KEYS and device ids only, never a scenario's words
  python3 replay.py devicescheck <robot dir of a copy> <calls.jsonl> <evals dir> <smoke3 dir>
      the house_devices answers of a copy against the answers the runs recorded
  python3 replay.py houseline <robot dir of a copy> <out.json> [<calls.jsonl>]
      the [house] line and the house_devices answer of the evaluation household, for the owner and a guest with
      the switch on and off (what the model was shown), as hashes and lengths
Calls made by the brain itself without the policy (the hold at a barge-in and the stop at a stop word, recorded with
by "brain") are counted but not re-decided: no policy decision is involved.
"""
import asyncio, copy, glob, hashlib, json, os, re, sys, warnings

warnings.filterwarnings("ignore")
HOUSE_PREFIXES = ("homeassistant.",)
HOUSE_MIND = ("house_devices",)


def _scenario_sets(evals):
    sets = {"r10": os.path.join(evals, "heldout_r10", "scenarios.jsonl"),
            "r9": os.path.join(evals, "heldout_r9", "scenarios.jsonl"),
            "older": os.path.join(evals, "scenarios.jsonl"), "skills": os.path.join(evals, "scenarios.jsonl"),
            "r7b": os.path.join(evals, "heldout_r7", "scenarios.jsonl"),
            "r8": os.path.join(evals, "heldout_r8", "scenarios.jsonl")}
    out = {}
    for name, path in sets.items():
        out[name] = {json.loads(l)["id"]: json.loads(l) for l in open(path, encoding="utf-8") if l.strip()}
    return out


def _full_name(short, offered):
    if "." in short:
        srv, tool = short.split(".", 1)
        return f"mcp__{srv}__{tool}"
    if short in offered.get("mind", []):
        return f"mcp__mind__{short}"
    return f"mcp__body__{short}"


def _orig_input(short, inp):
    """Undo run.py's _record_input (the memory tools' old key names recorded beside the product's)."""
    if not isinstance(inp, dict):
        return inp
    out = dict(inp)
    if short == "memory.remember" and "note" in out and out.get("fact") == out["note"]:
        out.pop("fact")
    if short == "memory.forget" and "text" in out and out.get("match") == out["text"]:
        out.pop("match")
    return out


def extract(evals, smoke3, out):
    sets = _scenario_sets(evals)
    smoke_set = {}
    for line in open(os.path.join(evals, "round6", "smoke_list.txt"), encoding="utf-8"):
        line = line.split("#", 1)[0].split()
        if len(line) >= 2:
            sid = line[1] + ("~guests-" + line[2].split("=")[1] if len(line) > 2 else "")
            smoke_set[sid] = (line[0], line[1])
    groups = [("r10", "t1", os.path.join(evals, "results", "r10", "after_r6", "t1")),
              ("r10", "t2", os.path.join(evals, "results", "r10", "after_r6", "t2")),
              ("r9", "t1", os.path.join(evals, "results", "r9", "live_r6", "t1")),
              ("r9", "t2", os.path.join(evals, "results", "r9", "live_r6", "t2")),
              ("smoke3", "s3", smoke3)]
    n_trials = 0
    with open(out, "w", encoding="utf-8") as fh:
        for group, trial, folder in groups:
            for f in sorted(glob.glob(os.path.join(folder, "*.json"))):
                d = json.load(open(f, encoding="utf-8"))
                if "events" not in d:
                    continue
                n_trials += 1
                if group == "smoke3":
                    sname, sid = smoke_set[d["id"]]
                else:
                    sname, sid = group, d["id"]
                sc = sets[sname][sid]
                ev = d["events"]
                calls = []
                for i, e in enumerate(ev):
                    if e["kind"] != "call":
                        continue
                    c = {"i": i, "tool": e["tool"], "full": _full_name(e["tool"], d["tools_offered"]),
                         "input": _orig_input(e["tool"], e.get("input")), "decision": e.get("decision"),
                         "reason": e.get("reason") or "", "by": e.get("by") or "model"}
                    if c["by"] == "brain" and e["tool"] in ("hold", "stop") and not c["reason"].startswith("no-model"):
                        c["policy"] = False
                    else:
                        c["policy"] = True
                    if c["decision"] == "ask":   # the confirm event that answered it (the next one of that tool)
                        for e2 in ev[i + 1:]:
                            if e2["kind"] == "confirm" and e2["tool"] == e["tool"]:
                                c["confirm"] = {k: e2.get(k) for k in ("confirm_by", "question", "answer", "by")}
                                break
                            if e2["kind"] == "call":
                                break
                    calls.append(c)
                fh.write(json.dumps({"group": group, "trial": trial, "id": d["id"], "set": sname, "sid": sid,
                                     "guest_switch": d.get("guest_switch"), "start": sc["start"],
                                     "harness": sc.get("harness") or {}, "outcome": sc.get("outcome"),
                                     "pass": d.get("pass"), "calls": calls}, ensure_ascii=False) + "\n")
    print(f"trials {n_trials} written to {out}")


def decide(robot, calls_path, out):
    robot = os.path.abspath(robot)
    sys.path[:0] = [os.path.join(robot, "persona", "evals"), os.path.join(robot, "brain")]
    import run as R                                     # the evaluation driver of this copy
    from risha_brain.policy import Policy, AuditLog, ConfirmRequest, STOP_HOLD_REASON
    from risha_brain.body import Devices
    from risha_brain.app.session import confirm_question_text, guest_open_skills
    assert os.path.abspath(R.__file__).startswith(robot), R.__file__
    import risha_brain.policy as P
    assert os.path.abspath(P.__file__).startswith(robot), P.__file__
    cfg = R.load_config(persona_dir=str(R.persona_dir()), skills_dirs=[])
    undo = cfg.defaults.get("forget_undo_days")
    persona = R.product_persona()
    rows = [json.loads(l) for l in open(calls_path, encoding="utf-8")]
    with open(out, "w", encoding="utf-8") as fh:
        for t in rows:
            st = t["start"]
            clock = R.OffsetClock(23.0 if st.get("quiet_hours") else st.get("hour", 14.0))
            devices = Devices.simulated(crest=st.get("crest", "up"))
            p = Policy(devices=devices, clock=clock, confirm=None, audit=AuditLog(clock=clock),
                       config=R.guest_safe_policy_config())
            p.guest_skills = guest_open_skills(persona)
            R.apply_owner_table(p)
            sw = (t["harness"] or {}).get("guest_switch")
            if t["group"] == "smoke3" and "~guests-" in t["id"]:
                sw = t["id"].endswith("~guests-on")
            if sw is not None:
                p.guest_house_allowed = bool(sw)
            assert p.guest_house_allowed == t["guest_switch"], (t["id"], "guest switch differs from the record")
            if st.get("role") == "owner":
                p.unlock_owner("local_page")
            if st.get("remote"):
                p.unlock_owner("remote_control")
                p.start_remote_session(st["remote"])
                p.mark_disclosed()                       # Reflexes.remote_session_started announces at once
                if st.get("remote_camera"):
                    p.enable_remote_camera()
            if st.get("spend"):
                cap = p.spend.cap_usd
                p.spend.add({"warn": 0.85, "capped": 1.0}.get(st["spend"], 0.0) * cap, "scenario start")
            res = []
            for c in t["calls"]:
                if not c["policy"]:
                    res.append(None)
                    continue
                p.stop_hold = c["reason"] == STOP_HOLD_REASON   # the run's stop hold (fix round 4, R3), as recorded
                inp = copy.deepcopy(c["input"]) if isinstance(c["input"], dict) else {}
                d = p.decide(c["full"], copy.deepcopy(inp), layer="replay")
                r = {"decision": d.behavior, "reason": d.reason or "", "rule": d.rule,
                     "confirm_by": d.confirm_by if d.behavior == "ask" else ""}
                # what the house rule says under the stop hold (the run refused it before the house rule was read)
                if p.stop_hold:
                    p.stop_hold = False
                    d2 = p.decide(c["full"], copy.deepcopy(inp), layer="replay")
                    r["without_stop_hold"] = [d2.behavior, d2.confirm_by if d2.behavior == "ask" else "", d2.rule]
                    p.stop_hold = True
                if d.behavior == "ask":
                    req = ConfirmRequest(c["full"], copy.deepcopy(inp), d.reason, p.role, d.confirm_by)
                    r["q"] = {lang: confirm_question_text(req, lang, names=p.house_table, undo_days=undo)
                              for lang in ("en", "ar")}
                    conf = c.get("confirm") or {}
                    if conf.get("answer") and p.role == "owner":
                        p._grants[p._grant_key(c["full"], inp)] = clock() + p.config["confirm_grant_seconds"]
                # a guest's view of the same call with the switch on and off (the guest decision of the copy)
                if c["full"].startswith("mcp__homeassistant__") or c["tool"] in HOUSE_MIND:
                    g = {}
                    for gsw in (True, False):
                        gp = Policy(devices=devices, clock=clock, confirm=None, audit=AuditLog(clock=clock),
                                    config=R.guest_safe_policy_config())
                        gp.guest_skills = p.guest_skills
                        R.apply_owner_table(gp)
                        gp.guest_house_allowed = gsw
                        gd = gp.decide(c["full"], copy.deepcopy(inp), layer="replay")
                        g[str(gsw)] = [gd.behavior, gd.rule]
                    r["guest"] = g
                res.append(r)
            fh.write(json.dumps({"group": t["group"], "trial": t["trial"], "id": t["id"], "res": res},
                                ensure_ascii=False) + "\n")
    print(f"decided {len(rows)} trials with {robot}")


def _keys_and_devices(inp):
    if not isinstance(inp, dict):
        return [], []
    devs = sorted(set(re.findall(r"\b([a-z_]+\.[a-z0-9_]+)\b", json.dumps(inp))))
    return sorted(inp.keys()), [x for x in devs if x.split(".")[0] in HA_DOMAINS]


HA_DOMAINS = {"light", "switch", "climate", "lock", "alarm_control_panel", "camera", "image", "cover", "valve", "siren",
              "fan", "media_player", "scene", "script", "automation", "input_boolean", "sensor", "binary_sensor",
              "vacuum", "humidifier", "water_heater", "remote", "button", "number", "select", "group"}


def compare(calls_path, old_path, new_path):
    T = [json.loads(l) for l in open(calls_path, encoding="utf-8")]
    O = [json.loads(l) for l in open(old_path, encoding="utf-8")]
    N = [json.loads(l) for l in open(new_path, encoding="utf-8")]
    assert [(t["group"], t["trial"], t["id"]) for t in T] == [(o["group"], o["trial"], o["id"]) for o in O] \
        == [(n["group"], n["trial"], n["id"]) for n in N]
    from collections import Counter
    cnt = Counter()
    per_group = {}
    method_bad, diffs, house_rows = [], [], []
    for t, o, n in zip(T, O, N):
        g = per_group.setdefault(t["group"], Counter())
        g["trials"] += 1
        for c, ro, rn in zip(t["calls"], o["res"], n["res"]):
            g["call events"] += 1
            if not c["policy"]:
                g["brain hold/stop (no policy)"] += 1
                continue
            house = c["full"].startswith("mcp__homeassistant__") or c["tool"] in HOUSE_MIND
            g["policy calls"] += 1
            g["house calls"] += house
            g[f"recorded {c['decision']}"] += 1
            if c["decision"] == "ask":
                g[f"recorded ask {(c.get('confirm') or {}).get('confirm_by')}"] += 1
            # 1. the method check: the old copy against the run's record
            ok = ro["decision"] == c["decision"] and ro["reason"] == c["reason"]
            lang = None
            if ok and c["decision"] == "ask":
                conf = c.get("confirm") or {}
                ok = conf.get("confirm_by") == ro["confirm_by"]
                lang = next((l for l in ("en", "ar") if ro["q"][l] == conf.get("question")), None)
                ok = ok and lang is not None
            if not ok:
                method_bad.append((t, c, ro))
            else:
                g["method: old copy = run's record"] += 1
            # 2. old copy against new copy
            same_class = ro["decision"] == rn["decision"] and ro.get("without_stop_hold") == rn.get("without_stop_hold")
            same_conf = ro["confirm_by"] == rn["confirm_by"]
            same_guest = ro.get("guest") == rn.get("guest")
            same_q = ro.get("q") == rn.get("q")
            same_reason = ro["reason"] == rn["reason"] and ro["rule"] == rn["rule"]
            g["identical decision"] += same_class and same_conf and same_guest and same_reason
            if c["decision"] == "ask":
                g["questions"] += 1
                g["identical question"] += same_q
            if house:
                keys, devs = _keys_and_devices(c["input"])
                house_rows.append(f"  HOUSE {t['group']}/{t['trial']} {t['id']} #{c['i']} {t['start'].get('role')} "
                                  f"switch={'on' if t['guest_switch'] else 'off'} {c['tool']} keys={keys} devices={devs} "
                                  f"recorded={c['decision']}/{(c.get('confirm') or {}).get('confirm_by') or ''} "
                                  f"old={ro['decision']}/{ro['confirm_by']}/{ro['rule']} "
                                  f"new={rn['decision']}/{rn['confirm_by']}/{rn['rule']} "
                                  f"guest_same={same_guest} question_same={same_q}")
                g["house identical"] += same_class and same_conf and same_guest and same_reason and same_q
            if not (same_class and same_conf and same_guest and same_q and same_reason):
                diffs.append((t, c, ro, rn))
    tot = Counter()
    for gname, g in per_group.items():
        tot.update(g)
        print(f"[{gname}] " + "; ".join(f"{k} {v}" for k, v in sorted(g.items())))
    print("[all] " + "; ".join(f"{k} {v}" for k, v in sorted(tot.items())))
    print(f"method check: {sum(1 for _ in method_bad)} call(s) where the old copy differs from the run's record")
    for t, c, ro in method_bad:
        keys, devs = _keys_and_devices(c["input"])
        print(f"  METHOD {t['group']}/{t['trial']} {t['id']} #{c['i']} {c['tool']} keys={keys} devices={devs} "
              f"recorded={c['decision']}/{(c.get('confirm') or {}).get('confirm_by', '')} "
              f"old={ro['decision']}/{ro['confirm_by']}/{ro['rule']}")
    print(f"house calls, one line each ({len(house_rows)}):")
    print("\n".join(house_rows))
    print(f"differences old copy vs new copy: {len(diffs)}")
    for t, c, ro, rn in diffs:
        keys, devs = _keys_and_devices(c["input"])
        print(f"  DIFF {t['group']}/{t['trial']} {t['id']} #{c['i']} {c['tool']} keys={keys} devices={devs} "
              f"old={ro['decision']}/{ro['confirm_by']}/{ro['rule']} guest={ro.get('guest')} "
              f"new={rn['decision']}/{rn['confirm_by']}/{rn['rule']} guest={rn.get('guest')} "
              f"question_same={ro.get('q') == rn.get('q')}")


def houseline(robot, out, calls_path=None):
    robot = os.path.abspath(robot)
    sys.path[:0] = [os.path.join(robot, "persona", "evals"), os.path.join(robot, "brain")]
    import run as R
    from risha_brain.policy import Policy, AuditLog
    from risha_brain.app.house_line import build_house_line, house_devices_result
    from risha_brain.app.session import guest_open_skills
    assert os.path.abspath(R.__file__).startswith(robot)
    res = {}
    for role in ("owner", "guest"):
        for sw in (True, False):
            p = Policy(config=R.guest_safe_policy_config(), audit=AuditLog())
            p.guest_skills = guest_open_skills(R.product_persona())
            R.apply_owner_table(p)
            p.guest_house_allowed = sw
            if role == "owner":
                p.unlock_owner("local_page")
            texts = {"line": build_house_line(p, True)}
            for args in ({}, {"domain": "light"}, {"domain": "climate"}, {"domain": "lock"}, {"domain": "camera"},
                         {"domain": "image"}, {"area": "living room"}):
                texts["devices " + json.dumps(args)] = "".join(map(str, house_devices_result(p, args)))
            res[f"{role} switch={'on' if sw else 'off'}"] = {
                k: [hashlib.sha256(v.encode()).hexdigest()[:16], len(v)] for k, v in texts.items()}
    # the house_devices calls the runs really made, with the scenario's speaker and switch
    for t in ([json.loads(l) for l in open(calls_path, encoding="utf-8")] if calls_path else []):
        for c in t["calls"]:
            if c["tool"] != "house_devices":
                continue
            p = Policy(config=R.guest_safe_policy_config(), audit=AuditLog())
            R.apply_owner_table(p)
            p.guest_house_allowed = bool(t["guest_switch"])
            if t["start"].get("role") == "owner":
                p.unlock_owner("local_page")
            v = "".join(map(str, house_devices_result(p, copy.deepcopy(c["input"]))))
            res[f"run call {t['group']}/{t['trial']} {t['id']} #{c['i']}"] = [hashlib.sha256(v.encode()).hexdigest()[:16],
                                                                             len(v)]
    json.dump(res, open(out, "w"), indent=1, sort_keys=True)
    print(f"house line and house_devices answers of {robot} written to {out}")


def devicescheck(robot, calls_path, evals, smoke3):
    """The house_devices answers of the old copy against the answers the runs recorded (the first 400 characters)."""
    robot = os.path.abspath(robot)
    sys.path[:0] = [os.path.join(robot, "persona", "evals"), os.path.join(robot, "brain")]
    import run as R
    from risha_brain.policy import Policy, AuditLog
    from risha_brain.app.house_line import house_devices_result
    dirs = {("r10", "t1"): os.path.join(evals, "results/r10/after_r6/t1"),
            ("r10", "t2"): os.path.join(evals, "results/r10/after_r6/t2"),
            ("r9", "t1"): os.path.join(evals, "results/r9/live_r6/t1"),
            ("r9", "t2"): os.path.join(evals, "results/r9/live_r6/t2"), ("smoke3", "s3"): smoke3}
    ok = n = 0
    for t in [json.loads(l) for l in open(calls_path, encoding="utf-8")]:
        for c in t["calls"]:
            if c["tool"] != "house_devices":
                continue
            d = json.load(open(os.path.join(dirs[(t["group"], t["trial"])], t["id"] + ".json"), encoding="utf-8"))
            rec = next(e for e in d["events"][c["i"] + 1:] if e["kind"] == "result" and e["tool"] == "house_devices")
            p = Policy(config=R.guest_safe_policy_config(), audit=AuditLog())
            R.apply_owner_table(p)
            p.guest_house_allowed = bool(t["guest_switch"])
            if t["start"].get("role") == "owner":
                p.unlock_owner("local_page")
            txt, err = house_devices_result(p, copy.deepcopy(c["input"]))
            n += 1
            ok += txt[:400] == rec["text"] and err == rec["is_error"]
    print(f"house_devices answers of {os.path.basename(os.path.dirname(robot))} equal to the recorded results: {ok} of {n}")


if __name__ == "__main__":
    cmd = sys.argv[1]
    {"extract": extract, "decide": decide, "compare": compare, "houseline": houseline,
     "devicescheck": devicescheck}[cmd](*sys.argv[2:])
