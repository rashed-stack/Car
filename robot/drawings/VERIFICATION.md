# Verification (drawing set)

Everything below was run in this container (Linux x86-64, no display) on 2026-12-02. Nothing here involves hardware; nothing on the sheets has been built, printed or tested on hardware.

## Commands and output (trimmed)

Environment: the CAD builder's Python environment (CadQuery/OCP, trimesh, shapely, numpy, Pillow); `networkx` was added to it with `uv pip install networkx` because trimesh's section code needs it. Node with the pre-installed Playwright Chromium.

```
$ rm -f views/partviews.json.gz && time python make_all.py
  torso_shell                      2.5 s  tris  21236
  ... (66 parts)
gen_views: 66 parts, 12 s, .../drawings/views/partviews.json.gz 0.16 MB
sheets: 15 written (14.3 s)
png sheet-01-general-arrangement-risha-on-glide.svg  ... (15 PNG)
pdf .../drawings/risha-drawing-set.pdf 15 pages
index.html: 15 sheets
check.py: 123 passed, 0 failed, 1 warnings
  WARN geometry standing height (known spec issue): spec 316, CAD view 306.3 (recorded in SPEC_ISSUES.md)
real 0m20.1s          exit status 0
```

```
$ python check.py -v | grep PASS | grep -E "geometry|spec value|parts list|PDF|5 MB"
  PASS spec value texts: 388 checked, 0 differ
  PASS parts list holds all 61 spec parts (missing: none)
  PASS geometry overall height: spec 300, CAD 300
  PASS geometry overall depth: spec 262, CAD 262
  PASS geometry overall width: spec 176, CAD 176
  PASS geometry keel plate core 96 long: spec 96, CAD 96
  PASS geometry keel plate core width: spec 64, CAD 64
  PASS geometry keel plane z: spec 44, CAD 44
  PASS geometry hub wheel centre x: spec 60.9, CAD 60.9
  PASS geometry hub wheel diameter: spec 72, CAD 72
  PASS geometry tail wheel centre x: spec -100, CAD -100
  PASS geometry tail wheel diameter: spec 48, CAD 48
  PASS geometry track (wheel centres): spec 144, CAD 144.6     (bounding-box centre of the hub model; within the 0.6 mm tolerance)
  PASS geometry Wade height with duck: spec 456, CAD 456
  PASS PDF exists / PDF pages 15 = sheets 15 / PDF size 2.41 MB under 5 MB / no file over 5 MB
```

The other passes are per sheet: A3 viewBox in mm, title-block note, "n of N", project and date, no text under 3.5 mm, PNG present and 3000 px wide.

Negative test (the check catches a stale sheet): a copy of the spec with `envelope_mm.height` set to 301 and one part renamed, without regenerating:

```
$ RISHA_SPEC=<scratch>/spec_mut.json python check.py      exit status 1
check.py: 120 passed, 5 failed, 1 warnings
  FAIL 01: text '300' != '301' from S["envelope_mm"]["height"]
  FAIL 02: text '20': expression P("mic_array")["mass_g"] no longer evaluates (KeyError: 'parts mic_array')
  FAIL spec value texts: 388 checked, 2 differ
  FAIL parts list holds all 61 spec parts (missing: mic_array_renamed)
  FAIL geometry overall height: spec 301, CAD 300
```

PDF: `pdfinfo` reports 15 pages, A3 (1191 x 842 pt), 2.4 MB; `pdffonts` shows Liberation Sans and Liberation Sans Bold embedded (vector text, not images). Page 4 was rendered back with `pdftoppm` and looked at: it matches the SVG.

Size: the directory is about 17 MB (PNG 13 MB, SVG 1.5 MB, PDF 2.4 MB); largest file 2.4 MB.

## Looked at

Every sheet PNG was opened with the image viewer (mostly as 1400 to 1900 px reductions of the 3000 px files) after each round of fixes. Fixed during review: overlapping labels and leaders (sheets 01, 03, 04, 05, 07, 09, 10), text outside the border (04, 05, 06, 09), views placed off the sheet (04 head, 06 edge view, 10 head panels), dimension text clashing with view labels (01), wrong ring fill on the dock plan (11), wiring routes crossing blocks (07, 08), notes running into the title block (11, 13). The final round was checked on the reductions, not at full size.

`check.py` also estimates every text box and warns on overlaps and on text outside the border or inside the title block; the final run has none. It cannot see text that crosses linework, so that was judged by eye.

## What is checked and what is not

- Checked by script: every spec number shown (388 texts) equals the spec now; all 61 spec part rows are in the parts list; 12 spec dimensions agree with the CAD geometry within 0.6 mm; sheet format items; file counts and sizes.
- The standing height (316 spec against 306.3 CAD) is a known spec conflict; the sheets show the spec value with a note (SPEC_ISSUES.md 1). The tall height has the same issue and is noted on sheet 01, not checked by script.
- Not checked: that dimension lines land exactly on CAD edges (they are placed from spec coordinates; the views use the same frame and scale, and the 12 geometry checks cover the main ones). Text overlapping drawn lines is checked only by eye.
- Not tested: opening the SVG or PDF in CAD or drawing-office software; printing on paper.

## Dropped or simplified

- Sheet 04 internals and sheet 12 legs are drawn from spec boxes and CAD envelopes; no wiring or fasteners are drawn (they have no solids).
- The fields of view on sheet 09 are assumptions (not in the spec), labelled as such.
- The dock section (sheet 11) and keel connector pin layout (sheet 06) are interpretations, labelled on the sheets and listed in SPEC_ISSUES.md.
- The head on sheet 10 is a schematic ellipse, not the CAD head.
- No separate thumbnails beyond `png/thumbs/` and no per-sheet PDF files.
