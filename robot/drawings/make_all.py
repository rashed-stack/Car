#!/usr/bin/env python3
"""Build the Risha drawing set: python make_all.py

Steps: part line views (gen_views.py, skipped if views/partviews.json.gz is newer than
cad/out/parts.json) -> sheets as SVG -> PNG and PDF (Node + Playwright) -> index.html -> check.py.
Options: --only 01 03 (build and rasterise just these sheets, no PDF), --no-png, --no-check.
"""
from __future__ import annotations
import argparse, importlib, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MODULES = ["s01_ga", "s02_exploded", "s03_joints", "s04_internal", "s05_glide", "s06_keel", "s07_blocks",
           "s08_power", "s09_sensors", "s10_crest", "s11_dock", "s12_wade", "s13_printed"]


def slug(t):
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:48]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--no-png", action="store_true")
    ap.add_argument("--no-check", action="store_true")
    a = ap.parse_args()
    t0 = time.time()
    pv = os.path.join(HERE, "views", "partviews.json.gz")
    parts_json = os.path.join(HERE, "..", "cad", "out", "parts.json")
    if not os.path.exists(pv) or os.path.getmtime(pv) < os.path.getmtime(parts_json):
        subprocess.run([sys.executable, os.path.join(HERE, "gen_views.py")], check=True)
    sheets = []
    for m in MODULES:
        try:
            mod = importlib.import_module("risha_draw." + m)
        except ModuleNotFoundError as e:
            if e.name == "risha_draw." + m:
                print("  (module %s not written yet)" % m)
                continue
            raise
        sheets += mod.build()
    for i, sh in enumerate(sheets):
        sh.n, sh.of = i + 1, len(sheets)
        sh.frame()
    svgdir = os.path.join(HERE, "svg")
    os.makedirs(svgdir, exist_ok=True)
    manifest = []
    for sh in sheets:
        fn = "sheet-%s-%s.svg" % (sh.key, slug(sh.title))
        if a.only is None or sh.key in a.only:
            open(os.path.join(svgdir, fn), "w").write(sh.svg())
        manifest.append({"key": sh.key, "title": sh.title, "n": sh.n, "of": sh.of, "svg": "svg/" + fn,
                         "png": "png/" + fn.replace(".svg", ".png"), "scale": sh.scale,
                         "geom_checks": getattr(sh, "geom", []), "text_boxes": sh.boxes,
                         "parts_list": getattr(sh, "parts_list", None)})
    if a.only is None:
        keep = {m["svg"].split("/")[1] for m in manifest}
        for f in os.listdir(svgdir):
            if f.endswith(".svg") and f not in keep:
                os.remove(os.path.join(svgdir, f))
    json.dump({"_about": "Written by make_all.py. text_boxes are estimated extents used by check.py for overlap tests.",
               "sheets": manifest}, open(os.path.join(HERE, "sheets.json"), "w"), indent=0)
    print("sheets: %d written (%.1f s)" % (len(sheets), time.time() - t0))
    if not a.no_png:
        args = ["node", os.path.join(HERE, "rasterise.js"), svgdir, os.path.join(HERE, "png"),
                os.path.join(HERE, "risha-drawing-set.pdf") if a.only is None else "-", "3000"] + (a.only or [])
        subprocess.run(args, check=True, cwd=HERE)
        if a.only is None:
            pngs = os.path.join(HERE, "png")
            keep = {m["png"].split("/")[1] for m in manifest}
            for f in os.listdir(pngs):
                if f.endswith(".png") and f not in keep:
                    os.remove(os.path.join(pngs, f))
            subprocess.run([sys.executable, os.path.join(HERE, "make_index.py")], check=True)
    if not a.no_check and a.only is None:
        r = subprocess.run([sys.executable, os.path.join(HERE, "check.py")])
        sys.exit(r.returncode)


if __name__ == "__main__":
    main()
