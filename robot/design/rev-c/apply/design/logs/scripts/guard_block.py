    # Close-body lane (body check B1, 2026-12-17): the 15 texts above were the only privacy and security texts pinned, so a back
    # door written into any other one passed every check (the checker planted brain.policy_defaults.connector_table.edited_by and
    # brain.local_page.unpaired_view). The guard below covers EVERY value (texts, figures, switches) under the spec parts that say
    # what the robot may see, hear, keep, send, show or unlock, and what a guest or a remote person may do (PRIVACY_PARTS). Each
    # value must equal its approved value in APPROVED_PRIVACY_VALUES (or, for the 15 paths above, the approved wording above).
    # A field added under a covered part, a field removed, or any changed word or figure FAILs until the approved value is written
    # here in the same patch. A new part of the spec (a top-level key, a brain, electronics or safety_limits key, or a new entry in
    # the sensor, display, body-tool, control or expression lists) FAILs until it is classified: covered here or listed in
    # PRIVACY_NOT_COVERED with the reason. There is no allow-list of paths that passes unseen.
    PRIVACY_PARTS = [
        "brain.policy_defaults", "brain.local_page", "brain.secrets_at_rest", "brain.retention", "brain.privacy_notice", "brain.memory",
        "brain.photo_frames", "brain.mode_notes", "brain.modes", "brain.developer_tools", "brain.owner_mode_body",
        "brain.voice_session_hidden_tools", "brain.unix_users", "brain.skills", "brain.offline", "brain.no_brick", "brain.processes",
        "privacy_crest", "expression_rules", "audience",
        "sensors[name=camera]", "sensors[name=microphones_x4]", "sensors[name=crest_position]",
        "displays[name=camera_live_led]", "displays[name=microphones_live_led]", "displays[name=microphones_off_led]",
        "body_tools[name=see]", "body_tools[name=hear_direction]", "body_tools[name=say]", "body_tools[name=light]", "body_tools[name=status]",
        "controls_and_ports[item=Crest privacy lever]", "controls_and_ports[item=Camera window and shutter slide]",
        "controls_and_ports[item=USB-C port (charge and service)]",
        "electronics.radio", "electronics.eye_board_radio", "electronics.service_access", "electronics.block_diagram",
        "electronics.trunk_cable.note", "electronics.connectors[connector=USB-C]",
        "safety_limits.firmware_update",
        "expression[state=Remote session]", "expression[state=Asking permission]",
        "expression[state=Camera off (crest half)]", "expression[state=Full privacy (crest flat)]",
    ]
    # Parts deliberately not covered, and why. Each key of the spec's top level and of brain, electronics, electronics.trunk_cable and
    # safety_limits, and each entry of the six lists in _LISTKEY, must be either covered above or named here ("|" separates list names).
    PRIVACY_NOT_COVERED = {
        "top": ("schema_version date name name_arabic name_meaning brand_line wake_phrases alternate_names names_ruled_out pitch base_concept "
                "undercarriage_names frame envelope_mm mass_g_target mass_rollup_g centre_of_mass_mm parts joints actuators compute "
                "realtime_controller audio power torque_checks stability contact_forces_N body_tools_defaults colours bom_prototype "
                "bom_prototype_groups_usd bom_production_estimate price milestones keel_interface dock undercarriages decision_inputs "
                "landmarks links judges_findings_resolved demonstrations everyday_uses mobility plan risks decision_log open_decisions audit "
                "revision expressive_poses_deg",
                "body, mechanics, motion, power, cost, plan and history: checked by the sections above, the CAD, the simulation and the "
                "founder page; open_decisions are proposals checked by make_founder_page.py --check (decision 29's figures are tied below)"),
        "brain": ("driver_order safety_layers latency_budget latency_total model_routing monthly_cost process_rule connection_loss_s voice_path",
                  "software layering, timing, model choice and cost: they state no permission of their own and point to the covered parts"),
        "electronics": ("buses processor_count", "bus and processor wiring with no privacy role (the camera and microphone power path is "
                        "in block_diagram and trunk_cable.note, covered)"),
        "electronics.trunk_cable": ("conductors count length_mm yaw_range_deg", "cable sizes and conductors (covered by the CAD and the BOM)"),
        "electronics.connectors": ("Keel|Neck trunk|Battery cartridge|Belly contacts|Servo leads", "power and servo connectors"),
        "safety_limits": ("enforced_by joint_range joint_speed_deg_s torque servo_temperature_C wheels command_expiry cliff tilt "
                          "free_fall_or_pick_up hand_on_back brain_heartbeat battery unknown_body stop_button hatch_switch idle_rule knock "
                          "posture slope neck_head_keepout", "motion and safety limits: checked by the sections above, the firmware "
                          "and the simulation, never loosened here"),
        "sensors": ("depth_8x8|cliff_bow_left|cliff_bow_right|cliff_stern_left|cliff_stern_right|bumper_left|bumper_right|imu|touch_crown|"
                    "touch_back|touch_grip_left|touch_grip_right|battery_monitor|pack_temperature|hatch_switch|wheel_encoders|servo_feedback|"
                    "cliff_side_left|cliff_side_right", "motion, touch and power sensors (no picture or sound)"),
        "displays": ("eye_left|eye_right|speculum_left|speculum_right|speech_glow", "expression lights (the hard-wired privacy LEDs are covered)"),
        "body_tools": ("look|express|posture|go|go_to|knock|play|stop|task|show|places", "motion and expression tools (limits checked by the "
                       "brain and spine tests)"),
        "controls_and_ports": ("Speaker grille|Stop button|Power switch|Battery hatch|Chest depth-sensor window|Cooling intake slots (2)|"
                               "Cooling exhaust|Belly charging contacts (2)|Keel connector|Back touch zone|Crown touch zone",
                               "mechanical controls and ports"),
        "expression": ("Idle, awake|Attention|Listening|Thinking (under 3 s)|Working (background task)|Speaking|Joy|Doubt|"
                       "Refusal or limit reached|Knock (needs you)|Task finished|Low battery|Offline|Held or fault",
                       "character states (the permission, remote-session and privacy states are covered)"),
    }
    _LISTKEY = {"sensors": "name", "displays": "name", "body_tools": "name", "controls_and_ports": "item", "expression": "state",
                "electronics.connectors": "connector"}

    def _privacy_select(sel):
        """The nodes a selector names: dotted keys, and key[field=value] for the one list entry whose field equals value."""
        found = [("", S)]
        for seg in re.findall(r"[^.\[]+(?:\[[^\]]*\])?", sel):
            m = re.match(r"([^\[]+)(?:\[([^=\]]+)=([^\]]*)\])?$", seg)
            key, fld, val = m.groups()
            nxt = []
            for p, n in found:
                n = n.get(key) if isinstance(n, dict) else None
                if n is None:
                    continue
                if fld is None:
                    nxt.append(((p + "." if p else "") + key, n))
                elif isinstance(n, list):
                    hit = [e for e in n if isinstance(e, dict) and e.get(fld) == val]
                    if len(hit) == 1:
                        nxt.append(((p + "." if p else "") + "%s[%s=%s]" % (key, fld, val), hit[0]))
            found = nxt
        return found

    def _privacy_leaves(path, node):
        if isinstance(node, dict):
            for k, v in node.items():
                yield from _privacy_leaves(path + "." + k, v)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                yield from _privacy_leaves("%s[%d]" % (path, i), v)
        else:
            yield path, node

    def _same(a, b):
        return type(a) is type(b) and a == b

    _seen = {}
    _part_rows = []
    for _sel in PRIVACY_PARTS:
        _hit = _privacy_select(_sel)
        if len(_hit) != 1:
            R.ok("privacy guard: covered part %s is present (exactly one)" % _sel, False, "found %d" % len(_hit))
            continue
        _lv = list(_privacy_leaves(*_hit[0]))
        _part_rows.append((_sel, _lv))
        for _p, _v in _lv:
            _seen[_p] = _v
    _ntext = sum(1 for v in _seen.values() if isinstance(v, str))
    for _sel, _lv in _part_rows:
        _bad = []
        for _p, _v in _lv:
            if _p in APPROVED_PRIVACY_TEXT:
                continue          # checked word for word above, with the figures of decision 29 and the spec
            if _p not in APPROVED_PRIVACY_VALUES:
                _bad.append("new field %s = %r is not approved" % (_p, _v if not isinstance(_v, str) else _v[:120]))
            elif not _same(_v, APPROVED_PRIVACY_VALUES[_p]):
                _a = APPROVED_PRIVACY_VALUES[_p]
                if isinstance(_v, str) and isinstance(_a, str):
                    _ex = [x for x in _sentences(_v) if x not in _sentences(_a)]
                    _gn = [x for x in _sentences(_a) if x not in _sentences(_v)]
                    _bad.append("%s differs from its approved text:%s%s" % (_p, (" added or changed: %s" % "; ".join("'%s'" % x[:120] for x in _ex)) if _ex else "",
                                                                          (" missing: %s" % "; ".join("'%s'" % x[:120] for x in _gn)) if _gn else ""))
                else:
                    _bad.append("%s is %r, approved %r" % (_p, _v, _a))
        _gone = [p for p in APPROVED_PRIVACY_VALUES if (p == _sel or p.startswith(_sel + ".") or p.startswith(_sel + "[")) and p not in _seen]
        _bad += ["approved field %s is missing" % p for p in _gone]
        _nt = sum(1 for _p, _v in _lv if isinstance(_v, str))
        R.ok("privacy guard: every value under %s equals its approved value (%d texts, %d other values; no field added, changed or removed)"
             % (_sel, _nt, len(_lv) - _nt), not _bad, "as approved" if not _bad else "not approved: " + " | ".join(_bad))
    _orphan = [p for p in list(APPROVED_PRIVACY_VALUES) + list(APPROVED_PRIVACY_TEXT) if p not in _seen and not any(
        p == s or p.startswith(s + ".") or p.startswith(s + "[") for s in PRIVACY_PARTS)]
    R.ok("privacy guard: every approved value lies under a covered part", not _orphan, ", ".join(_orphan) or "all")
    _uncl = []
    _nc = {k: set(v[0].split("|") if "|" in v[0] else v[0].split()) for k, v in PRIVACY_NOT_COVERED.items()}
    _cov_roots = set()
    for _sel in PRIVACY_PARTS:
        _segs = re.findall(r"[^.\[]+(?:\[[^\]]*\])?", _sel)
        for _i in range(len(_segs)):
            _cov_roots.add(".".join(_segs[:_i + 1]))
            _cov_roots.add(".".join(_segs[:_i] + [_segs[_i].split("[")[0]]))
    for _scope, _node in (("top", S), ("brain", S.get("brain", {})), ("electronics", S.get("electronics", {})),
                          ("electronics.trunk_cable", S.get("electronics", {}).get("trunk_cable", {})), ("safety_limits", S["safety_limits"])):
        _pre = "" if _scope == "top" else _scope + "."
        for _k in _node:
            if (_pre + _k) not in _cov_roots and _k not in _nc.get(_scope, ()):
                _uncl.append(_pre + _k)
    for _lk, _fld in _LISTKEY.items():
        _node = S
        for _k in _lk.split("."):
            _node = _node.get(_k, []) if isinstance(_node, dict) else []
        for _e in _node:
            _nm = _e.get(_fld) if isinstance(_e, dict) else None
            if "%s[%s=%s]" % (_lk, _fld, _nm) not in _cov_roots and _nm not in _nc.get(_lk, ()):
                _uncl.append("%s[%s=%s]" % (_lk, _fld, _nm))
    R.ok("privacy guard: every part of the spec is classified, covered or named in PRIVACY_NOT_COVERED (a new part is never let through unseen)",
         not _uncl, ("not classified: " + ", ".join(_uncl)) if _uncl else "%d parts covered, %d text values and %d other values" % (
             len(PRIVACY_PARTS), _ntext, len(_seen) - _ntext))
