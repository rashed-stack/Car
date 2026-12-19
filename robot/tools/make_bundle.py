#!/usr/bin/env python3
"""Hand-over bundle for a workshop (round 7, decision 25).  Standard library only; deterministic.

    python3 tools/make_bundle.py --pages                    # (re)write the generated pages in docs/handover/
    python3 tools/make_bundle.py --out DIR [--chip-image D] # collect DIR/Risha-handover/ and DIR/Risha-handover.zip
    python3 tools/make_bundle.py --check --out DIR          # verify an existing bundle (exit 0 = good)

The bundle is collected OUTSIDE the repository and is never committed.  Every file is copied from the working tree
(the list below), plus the chip image built separately (--chip-image: a folder holding risha_spine.uf2, .elf and .bin,
built as firmware/README.md "Build (RP2350, not tested on hardware)" says).  MANIFEST.sha256 holds the sha256 of every
file in the bundle; SOURCES.txt says where each came from.  Two runs on the same tree give the same manifest and the
same zip bytes (fixed file times in the zip, sorted order, no clock or path in any generated text).

--check verifies: every file of MANIFEST.sha256 is present with its hash and nothing else is in the folder; every file
taken from the repository still equals the repository's file; spec.json and limits.json carry the official sha256;
the generated pages in docs/handover/ are what this script makes now; the part STEP and STL names equal
cad/out/parts.json; the zip beside the folder (if there) holds exactly the same files and bytes.  The chip image is
compared with the round 6 record and the result is printed (a difference is reported, not a failure: the record is
the one the workshop should compare against).  --check also scans every file, text and binary, for folder paths of
the computers this bundle was made on (a home folder other than the robot's own users, a session or scratch folder):
one hit is a failure.

Fix round (2026-12-19, check CHECK-BODY-7.md): the chip image folder must be its CMake build folder (its CMakeCache.txt
must show the plain product image: RISHA_DEV_BUILD OFF, RISHA_STOP_SENSE_NC ON, Release, pico2), and the options are
written into CHIP-IMAGE.md; the .elf is copied with its debug data removed (arm-none-eabi-objcopy --strip-debug: the
debug data holds the build folder's paths; the symbols stay); firmware and CAD progress notes are left out; the CAD
and drawings sources are bundled in 11-source/robot/ in the repository's own layout; text files copied from the
repository have the repository's own folder prefix shortened (recorded in SOURCES.txt, re-checked by --check).

Nothing here has been built or measured on hardware; the pages say so.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import zipfile

ROBOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(ROBOT)
NAME = "Risha-handover"
HANDOVER = os.path.join(ROBOT, "docs", "handover")

# The official revision C files (design/rev-c/ADOPTION.md; round 7 does not change them).
SPEC_SHA256 = "7c9fa276442d314586af05a4d58c400a8ea370070bc9c825b1998711a2ce1059"
LIMITS_SHA256 = "9dc2e59be23aac36ebc850c6a0a868ef521a249f0a4d6f6401bdf9e4fffc2204"
# Round 6's chip image (design/rev-c/round6/ROUND-6-OPEN.md row 17; firmware/VERIFICATION.md section C.5).
CHIP_RECORD = {
    "risha_spine.uf2": ("8f9707a0a6a2ee1a907f78ff80ad2ee64cc6c176208a798b2afd82251b92f122", 227840),
    "risha_spine.elf": ("2f31772be2f2bb175e0fa9ce65e77aeccc894066847a5cbfee06135bcb6c2d26", 1739932),
    "risha_spine.bin": ("ff2eff2e369b63b5b2b7d71a850df0130dc04d8058c34f48e2e4198ec705f0ac", 113548),
}
# The pico-sdk writes the build day (C __DATE__) into the image's binary info; round 6 built on this day.
CHIP_RECORD_DATE = b"Dec 18 2026"
ZIP_TIME = (2026, 1, 1, 0, 0, 0)

# bundle path -> repository path (relative to robot/).  Directories are expanded below.
FILES = [
    ("START-HERE.md", "docs/handover/START-HERE.md"),
    ("1-spec/spec.json", "design/spec.json"),
    ("1-spec/MASTER_SPEC.md", "design/rev-c/MASTER_SPEC.md"),
    ("1-spec/FOUNDER_DECISIONS.md", "docs/FOUNDER_DECISIONS.md"),
    ("1-spec/STATUS.md", "docs/STATUS.md"),
    ("2-model/parts.json", "cad/out/parts.json"),
    ("2-model/assembly/risha_glide_sit.step", "cad/out/risha_glide_sit.step"),
    ("2-model/assembly/risha_glide_stand_tall.step", "cad/out/risha_glide_stand_tall.step"),
    ("2-model/assembly/risha_wade_ready.step", "cad/out/risha_wade_ready.step"),
    ("2-model/assembly/risha_glide.glb", "cad/out/risha_glide.glb"),
    ("2-model/CAD-README.md", "cad/README.md"),
    ("2-model/print/PRINT_GUIDE.md", "cad/PRINT_GUIDE.md"),
    ("2-model/print/PRINT-SETTINGS.csv", "docs/handover/PRINT-SETTINGS.csv"),
    ("2-model/print/PRINT-SETTINGS.md", "docs/handover/PRINT-SETTINGS.md"),
    ("2-model/MOUNTING-FEATURES.md", "docs/handover/MOUNTING-FEATURES.md"),
    ("3-drawings/risha-drawing-set.pdf", "drawings/risha-drawing-set.pdf"),
    ("4-parts/BOM.md", "docs/BOM.md"),
    ("4-parts/BOM.csv", "docs/BOM.csv"),
    ("4-parts/BOM-sources.csv", "docs/handover/BOM-sources.csv"),
    ("5-electrical/WIRING.md", "docs/WIRING.md"),
    ("5-electrical/SPINE-PINS.md", "docs/handover/SPINE-PINS.md"),
    ("6-build-and-test/BUILD_GUIDE.md", "docs/BUILD_GUIDE.md"),
    ("6-build-and-test/OPEN-ITEMS-FOR-BUILDERS.md", "docs/handover/OPEN-ITEMS-FOR-BUILDERS.md"),
    ("7-safety/SAFETY_AND_COMPLIANCE.md", "docs/SAFETY_AND_COMPLIANCE.md"),
    ("7-safety/SAFETY_CASE.md", "firmware/SAFETY_CASE.md"),
    ("8-firmware/FLASHING.md", "docs/handover/FLASHING.md"),
    ("9-brain/RUN_ON_ROBOT.md", "brain/docs/RUN_ON_ROBOT.md"),
    ("9-brain/requirements-robot.lock", "brain/requirements-robot.lock"),
    ("10-protocol/PROTOCOL.md", "protocol/PROTOCOL.md"),
    ("10-protocol/MESSAGES.md", "protocol/MESSAGES.md"),
    ("10-protocol/messages.json", "protocol/messages.json"),
    ("10-protocol/limits.json", "protocol/limits.json"),
    ("11-source/README.md", "docs/handover/SOURCE-README.md"),
    ("11-source/robot/design/spec.json", "design/spec.json"),
]
# whole folders: (bundle folder, repository folder, how the file list is taken)
TREES = [
    ("2-model/step", "cad/out/step", "dir"),          # every part STEP (checked against parts.json)
    ("2-model/print/stl", "cad/out/stl", "dir"),      # every printable mesh (checked against parts.json)
    ("8-firmware/source", "firmware", "git"),         # the tracked firmware source
    ("11-source/robot/cad", "cad", "git-cad"),        # the CAD source, params, checks and their small reports
    ("11-source/robot/drawings", "drawings", "git-drawings"),  # the drawings source (the PDF is in 3-drawings)
]
# left out of the git trees: development progress notes (they name the computers they were written on); in cad/out
# only the top-level reports are taken (the STEP, STL and .glb are in 2-model; build.py makes them again); in drawings
# the PNG pages and the PDF are left out (make_all.py makes them again; the PDF as it stands is 3-drawings/).
PROGRESS_RE = re.compile(r"(^|/)PROGRESS[^/]*\.md$")


def _tree_keep(how, rel):
    if PROGRESS_RE.search(rel):
        return False
    if how == "git-cad" and rel.startswith("cad/out/"):
        return "/" not in rel[len("cad/out/"):] and rel.endswith(".json")
    if how == "git-drawings":
        return not (rel.endswith(".png") or rel == "drawings/risha-drawing-set.pdf")
    return True


# Text files copied from the repository get the repository's own folder prefix shortened (it names the computer the
# repository sits on; one line of the master spec quotes it).  Binary files are copied as they are.
TEXT_EXT = (".md", ".txt", ".json", ".csv", ".py", ".h", ".hpp", ".c", ".cpp", ".cmake", ".lock", ".pio", ".js",
            ".html", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".svg")
# Folder-path scan of --check: the robot's own Linux users (spec: risha, setup) are allowed in /home/.
ROBOT_USERS = ("risha", "setup")
PATH_RE = re.compile(rb"/home/([A-Za-z0-9_.-]+)|/root/|/tmp/claude|scratchpad|/Users/[A-Za-z0-9_.-]+|[A-Za-z]:\\Users")
CHIP_OPTIONS_WANT = {"RISHA_DEV_BUILD": "OFF", "RISHA_STOP_SENSE_NC": "ON", "CMAKE_BUILD_TYPE": "Release", "PICO_BOARD": "pico2"}
GENERATED = ("PRINT-SETTINGS.csv", "PRINT-SETTINGS.md", "SPINE-PINS.md", "MOUNTING-FEATURES.md")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def bundle_bytes(rel):
    """The bytes a repository file has in the bundle, and whether the repository's folder prefix was shortened."""
    data = open(os.path.join(ROBOT, rel), "rb").read()
    if rel.endswith(TEXT_EXT):
        for pre in ((REPO + os.sep).encode(), REPO.encode()):
            if pre in data:
                return data.replace((REPO + os.sep).encode(), b"").replace(REPO.encode(), b"."), True
    return data, False


def path_hits(data):
    """Folder paths of the making computers in a file's bytes (the robot's own users' home folders are allowed)."""
    out = []
    for m in PATH_RE.finditer(data):
        if m.group(1) is not None and m.group(1).decode(errors="replace") in ROBOT_USERS:
            continue
        out.append(m.group(0).decode(errors="replace"))
    return out


def chip_options(chip_dir):
    """{option: value} from the chip build folder's CMakeCache.txt (None if it has none)."""
    p = os.path.join(chip_dir, "CMakeCache.txt")
    if not os.path.exists(p):
        return None
    got = {}
    for line in open(p, errors="replace"):
        m = re.match(r"(\w+):[A-Z]+=(.*)$", line.strip())
        if m and m.group(1) in CHIP_OPTIONS_WANT:
            got[m.group(1)] = m.group(2)
    return got


def chip_options_bad(chip_dir):
    got = chip_options(chip_dir)
    if got is None:
        return ["the chip image folder has no CMakeCache.txt: pass the image's own build folder, so its build options "
                "can be read"]
    return ["chip image built with %s=%s, the bundle needs %s" % (k, got.get(k, "(not set)"), v)
            for k, v in sorted(CHIP_OPTIONS_WANT.items()) if got.get(k) != v]


def strip_elf(src, dst):
    """Copy the .elf without its debug data (which holds the build folder's paths); symbols are kept."""
    r = subprocess.run(["arm-none-eabi-objcopy", "--strip-debug", src, dst], capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("arm-none-eabi-objcopy --strip-debug failed: %s" % r.stderr.strip())


def git_files(rel):
    out = subprocess.run(["git", "-C", REPO, "ls-files", "-z", "--", "robot/" + rel], check=True, capture_output=True).stdout
    return sorted(p[len("robot/"):] for p in out.decode().split("\0") if p)


def source_list():
    """[(bundle path, repository path relative to robot/)], sorted by bundle path."""
    out = list(FILES)
    for bdir, rdir, how in TREES:
        if how.startswith("git"):
            names = [p for p in git_files(rdir) if _tree_keep(how, p)]
        else:
            names = sorted(rdir + "/" + n for n in os.listdir(os.path.join(ROBOT, rdir))
                           if os.path.isfile(os.path.join(ROBOT, rdir, n)))
        for r in names:
            out.append((bdir + "/" + r[len(rdir) + 1:], r))
    return sorted(out)


# ---------------------------------------------------------------------------------------------- generated pages
def _load(rel):
    with open(os.path.join(ROBOT, rel)) as f:
        return json.load(f)


def print_settings():
    """Per printed part: rows from cad/out/parts.json and cad/params.json (print, print_notes) and the printer the
    print guide assumes (cad/print_guide.py).  Nothing is invented: a field the repository has no figure for reads
    'not specified'."""
    parts = _load("cad/out/parts.json")["parts"]
    params = _load("cad/params.json")
    pr, notes = params["print"], params["print_notes"]
    ns = "not specified"
    rows = []
    for p in parts:
        if not p.get("printable"):
            continue
        n = notes.get(p["name"], {})
        shell = p.get("wall_mm")
        if p["name"] in pr["infill_by_part"]:
            infill = "%d%% (print_notes / params print.infill_by_part)" % round(100 * pr["infill_by_part"][p["name"]])
        elif shell:
            infill = "thin shell, printed solid at its wall (no infill figure)"
        else:
            infill = "%d%% (the guide's estimate for solid parts, params print.infill)" % round(100 * pr["infill"])
        rows.append({
            "part": p["name"],
            "stl": p["files"].get("stl", ns) or ns,
            "material": p.get("material") or ns,
            "fidelity": p.get("fidelity") or ns,
            "nozzle_mm": "0.4 (assumed by the print guide)",
            "layer_mm": "0.2 (assumed by the print guide)",
            "walls": ("shell %.1f mm" % shell) if shell else "solid part: perimeters at least %.1f mm (params print.shell_mm), "
                                                              "never under %.1f mm (two 0.4 mm perimeters)" % (pr["shell_mm"], pr["min_wall_mm"]),
            "infill": infill,
            "orientation": n.get("orientation", ns),
            "supports": n.get("supports", ns),
            "inserts_and_hardware": n.get("inserts", ns),
            "post_processing": n.get("post", ns),
            "print_bbox_mm": " x ".join("%.1f" % v for v in (p.get("print_bbox_mm") or {}).get("size", [])) or ns,
        })
    return rows


def page_print_settings_csv():
    rows = print_settings()
    s = io.StringIO()
    w = csv.DictWriter(s, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    return s.getvalue()


def page_print_settings_md():
    rows = print_settings()
    pr = _load("cad/params.json")["print"]
    L = ["# Print settings per printed part", "",
         "Generated by `tools/make_bundle.py --pages` from `cad/out/parts.json`, `cad/params.json` (`print`, `print_notes`) "
         "and the printer the print guide assumes (`cad/PRINT_GUIDE.md`). The same table is in `PRINT-SETTINGS.csv`.", "",
         "**Nothing here has been printed.** These are the repository's suggestions from the geometry, not tested slicer "
         "settings. Where the repository gives no figure the table says \"not specified\"; no figure was added here.", "",
         "- Printer assumed: fused filament, %d x %d x %d mm bed, 0.4 mm nozzle, 0.2 mm layers (the print guide's assumption)."
         % tuple(pr["bed_mm"]),
         "- Walls: the three shells and the speaker chamber are true thin walls at the thickness given. Other parts are "
         "solid in the model and printed with perimeters and infill; the print guide's mass estimate counts %.1f mm of "
         "perimeters; no wall may be under %.1f mm (two 0.4 mm perimeters, checked by `cad/check.py`)." % (pr["shell_mm"], pr["min_wall_mm"]),
         "- Infill: the figures are the ones the print guide uses for its mass estimate (%d%% for solid parts, the "
         "structural parts as listed); they are the repository's only infill figures." % round(100 * pr["infill"]),
         "- STL files are in the robot frame (sitting pose), not in print orientation: rotate them in the slicer as the "
         "orientation column says.",
         "- Print temperatures, speeds, cooling and brand of filament: not specified in the repository.",
         "- The parts have no screw bosses, insert pockets or bearing seats yet: see `MOUNTING-FEATURES.md` before printing "
         "(the CAD source to add them is in `11-source/robot/cad/`).", "",
         "| Part | Material | Walls | Infill | Orientation | Supports | Fidelity |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append("| %s | %s | %s | %s | %s | %s | %s |" % (r["part"], r["material"], r["walls"], r["infill"], r["orientation"],
                                                           r["supports"], r["fidelity"]))
    L.append("")
    return "\n".join(L) + "\n"


PIN_ROWS = [  # (pin_map.h constants, spec realtime_controller.pin_map_rp2350_proposed key, what it is)
    (("BUS_A_TX", "BUS_A_RX", "BUS_A_DIR"), "bus_A_tx_rx_dir", "Servo bus A (Feetech, half duplex, 1 Mbps; N1, N2 and the hips through keel pin 6): UART0 TX, RX, buffer direction (high = transmit)"),
    (("LIGHTS_DATA",), "lights_data", "Speculum light strips (WS2812 class, PIO)"),
    (("BUS_B_TX", "BUS_B_RX", "BUS_B_DIR"), "bus_B_tx_rx_dir", "Servo bus B (Dynamixel 2.0, 5 V, half duplex, 1 Mbps; H1, H2, H3, T1): UART1 TX, RX, direction"),
    (("UC_TX", "UC_RX"), "undercarriage_uart_pio_tx_rx", "Undercarriage serial, keel pins 7 UC_TX and 8 UC_RX, 115200 baud (PIO UART; hub motors on Glide)"),
    (("I2C_SPINE_SDA", "I2C_SPINE_SCL"), "i2c_spine_sda_scl", "Spine I2C (I2C0, 400 kHz): inertial sensor, depth sensor, battery monitor, touch controller"),
    (("I2C_KEEL_SDA", "I2C_KEEL_SCL"), "i2c_keel_sda_scl", "Keel I2C (I2C1, 400 kHz, keel pins 11 SDA and 10 SCL): identity memory, cliff multiplexer, GPIO expander"),
    (("MOTOR_ENABLE",), "motor_enable", "MOTOR_ENABLE to keel pin 9 (pulled low in the undercarriage)"),
    (("NECK_RAIL_EN",), "neck_rail_en", "Pack-voltage rail to N1, N2 (gate in series with the stop button)"),
    (("SERVO5V_RAIL_EN",), "servo5v_rail_en", "5 V small-servo rail to H1, H2, H3, T1 (gate in series with the stop button)"),
    (("STOP_SENSE",), "stop_sense", "Stop-button sense contact (revision C: normally closed, founder decision 25)"),
    (("BRAIN_ALIVE",), "brain_alive", "From a Raspberry Pi GPIO; high = brain alive (the Pi header pin is not chosen yet)"),
    (("BODY_PRESENT",), "body_present", "Keel pin 12, tied to ground in the undercarriage; pull-up on the spine"),
    (("DEV_JUMPER",), "dev_jumper", "Development jumper; fitted = low"),
    (("DOCK_POWER",), "charger_power_good", "Charger power-good; low = pad power present (open drain assumed: confirm with the charger part)"),
    (("IMU_INT",), "imu_int", "Inertial sensor interrupt"),
    (("PACK_NTC_ADC",), "adc_pack_ntc", "ADC: pack thermistor, keel pin 14 through a divider"),
    (("VBAT_ADC",), "adc_vbat", "ADC: backup pack voltage divider (the INA226 is the primary)"),
]


def pin_map_h():
    txt = open(os.path.join(ROBOT, "firmware", "targets", "rp2350", "pin_map.h")).read()
    pins = {}
    body = txt.split("namespace pins {", 1)[1].split("}  // namespace pins", 1)[0]
    for line in body.splitlines():
        m = re.match(r"\s*constexpr uint8_t (.*?);", line)
        if not m:
            continue
        for part in m.group(1).split(","):
            k, v = [x.strip() for x in part.split("=")]
            pins[k] = int(v, 0)
    addr = dict((k, int(v, 16)) for k, v in re.findall(r"constexpr uint8_t (\w+) = (0x[0-9A-Fa-f]+);", txt))
    return pins, addr


def spine_pins():
    """[(names, gpio list from pin_map.h, gpio list from the spec, what)] and the list of disagreements."""
    pins, _ = pin_map_h()
    spec = _load("design/spec.json")["realtime_controller"]["pin_map_rp2350_proposed"]
    rows, bad = [], []
    for names, key, what in PIN_ROWS:
        h = [pins[n] for n in names]
        sv = spec[key]
        s = list(sv) if isinstance(sv, list) else [sv]
        if h != s:
            bad.append("%s: pin_map.h %s, spec %s" % (key, h, s))
        rows.append((names, h, s, what))
    used = set(n for names, _, _ in PIN_ROWS for n in names)
    extra = sorted(n for n in pins if n not in used)
    if extra:
        bad.append("pin_map.h constants not in the table: %s" % ", ".join(extra))
    return rows, bad


def page_spine_pins():
    rows, bad = spine_pins()
    _, addr = pin_map_h()
    spec = _load("design/spec.json")["realtime_controller"]["pin_map_rp2350_proposed"]
    L = ["# The spine's pins (Raspberry Pi Pico 2, RP2350): table for builders", "",
         "Generated by `tools/make_bundle.py --pages` from `firmware/targets/rp2350/pin_map.h` (what the chip image "
         "uses) and `design/spec.json` `realtime_controller.pin_map_rp2350_proposed` (what the spec says). The two are "
         "compared every time this page is made and by `make_bundle.py --check`: **%s**." %
         ("they agree on every pin" if not bad else "THEY DISAGREE: " + "; ".join(bad)), "",
         "**A proposal, untested on hardware.** The spec's own basis line: \"%s\". Pico 2 GPIO 23 to 25 and 29 are used "
         "on the board itself and are not used here. The keel connector's 14 pins are in `WIRING.md` (keel pin table)."
         % spec.get("basis", "not given"), "",
         "| GPIO | Signal (pin_map.h) | What it is |", "|---|---|---|"]
    for names, h, s, what in sorted(rows, key=lambda r: r[1][0]):
        L.append("| %s | %s | %s |" % (", ".join(str(g) for g in h), ", ".join("`%s`" % n for n in names), what))
    L += ["", "I2C addresses the firmware expects (datasheet defaults, unverified against the real boards; `pin_map.h`):", "",
          "| Device | Address |", "|---|---|"]
    for k, v in addr.items():
        L.append("| %s | 0x%02X |" % (k, v))
    L += ["", "Before wiring: check each breakout's own address jumpers, the cliff sensors behind the multiplexer (all at "
          "the same address), and the Raspberry Pi header pin chosen for BRAIN_ALIVE (not chosen in the repository).", ""]
    return "\n".join(L) + "\n"


def _note(x):
    if isinstance(x, list):
        x = "; ".join(str(i) for i in x)
    return (x or "-").replace("|", "/").replace("\n", " ")


def page_mounting_features():
    parts = _load("cad/out/parts.json")["parts"]
    notes = _load("cad/params.json")["print_notes"]
    L = ["# Mounting features the printed parts do not have yet: the workshop's first job", "",
         "Generated by `tools/make_bundle.py --pages` from `cad/params.json` (`print_notes`, field `inserts`), "
         "`cad/out/parts.json` (`fidelity`, `notes`) and `cad/README.md` (\"What is in the model\").", "",
         "The printed parts in this bundle are **envelope and shape models**. They carry the outer shape, the walls, the "
         "openings and the keel-plate holes, but not the features that hold the bought parts. `cad/README.md` says: "
         "\"Also not modelled: screw bosses and heat-set insert pockets, clutches K1 and K2, crest cam and switches, the "
         "camera shutter slide and its wire, the silicone cap on the bill tip, crown mesh, cooling intake slots, battery "
         "rails and latch, bearing seats.\" Printed as they are, the shells have nothing to screw into.", "",
         "**Why these were not modelled now:** their sizes depend on the bought parts (servo cases and horns, hub motors, "
         "bearings, inserts, switches, the cells and their holders), and none of those has been measured; the bill of "
         "materials marks every line unverified. Round 7 left the geometry as it is on purpose (decision 25).", "",
         "**What to do first:** buy the parts of week 0, measure them, then add these features in the CAD source "
         "(in this bundle: `11-source/robot/cad/`; the order of work is in `11-source/README.md`) and re-run the CAD "
         "check (`cad/check.py`) and the drawings check before printing anything that must hold a part. Placeholder "
         "parts (fidelity \"placeholder\") are to be redrawn, not just given bosses.", "",
         "| Part | Fidelity | What must be designed (from the repository) | Model note |", "|---|---|---|---|"]
    for p in parts:
        if not p.get("printable"):
            continue
        n = notes.get(p["name"], {})
        L.append("| %s | %s | %s | %s |" % (p["name"], p.get("fidelity", "not specified"), n.get("inserts", "not specified"),
                                          _note(p.get("notes"))))
    L += ["", "Not tied to one printed part (from `cad/README.md`): clutches K1 and K2 in the neck links, the crest cam "
          "and its switches, the camera shutter slide and its wire, the silicone cap on the bill tip, the crown mesh, "
          "cooling intake slots, battery rails and latch, bearing seats. The wiring, fasteners, light strips, electrodes "
          "and the neck trunk cable are spec rows with no solid (`parts.json` `not_modelled`).", ""]
    return "\n".join(L) + "\n"


PAGE_MAKERS = {"PRINT-SETTINGS.csv": page_print_settings_csv, "PRINT-SETTINGS.md": page_print_settings_md,
               "SPINE-PINS.md": page_spine_pins, "MOUNTING-FEATURES.md": page_mounting_features}


def write_pages():
    os.makedirs(HANDOVER, exist_ok=True)
    for name, fn in PAGE_MAKERS.items():
        with open(os.path.join(HANDOVER, name), "w") as f:
            f.write(fn())
        print("wrote docs/handover/%s" % name)
    _, bad = spine_pins()
    if bad:
        print("SPINE PINS DISAGREE:", "; ".join(bad))
        return 1
    return 0


# ---------------------------------------------------------------------------------------------- the bundle
def chip_compare(path, rec_sha, rec_bytes):
    """How a built image file compares with the round 6 record, in words (deterministic for the same bytes)."""
    data = open(path, "rb").read()
    if hashlib.sha256(data).hexdigest() == rec_sha and len(data) == rec_bytes:
        return "same bytes as the round 6 record"
    dates = sorted(set(re.findall(rb"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) [ 0-9]\d \d{4}", data)))
    for d in dates:
        if len(d) == len(CHIP_RECORD_DATE) and hashlib.sha256(data.replace(d, CHIP_RECORD_DATE)).hexdigest() == rec_sha:
            return ("differs from the round 6 record only in the build date the pico-sdk writes into the image (%s here, "
                    "%s in the record): with that date put back, the sha256 equals the record" % (d.decode(), CHIP_RECORD_DATE.decode()))
    if path.endswith(".elf"):
        return ("not comparable with the round 6 record (%d bytes against %d): this .elf has its debug data removed "
                "(it held the build computer's folder paths); compare the .uf2 and .bin" % (len(data), rec_bytes))
    return "DIFFERS from the round 6 record (%d bytes against %d)" % (len(data), rec_bytes)


def chip_compiler(chip_dir):
    m = re.search(rb"GCC: \([^)]*\) [0-9.]+ \d{8}", open(os.path.join(chip_dir, "risha_spine.elf"), "rb").read())
    return m.group(0).decode() if m else "not found in the .elf"


def chip_text(chip_dir, img_dir=None):
    L = ["# The spine's chip image in this bundle", ""]
    if not chip_dir:
        L.append("Not included: this bundle was made without a built chip image (see FLASHING.md to build it).")
        return "\n".join(L) + "\n"
    L += ["Built from 8-firmware/source as FLASHING.md says (pico-sdk 2.1.1, `-DPICO_BOARD=pico2`, Release). "
          "Never run on a chip; nothing measured on hardware.", "",
          "Compiler, as the .elf records it: %s." % chip_compiler(chip_dir), "",
          "Build options (read from the build folder's CMakeCache.txt): %s. This is the plain product image: no "
          "development handlers, and the stop button is read as a **normally closed** contact (founder decision 25, "
          "the build default): with the button released the contact is closed; a pressed button or a broken sense "
          "wire reads as pressed. Wire a normally closed stop-button contact (FLASHING.md)."
          % ", ".join("%s=%s" % kv for kv in sorted(chip_options(chip_dir).items())), "",
          "`risha_spine.elf` is copied with its debug data removed (`arm-none-eabi-objcopy --strip-debug`; the debug "
          "data held the build computer's folder paths). Its symbols are kept. For full debug data, build the image "
          "yourself (FLASHING.md).", "",
          "| File | Bytes | sha256 | Against the round 6 record |", "|---|---|---|---|"]
    for n, (rs, rb) in sorted(CHIP_RECORD.items()):
        p = os.path.join(img_dir or chip_dir, n)   # the files as they are in the bundle
        L.append("| %s | %d | %s | %s |" % (n, os.path.getsize(p), sha256(p), chip_compare(p, rs, rb)))
    L += ["", "Round 6 record (firmware/VERIFICATION.md section C.5): " +
          "; ".join("%s %d bytes, %s" % (n, rb, rs) for n, (rs, rb) in sorted(CHIP_RECORD.items())) + "."]
    return "\n".join(L) + "\n"


def make(out, chip_dir):
    for name, fn in PAGE_MAKERS.items():
        cur = open(os.path.join(HANDOVER, name)).read() if os.path.exists(os.path.join(HANDOVER, name)) else None
        if cur != fn():
            print("docs/handover/%s is not current: run --pages first" % name)
            return 1
    if chip_dir:
        bad = chip_options_bad(chip_dir)
        if bad:
            for b in bad:
                print("REFUSED:", b)
            return 1
    root = os.path.join(out, NAME)
    if os.path.exists(root):
        import shutil
        shutil.rmtree(root)
    os.makedirs(root)
    sources = []
    for b, r in source_list():
        src = os.path.join(ROBOT, r)
        dst = os.path.join(root, b)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        data, short = bundle_bytes(r)
        with open(dst, "wb") as g:
            g.write(data)
        sources.append("%s\trobot/%s%s" % (b, r, "\t(repository folder prefix shortened)" if short else ""))
    if chip_dir:
        for n in sorted(CHIP_RECORD):
            dst = os.path.join(root, "8-firmware", "image", n)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if n.endswith(".elf"):
                strip_elf(os.path.join(chip_dir, n), dst)
                sources.append("8-firmware/image/%s\tbuilt (FLASHING.md), debug data removed" % n)
                continue
            with open(os.path.join(chip_dir, n), "rb") as f, open(dst, "wb") as g:
                g.write(f.read())
            sources.append("8-firmware/image/%s\tbuilt (FLASHING.md)" % n)
    with open(os.path.join(root, "8-firmware", "CHIP-IMAGE.md"), "w") as f:
        f.write(chip_text(chip_dir, os.path.join(root, "8-firmware", "image") if chip_dir else None))
    sources.append("8-firmware/CHIP-IMAGE.md\tgenerated by tools/make_bundle.py")
    head = subprocess.run(["git", "-C", REPO, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    changed = subprocess.run(["git", "-C", REPO, "status", "--porcelain", "--"] + ["robot/" + r for _, r in source_list()],
                             capture_output=True, text=True).stdout.splitlines()
    info = ["Bundle made from the working tree of the repository at commit %s." % head,
            "spec.json sha256 %s; limits.json sha256 %s." % (SPEC_SHA256, LIMITS_SHA256),
            "Files that differ from that commit or are not in it yet (git status): %d" % len(changed)] + ["  " + c for c in sorted(changed)]
    with open(os.path.join(root, "SOURCES.txt"), "w") as f:
        f.write("\n".join(info) + "\n\n" + "\n".join(sorted(sources)) + "\n")
    files = sorted(os.path.relpath(os.path.join(dp, n), root) for dp, _, ns in os.walk(root) for n in ns)
    with open(os.path.join(root, "MANIFEST.sha256"), "w") as f:
        for p in files:
            f.write("%s  %s\n" % (sha256(os.path.join(root, p)), p))
    zpath = os.path.join(out, NAME + ".zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files + ["MANIFEST.sha256"]:
            zi = zipfile.ZipInfo(NAME + "/" + p, ZIP_TIME)
            zi.external_attr = 0o644 << 16
            zi.compress_type = zipfile.ZIP_DEFLATED
            with open(os.path.join(root, p), "rb") as f:
                z.writestr(zi, f.read(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    print("bundle %s: %d files (manifest included), zip %d bytes" % (root, len(files) + 1, os.path.getsize(zpath)))
    print("MANIFEST.sha256 sha256 %s" % sha256(os.path.join(root, "MANIFEST.sha256")))
    print("zip sha256 %s" % sha256(zpath))
    return check(out)


def check(out):
    root = os.path.join(out, NAME)
    fails, notes = [], []
    man = {}
    for line in open(os.path.join(root, "MANIFEST.sha256")):
        h, p = line.rstrip("\n").split("  ", 1)
        man[p] = h
    present = set(os.path.relpath(os.path.join(dp, n), root) for dp, _, ns in os.walk(root) for n in ns) - {"MANIFEST.sha256"}
    for p in sorted(set(man) - present):
        fails.append("missing from the bundle: %s" % p)
    for p in sorted(present - set(man)):
        fails.append("in the bundle but not in the manifest: %s" % p)
    for p in sorted(set(man) & present):
        if sha256(os.path.join(root, p)) != man[p]:
            fails.append("hash differs from the manifest: %s" % p)
    # against the repository
    srcs = [l.split("\t")[:2] for l in open(os.path.join(root, "SOURCES.txt")).read().split("\n\n", 1)[1].splitlines() if "\t" in l]
    n_repo = 0
    for b, src in srcs:
        if src.startswith("robot/"):
            n_repo += 1
            rp = os.path.join(REPO, src)
            if not os.path.exists(rp):
                fails.append("gone from the repository: %s" % src)
            elif b in man and hashlib.sha256(bundle_bytes(src[len("robot/"):])[0]).hexdigest() != man[b]:
                fails.append("differs from the repository now: %s (%s)" % (b, src))
    want = set(b for b, _ in source_list())
    have = set(b for b, s in srcs if s.startswith("robot/"))
    for b in sorted(want - have):
        fails.append("the repository has a file the bundle lacks: %s" % b)
    # official files
    for b, want_sha, label in (("1-spec/spec.json", SPEC_SHA256, "spec.json"), ("10-protocol/limits.json", LIMITS_SHA256, "limits.json"),
                               ("11-source/robot/design/spec.json", SPEC_SHA256, "11-source spec.json")):
        if man.get(b) != want_sha:
            fails.append("%s sha256 is %s, not the official %s" % (label, man.get(b), want_sha))
    if sha256(os.path.join(ROBOT, "design", "spec.json")) != SPEC_SHA256:
        fails.append("the repository's design/spec.json is not the official revision C file")
    # generated pages
    for name, fn in PAGE_MAKERS.items():
        p = os.path.join(HANDOVER, name)
        if not os.path.exists(p) or open(p).read() != fn():
            fails.append("docs/handover/%s is not what make_bundle.py makes now" % name)
    _, bad = spine_pins()
    fails += ["spine pins: " + b for b in bad]
    # model files against parts.json
    pj = _load("cad/out/parts.json")
    steps = set(os.path.basename(q["files"]["step"]) for q in pj["parts"] + pj["wade_parts"] if q.get("files", {}).get("step"))
    stls = set(os.path.basename(q["files"]["stl"]) for q in pj["parts"] + pj["wade_parts"] if q.get("files", {}).get("stl"))
    got_step = set(os.path.basename(p) for p in man if p.startswith("2-model/step/"))
    got_stl = set(os.path.basename(p) for p in man if p.startswith("2-model/print/stl/"))
    if steps != got_step:
        fails.append("part STEP files differ from parts.json: missing %s, extra %s" % (sorted(steps - got_step), sorted(got_step - steps)))
    if stls != got_stl:
        fails.append("STL files differ from parts.json: missing %s, extra %s" % (sorted(stls - got_stl), sorted(got_stl - stls)))
    # chip image
    img = os.path.join(root, "8-firmware", "image")
    if os.path.isdir(img):
        for n, (rs, rb) in sorted(CHIP_RECORD.items()):
            p = os.path.join(img, n)
            if os.path.exists(p):
                notes.append("chip image %s: %s" % (n, chip_compare(p, rs, rb)))
            else:
                fails.append("chip image folder lacks %s" % n)
    else:
        notes.append("no chip image in this bundle")
    # folder paths of the making computers, in every file (text and binary)
    for p in sorted(present | {"MANIFEST.sha256"}):
        hits = path_hits(open(os.path.join(root, p), "rb").read())
        if hits:
            fails.append("folder path of a making computer in %s: %d (%s)" % (p, len(hits), ", ".join(sorted(set(hits))[:3])))
    # the chip image's build options, as CHIP-IMAGE.md records them
    ci = os.path.join(root, "8-firmware", "CHIP-IMAGE.md")
    if os.path.isdir(img) and os.path.exists(ci):
        txt = open(ci).read()
        for k, v in sorted(CHIP_OPTIONS_WANT.items()):
            if "%s=%s" % (k, v) not in txt:
                fails.append("CHIP-IMAGE.md does not record %s=%s" % (k, v))
    # the zip beside it
    zpath = os.path.join(out, NAME + ".zip")
    if os.path.exists(zpath):
        with zipfile.ZipFile(zpath) as z:
            names = set(n[len(NAME) + 1:] for n in z.namelist())
            if names != set(man) | {"MANIFEST.sha256"}:
                fails.append("the zip's file list differs from the manifest")
            else:
                for p in man:
                    if hashlib.sha256(z.read(NAME + "/" + p)).hexdigest() != man[p]:
                        fails.append("the zip's %s differs from the manifest" % p)
            mz = z.read(NAME + "/MANIFEST.sha256")
            if mz != open(os.path.join(root, "MANIFEST.sha256"), "rb").read():
                fails.append("the zip's MANIFEST.sha256 differs from the folder's")
        notes.append("zip: %d files, %d bytes" % (len(names), os.path.getsize(zpath)))
    else:
        notes.append("no zip beside the folder")
    for n in notes:
        print("  note:", n)
    for f in fails:
        print("  FAIL:", f)
    print("check: %d files in the manifest, %d from the repository, %d failures" % (len(man), n_repo, len(fails)))
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--pages", action="store_true", help="write the generated pages in docs/handover/")
    ap.add_argument("--out", help="folder that holds (or will hold) Risha-handover/ and its zip; outside the repository")
    ap.add_argument("--chip-image", help="folder with risha_spine.uf2, .elf and .bin")
    ap.add_argument("--check", action="store_true", help="verify the bundle in --out")
    a = ap.parse_args()
    if a.pages:
        return write_pages()
    if not a.out:
        ap.error("--out is needed")
    out = os.path.abspath(a.out)
    if out == REPO or out.startswith(REPO + os.sep):
        ap.error("the bundle is made outside the repository")
    if a.check:
        return check(out)
    return make(out, a.chip_image)


if __name__ == "__main__":
    sys.exit(main())
