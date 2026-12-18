"""PROTOCOL.md quotes numbers, tables and example frames. These tests keep it honest against the json files."""
import os
import re

import pytest

import ref_codec as rc

from conftest import ROOT


@pytest.fixture(scope="module")
def doc():
    with open(os.path.join(ROOT, "PROTOCOL.md")) as f:
        return f.read()


def section(doc, number):
    m = re.search(r"^## %d\. .*?(?=^## \d+\. |\Z)" % number, doc, re.S | re.M)
    assert m, "no section %d" % number
    return m.group(0)


def rows(text):
    out = []
    for line in text.splitlines():
        if line.startswith("|") and not re.match(r"^\|[-| ]+\|$", line):
            out.append([c.strip() for c in line.strip().strip("|").split("|")])
    return out


def test_sections_referenced_from_code_exist(doc):
    for heading in ("### 3.5 Receiving, and the order of checks", "### 3.6 Worked examples", "## 4. Types and byte order",
                    "### 7.2 `detail` for OK_CLAMPED", "### 9.3 Limit-table checksum", "### 10.3 EVENT"):
        assert heading in doc, heading
    for n in range(1, 20):
        section(doc, n)


def test_catalogue_table_matches_messages_json(doc, catalogue):
    table = dict((r[1], r) for r in rows(section(doc, 8)) if re.match(r"^0x[0-9A-F]{2}$", r[0]))
    assert set(table) == set(m["name"] for m in catalogue["messages"])
    for m in catalogue["messages"]:
        r = table[m["name"]]
        size = str(m["payload_size_min"]) if m["payload_size_min"] == m["payload_size_max"] else "%d to %d" % (
            m["payload_size_min"], m["payload_size_max"])
        yn = lambda k: "-" if k not in m else ("yes" if m[k] else "no")
        assert r == [m["id_hex"], m["name"], m["direction"].replace("_", " "), size, m.get("response") or "-",
                     yn("needs_link"), yn("retry")], m["name"]


def _lookup(limits, key):
    if "." in key:
        node = limits
        for part in key.split("."):
            node = node[part]
        return node
    for block in ("motion", "link", "reflex", "safety"):
        if key in limits[block]:
            return limits[block][key]
    if key in limits["joints"][0]:
        return limits["joints"][0][key]
    return None


def test_every_quoted_limit_matches_limits_json(doc, limits):
    quoted = re.findall(r"`([A-Za-z_][A-Za-z0-9_.]*)`\s+=\s+(-?\d+(?:\.\d+)?)", doc)
    quoted = [q for q in quoted if q[0] not in ("a", "b", "faults")]   # EVENT arguments and a state-machine input
    assert len(quoted) >= 55
    checked = 0
    for key, text in quoted:
        want = _lookup(limits, key)
        assert want is not None, "PROTOCOL.md quotes `%s`, which is not a key of limits.json" % key
        value = float(text)
        last = key.split(".")[-1]
        if last.endswith("_cdeg") or last.endswith("_cdps"):
            value *= 100
        elif last.endswith("_mg"):
            value *= 1000
        elif last.endswith("_permille"):
            value *= 10
        assert abs(value - want) < 1e-6, "PROTOCOL.md says `%s` = %s, limits.json has %r" % (key, text, want)
        checked += 1
    assert checked == len(quoted)


def test_other_quoted_numbers(doc, limits, vectors, catalogue):
    m = limits["motion"]
    assert "bow 44.0 / 68.4 / 88.2 mm, stern 44.0 / 41.8 / 40.0 mm" in doc
    assert [x / 10.0 for x in m["cliff_trigger_dmm"]] == [44.0, 68.4, 88.2, 44.0, 41.8, 40.0]
    assert "(`poses.body_pitch_cdeg`: 0 / 7.01 / 12.76 deg)" in doc
    assert limits["poses"]["body_pitch_cdeg"] == {"sit": 0, "stand": 701, "tall": 1276}
    assert "sit -10.10 deg, stand 13.50 deg, tall 33.00 deg" in doc
    h = limits["poses"]["hips"]
    assert (h["sit_cdeg"], h["stand_cdeg"], h["tall_cdeg"]) == (-1010, 1350, 3300)
    assert "`thermal_slow_pct` / 100 = 0.5" in doc and m["thermal_slow_pct"] == 50
    assert "(N1, N2 150; H1 300; H2, H3 240; T1 400; hips 60 deg/s)" in doc
    assert [j["speed_cap_dps"] for j in limits["joints"]] == [150, 150, 300, 240, 240, 400, 60, 60]
    assert "N1, N2 50 % of stall; hips 60 %, and 25 % while retracting; H1, H2, H3, T1 600 mA" in doc
    assert "at or above 55 / 62 / 68 C" in doc
    assert "holds %d golden frames" % vectors["counts"]["total"] in doc
    assert "Glide 0x%08X" % rc.limits_crc32(limits, 1) in doc
    assert "0x%08X" % rc.limits_crc32(limits, 0) in doc
    assert rc.limits_crc32(limits, 0) == rc.limits_crc32(limits, 2) == rc.limits_crc32(limits, 255)
    assert doc.count("27182") >= 4 and catalogue["constants"]["default_tcp_port"] == 27182
    fr = catalogue["framing"]
    assert (fr["max_payload"], fr["max_raw_frame"], fr["max_stuffed_frame"], fr["max_wire_frame"]) == (120, 124, 125, 126)
    sizes = dict((r[0], r[1]) for r in rows(section(doc, 3)) if len(r) == 2)
    assert sizes["Largest payload"] == "120" and sizes["Largest frame on the wire, with delimiter"] == "126"
    assert "over 308\nbytes" in doc
    jl = [x for x in catalogue["messages"] if x["name"] == "JOINT_LIMITS"][0]["payload_size_max"]
    ml = [x for x in catalogue["messages"] if x["name"] == "MOTION_LIMITS"][0]["payload_size_max"]
    sf = [x for x in catalogue["messages"] if x["name"] == "SAFETY_LIMITS"][0]["payload_size_max"]
    assert 8 * jl + ml + sf == 308 and jl == 18 and ml == 52 and sf == 112


def test_rev_b_figures_are_quoted(doc, limits, spec):
    """The figures a builder must not miss are written out in the sections where they apply."""
    m, s, r = limits["motion"], limits["safety"], limits["reflex"]
    s8, s11, s13 = section(doc, 8), section(doc, 11), section(doc, 13)
    sl = spec["safety_limits"]
    w = sl["wheels"]
    assert "%d mm/s" % m["wheel_speed_fwd_confirmed_mm_s"] in s8
    assert m["wheel_speed_fwd_confirmed_mm_s"] == round(w["speed_floor_confirmed_m_s"] * 1000)
    assert "%d mm/s" % m["wheel_speed_rev_mm_s"] in s8 and "%d deg/s" % m["yaw_rate_dps"] in s8
    assert "%d ms" % r["worst_case_reflex_sit_ms"] in s11
    assert r["worst_case_reflex_sit_ms"] == sl["brain_heartbeat"]["sit_budget_ms"]["total"]
    assert "two readings %d ms apart" % s["cliff_sample_period_ms"] in s13
    assert "%d ms" % s["cliff_edge_to_brake_ms"] in s13
    assert s["cliff_edge_to_brake_ms"] == sl["cliff"]["worst_case_edge_to_brake_ms"]
    assert "### 8.12 Neck and head envelope" in doc
    assert "1000 * H2 <= 1000 * env_h2_max_base_cdeg - env_h2_per_abs_h1_permille * |H1| - env_h2_per_abs_h3_permille * |H3|" in doc
    s19 = section(doc, 19)
    for i in range(1, 9):
        assert "**I-%d" % i in s19, i
    assert "### 16.1 Behaviour scenarios" in doc and "### 17.1 Identity memory layout" in doc


def test_worked_examples_match_the_vectors(doc, vectors):
    v = dict((x["name"], x) for x in vectors["vectors"])
    def spaced(h):
        return " ".join(h[i:i + 2] for i in range(0, len(h), 2)).upper()
    for name in ("hello_v2_1", "hello_v2_0_old_brain", "lights_off", "ack_ok"):
        assert spaced(v[name]["hex"]) in doc, name
        assert spaced(v[name]["raw_hex"]) in doc, name
    raw = bytes.fromhex(v["hello_v2_1"]["raw_hex"])
    assert "0x%04X" % rc.crc16(raw[:-2]) in doc
    assert "0xA326" in doc and rc.crc16(bytes.fromhex(v["hello_v2_0_old_brain"]["raw_hex"])[:-2]) == 0xA326
    assert "0x91B6" in doc and rc.crc16(bytes.fromhex("191a000000000000")) == 0x91B6
    assert "0x29B1" in doc


def test_code_tables_match_the_catalogue(doc, catalogue):
    E, B = catalogue["enums"], catalogue["bitfields"]
    # result codes, section 7.1
    got = dict((r[1], int(r[0], 16)) for r in rows(section(doc, 7)) if re.match(r"^0x[0-9A-F]{2}$", r[0]))
    assert got == E["result"]
    # fault and inhibit bits, section 14
    s14 = rows(section(doc, 14))
    faults = dict((r[1], int(r[0])) for r in s14 if r[0].isdigit() and len(r) == 5)
    inhibit = dict((r[1], int(r[0])) for r in s14 if r[0].isdigit() and len(r) == 3)
    assert faults == B["faults"] and inhibit == B["inhibit"]
    # states, section 12
    states = dict((r[0], int(r[1])) for r in rows(section(doc, 12)) if len(r) == 4 and r[1].isdigit())
    assert states == E["state"]
    # events, section 10.3
    events = {}
    for r in rows(section(doc, 10)):
        m = re.match(r"^(\d+) ([A-Z_]+)$", r[0])
        if m:
            events[m.group(2)] = int(m.group(1))
    assert events == E["event"]
    # every reason, posture and resource name used in the catalogue is spelled the same in the document
    for name in list(E["reason"]) + list(E["posture"]) + list(B["resource_mask"]):
        if name != "NONE":
            assert re.search(r"\b%s\b" % name, doc), name
    # io bits, section 10.2, and simulated inputs, section 18
    def bit_list(text):
        return dict((n, int(b)) for b, n in re.findall(r"\b(\d+) ([A-Z][A-Z_]+[A-Z])\b", text))
    io_text = section(doc, 10).split("`io` bits:")[1].split("###")[0]
    assert bit_list(io_text) == B["io"]
    sim_text = section(doc, 18).split("`inputs` bits:")[1].split("`cliff_mm[4]`")[0]
    assert bit_list(sim_text) == B["sim_inputs"]
    for k in ("sim_default_depth_floor_mm", "sim_default_battery_mV", "sim_default_battery_pct", "sim_default_servo_temp_C"):
        assert str(catalogue["constants"][k]) in section(doc, 18)


def test_every_message_and_error_code_is_mentioned(doc, catalogue):
    for m in catalogue["messages"]:
        assert doc.count(m["name"]) >= 2, m["name"]
    for code in rc.ERROR_CODES:
        assert code in section(doc, 3), code


def test_product_naming_rules():
    banned = re.compile(r"Claude Code Robot|Claude Robot|Anthropic Robot|Risha by Claude", re.I)
    for name in ("PROTOCOL.md", "README.md", "MESSAGES.md", "SPEC_ISSUES.md", "VERIFICATION.md"):
        path = os.path.join(ROOT, name)
        if os.path.exists(path):
            with open(path) as f:
                assert not banned.search(f.read()), name
