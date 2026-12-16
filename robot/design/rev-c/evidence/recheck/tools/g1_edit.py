import sys, pathlib
sim = pathlib.Path(sys.argv[1])
def sub(fn, old, new, count=1):
    p = sim / fn; t = p.read_text()
    n = t.count(old)
    assert n == count, (fn, old[:60], n)
    p.write_text(t.replace(old, new)); print("edited", fn, repr(old[:50]))
# report_text.py
sub("report_text.py", '''    "if the edge-to-brake time is 60 ms": "Sensitivity row, not the spec's timing: the spec assumes 45 ms from edge to brake and says the caps are re-derived if the bench measures more. It shows how much a slower sensor or spine would cost.",''',
'''    "if the edge-to-brake time is 60 ms": "The longer-delay row: it covers the spec's worst-case edge-to-brake time (an even loop plus the loop jitter the spine's loop rule allows). The shorter-delay row is the even-loop sampling figure; the caps are re-derived if the bench measures more.",''')
sub("report_text.py", '''    delays = ES["edge_to_brake_ms"]
    d0 = delays[0]
''', '''    delays = ES["edge_to_brake_ms"]
    d0 = delays[0]
    # Re-check G1: d0 is the model's even-loop sampling figure (sample x readings + latency + reaction); the spec's worst case adds the
    # loop jitter the spine's loop rule allows and is read from the spec the results were stamped with (make_report refuses stale results).
    import simlib
    wc = simlib.SPEC["safety_limits"]["cliff"].get("worst_case_edge_to_brake_ms", d0)
    cover = [d for d in delays if d >= wc]
    t_cover = ("the %s ms runs cover the spec's %g ms worst case" % (" and ".join("%g" % d for d in cover), wc)) if cover else (
        "no run covers the spec's %g ms worst case" % wc)
''')
sub("report_text.py", '''standing and tall, the spec's %g ms edge-to-brake time, the "
      "closest''', '''standing and tall, %g ms edge-to-brake (the even-loop sampling figure; %s), the "
      "closest''')
sub("report_text.py", '''      % (d0, fw_s["speed_m_s"],''', '''      % (d0, t_cover, fw_s["speed_m_s"],''')
sub("report_text.py", '''      "(the spec's assumed timing, %g ms from edge to brake at worst); the sweeps repeat everything with %s ms. `edge_cone` repeats the "
      "worst cases with a cone-shaped beam. Depth sensor 8 x 4 rays at %g Hz."
      % (P["sample_ms"], P["latency_ms"], P["confirm"], P["reaction_ms"], d0, " and ".join("%g" % d for d in delays), P["depth_hz"]))''',
'''      "(%g ms from edge to brake on an even loop, the sampling figure; the spec's worst case, %g ms, adds the loop jitter the spine's loop "
      "rule allows); the sweeps repeat everything with %s ms, and %s. `edge_cone` repeats the "
      "worst cases with a cone-shaped beam. Depth sensor 8 x 4 rays at %g Hz."
      % (P["sample_ms"], P["latency_ms"], P["confirm"], P["reaction_ms"], d0, wc, " and ".join("%g" % d for d in delays), t_cover, P["depth_hz"]))''')
sub("report_text.py", '''sensor sampling phases, with the spec's timing and "''', '''sensor sampling phases, with the even-loop sampling timing and "''')
# exp_glide.py (text only: docstrings, comments, the method text and the 60 ms rows' reason)
sub("exp_glide.py", '''        # revision B (after audit): the spec's stopping distances use the worst-case edge-to-brake time (45 ms), so the run does too''',
'''        # revision B (after audit): the spec's stopping distances use the worst-case edge-to-brake time (the spec's figure), so the run does too''')
sub("exp_glide.py", '''    three sampling phases, separately for an edge-to-brake time of 45 ms (the spec's assumption) and 60 ms.  The edge''',
'''    three sampling phases, separately for an edge-to-brake time of 45 ms (the even-loop sampling figure) and 60 ms (covers the
    spec's worst case, which adds the loop jitter the spine's loop rule allows).  The edge''')
sub("exp_glide.py", '''"tyre friction and sampling phase at each angle, for each edge-to-brake time (60 ms = the spec's 45 ms plus 15 ms of reaction); "''',
'''"tyre friction and sampling phase at each angle, for each edge-to-brake time (60 ms = the %g ms even-loop sampling figure plus %g ms "
                      "of reaction; it covers the spec's %g ms worst case); " % (_db, 60 - _db, _wc) + "''')
sub("exp_glide.py", '''                                    reason="sensitivity, not the spec's timing (the spec assumes 45 ms and re-derives the caps if the bench measures more); worst at %.2f deg"
                                           % w6["angle_deg"]))''',
'''                                    reason="covers the spec's %g ms worst-case edge-to-brake time (the %g ms rows are the even-loop sampling figure; "
                                           "the caps are re-derived if the bench measures more); worst at %.2f deg" % (_wc, _db, w6["angle_deg"])))''')
sub("exp_glide.py", '''    t0 = time.time()
    out = {}
    for name, v, rev, rule in _sweep_cases():
        for pose in SWEEP_POSES:''', '''    t0 = time.time()
    _P = _cliff_params()
    _db = _P["sample_ms"] * _P["confirm"] + _P["latency_ms"] + _P["reaction_ms"]   # even-loop sampling figure (text only, re-check G1)
    _wc = SL["cliff"].get("worst_case_edge_to_brake_ms", _db)                      # the spec's worst case (text only)
    out = {}
    for name, v, rev, rule in _sweep_cases():
        for pose in SWEEP_POSES:''')
