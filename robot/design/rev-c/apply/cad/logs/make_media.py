# Founder-page media from the revision C private copy: renders as JPEG (1500 px wide, the width of the earlier
# page renders in scratchpad/renders), six drawing sheets as PNG (2000 px wide, as the earlier scratchpad/assets2).
import os, sys
from PIL import Image
B = sys.argv[1]; R = B + "/robot/cad/out/renders/"; D = B + "/robot/drawings/png/"; M = B + "/media/"
os.makedirs(M, exist_ok=True)
renders = [("three_quarter_front", "hero_three_quarter_front"), ("side", "side_left"), ("rear", "rear_three_quarter"),
           ("standing", "standing_side_left"), ("tall", "tall_side_left"), ("cutaway", "cutaway_three_quarter"),
           ("exploded", "exploded"), ("underside", "underside")]
for out, src in renders:
    im = Image.open(R + src + ".png").convert("RGB")
    w, h = im.size; im = im.resize((1500, round(h * 1500 / w)), Image.LANCZOS)
    q = 88
    while True:
        im.save(M + out + ".jpg", quality=q, optimize=True, progressive=True)
        if os.path.getsize(M + out + ".jpg") < 400 * 1024 or q <= 60: break
        q -= 4
    print("%-22s from %-30s %dx%d q%d %6.0f KB" % (out + ".jpg", src + ".png", im.size[0], im.size[1], q, os.path.getsize(M + out + ".jpg") / 1024))
for s in ["01", "02", "03", "04", "06", "08"]:
    f = [x for x in sorted(os.listdir(D)) if x.startswith("sheet-%s-" % s)][0]
    im = Image.open(D + f).convert("RGB"); w, h = im.size
    im = im.resize((2000, round(h * 2000 / w)), Image.LANCZOS).quantize(colors=256, method=Image.MEDIANCUT, dither=Image.NONE)
    im.save(M + "sheet%s.png" % s, optimize=True)
    print("%-22s from %-50s %dx%d %6.0f KB" % ("sheet%s.png" % s, f, im.size[0], im.size[1], os.path.getsize(M + "sheet%s.png" % s) / 1024))
