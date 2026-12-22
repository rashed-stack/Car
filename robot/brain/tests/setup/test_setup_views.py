"""Round 7, stage S1 (set-up side): the pages (design section 6), English and Arabic."""
import json
import re
from pathlib import Path

from risha_setup import views
from setup_rig import Phone, Rig, pair_first, run, unlock

ROOT = Path(__file__).resolve().parents[4]
PKG = Path(__file__).resolve().parents[2] / "risha_setup"


def scenario(fn):
    async def go():
        rig = Rig()
        try:
            await rig.start_mind()
            return await fn(rig)
        finally:
            await rig.close()
            rig.cleanup()
    return run(go())


def test_pairing_screen_says_https_and_warning():
    async def t(rig):
        en = (await Phone(rig).get("/")).raw.decode()
        assert ("The address bar must show https://risha.local, and your browser must have warned you about the "
                "certificate this first time. If there was no warning, stop.") in en
        ar = (await Phone(rig).get("/", query="lang=ar")).raw.decode()
        assert views.esc(views.texts("ar")["https_warning"]) in ar and "https://risha.local" in ar
    scenario(t)


def test_after_pairing_warning_means_stop_text():
    async def t(rig):
        a = await pair_first(rig)
        page = (await a.get("/")).raw.decode().replace("&#x27;", "'")
        assert ("A certificate warning now, after pairing, means stop: do not continue. Hold the crown 3 s to see "
                "the robot's fingerprint.") in page
        assert "A certificate warning now" not in (await Phone(rig, "192.168.1.30").get("/")).raw.decode()
    scenario(t)


def test_unpaired_page_says_timers_paused_until_first_phone():
    async def t(rig):
        line = "The robot's eye timers and pictures are paused until the first phone is paired."
        assert line in (await Phone(rig).get("/")).raw.decode().replace("&#x27;", "'")
        await pair_first(rig)
        assert line not in (await Phone(rig, "192.168.1.30").get("/")).raw.decode().replace("&#x27;", "'")
    scenario(t)


def test_every_i18n_key_in_both_languages():
    en = json.loads((PKG / "i18n" / "en.json").read_text())
    ar = json.loads((PKG / "i18n" / "ar.json").read_text())
    assert set(en) == set(ar)
    assert all(isinstance(v, str) and v.strip() for v in list(en.values()) + list(ar.values()))
    js = (PKG / "static" / "app.js").read_text()
    for key in {k for k in re.findall(r'say\("([a-z_0-9]+)"', js) if not k.endswith("_")}:
        assert key in en, key
    for key in set(re.findall(r'\bt\(lang, "([a-z_0-9]+)"\)', (PKG / "views.py").read_text())):
        assert key in en, key
    for v in ar.values():
        if re.search(r"[A-Za-z]{4,}", v):
            assert re.search(r"[\u0600-\u06FF]", v) or v == "English", v


def test_spec_words_on_the_page():
    spec = json.loads((ROOT / "robot" / "design" / "spec.json").read_text())
    lp = spec["brain"]["local_page"]
    en = json.loads((PKG / "i18n" / "en.json").read_text())
    for key, words in (("pair_this_phone", "pair this phone"), ("pair_a_new_phone", "pair a new phone"),
                       ("sign_out_every_phone", "sign out every phone")):
        assert en[key] == words
        assert f"'{words}'" in json.dumps(lp)


def test_arabic_page_is_right_to_left():
    async def t(rig):
        ar = (await Phone(rig).get("/", query="lang=ar")).raw.decode()
        assert '<html lang="ar" dir="rtl">' in ar
        ar2 = (await Phone(rig).get("/", extra=[("accept-language", "ar-SA,ar;q=0.9")])).raw.decode()
        assert '<html lang="ar" dir="rtl">' in ar2
        en = (await Phone(rig).get("/")).raw.decode()
        assert '<html lang="en" dir="ltr">' in en
    scenario(t)


def test_no_outside_resource_in_any_page():
    async def t(rig):
        pages = [(await Phone(rig).get("/")).raw.decode(), (await Phone(rig).get("/", query="lang=ar")).raw.decode()]
        a = await pair_first(rig)
        pages.append((await a.get("/")).raw.decode())
        for p in pages:
            for ref in re.findall(r'(?:src|href|action)="([^"]*)"', p):
                assert ref.startswith("/") and not ref.startswith("//"), ref
            assert "@import" not in p and "url(" not in p
        css = (PKG / "static" / "app.css").read_text()
        assert "url(" not in css and "@import" not in css and "@font-face" not in css
    scenario(t)


def test_names_are_escaped():
    async def t(rig):
        a = await pair_first(rig, "<b>x</b>")
        lst = (await a.get("/api/phones")).json
        assert lst[0]["name"] == "<b>x</b>"
        js = (PKG / "static" / "app.js").read_text()
        assert "innerHTML" not in js and "insertAdjacentHTML" not in js and "document.write" not in js
    scenario(t)
