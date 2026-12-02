#!/usr/bin/env python3
"""Write index.html (sheet list with thumbnails) from sheets.json and png/."""
import html, json, os
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    man = json.load(open(os.path.join(HERE, "sheets.json")))["sheets"]
    tdir = os.path.join(HERE, "png", "thumbs")
    os.makedirs(tdir, exist_ok=True)
    items = []
    for m in man:
        png = os.path.join(HERE, m["png"])
        th = os.path.join(tdir, os.path.basename(png))
        im = Image.open(png).convert("RGB")
        im.thumbnail((640, 640), Image.LANCZOS)
        im.save(th, optimize=True)
        items.append('<li><a href="%s"><img src="png/thumbs/%s" width="320" alt="Sheet %s thumbnail"></a>'
                     '<div><b>%s</b> %s<br><a href="%s">SVG</a> &middot; <a href="%s">PNG</a> &middot; sheet %d of %d &middot; scale %s</div></li>'
                     % (m["svg"], os.path.basename(png), m["key"], m["key"], html.escape(m["title"]), m["svg"], m["png"], m["n"], m["of"], html.escape(m["scale"])))
    page = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Risha drawing set</title>
<style>body{font-family:Liberation Sans,Arial,sans-serif;margin:16px;color:#111;background:#fff;max-width:1100px}
ul{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(330px,1fr));gap:16px}
li img{border:1px solid #bbb;display:block;max-width:100%%;height:auto}li div{font-size:14px;margin-top:4px}a{color:#0B5FA5}</style></head>
<body><h1>Risha drawing set, revision A</h1>
<p>Prototype design intent. Not for manufacture. Dimensions from spec.json. %d sheets, A3 landscape.
Full set as one PDF: <a href="risha-drawing-set.pdf">risha-drawing-set.pdf</a>. Regenerate with <code>python make_all.py</code>.</p>
<ul>
%s
</ul></body></html>
""" % (len(man), "\n".join(items))
    open(os.path.join(HERE, "index.html"), "w").write(page)
    print("index.html: %d sheets" % len(man))


if __name__ == "__main__":
    main()
