"""Server-side HTML for the S1 screens (design section 6), English and Arabic, with the standard library only
(html.escape; no template library is in the robot lock). No outside resource of any kind; the only script and
style sheet are the package's own. The page never prints the certificate fingerprint (CH-09): it says where the
browser shows it. Every text comes from i18n/<lang>.json by key."""
from __future__ import annotations

import html
import json
from functools import lru_cache
from pathlib import Path

HERE = Path(__file__).resolve().parent
LANGS = ("en", "ar")


@lru_cache(maxsize=None)
def texts(lang: str) -> dict:
    return json.loads((HERE / "i18n" / f"{lang}.json").read_text(encoding="utf-8"))


def pick_lang(query: str | None, accept: str) -> str:
    if query in LANGS:
        return query
    first = (accept or "").split(",")[0].strip().lower()
    return "ar" if first.startswith("ar") else "en"


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def t(lang, key) -> str:
    return esc(texts(lang)[key])


def _facts(core, lang) -> str:
    from .routes import facts_of
    f = facts_of(core)
    unknown = t(lang, "unknown")
    name = esc(f["name"]) if f["name"] else unknown
    batt = f"{f['battery']}%" if f["battery"] is not None else unknown
    mode = t(lang, "mode_" + f["mode"]) if f["mode"] in ("product", "owner") else unknown
    return (f'<dl class="facts"><dt>{t(lang, "name")}</dt><dd id="f-name">{name}</dd>'
            f'<dt>{t(lang, "battery")}</dt><dd id="f-battery">{batt}</dd>'
            f'<dt>{t(lang, "mode")}</dt><dd id="f-mode">{mode}</dd></dl>')


def unpaired_body(core, lang) -> str:
    parts = ['<section id="unpaired">', _facts(core, lang)]
    if core.phones.damaged:
        parts.append(f'<p class="warn">{t(lang, "damaged")}</p>')
    if core.phones.count() == 0 and not core.phones.damaged:
        parts.append(f'<p id="timers-paused">{t(lang, "timers_paused")}</p>')
    parts.append(f'<button id="pair-start" type="button">{t(lang, "pair_this_phone")}</button>')
    parts.append('</section>')
    parts.append(f'''<section id="pairing" hidden>
<p id="https-warning" class="warn">{t(lang, "https_warning")}</p>
<p id="pair-wait">{t(lang, "pair_wait")}</p>
<ol>
<li id="step1">{t(lang, "step1")}</li>
<li id="step2">{t(lang, "step2")}
<p class="small" id="browser-taps">{t(lang, "browser_taps")}</p>
<label><input type="checkbox" id="fp-check"> {t(lang, "fingerprints_match")}</label></li>
<li id="step3" hidden>{t(lang, "step3")}
<form id="code-form" hidden>
<label>{t(lang, "code")} <input id="code" name="code" inputmode="numeric" autocomplete="one-time-code" maxlength="6" dir="ltr"></label>
<label>{t(lang, "phone_name")} <input id="phone-name" name="name" maxlength="32"></label>
<button type="submit">{t(lang, "send_code")}</button>
</form></li>
</ol>
<p id="pair-msg" role="status"></p>
<p id="pair-tag" class="tag" dir="ltr" hidden></p>
</section>''')
    return "\n".join(parts)


def _activity_lists(lang) -> str:
    """One list per place of /api/activity (review S1A-R101), what matters most first, each with its own button."""
    heads = (("kept", t(lang, "act_kept")), ("brain", t(lang, "act_brain")), ("attempts", t(lang, "act_attempts")),
             ("general", t(lang, "act_general")))
    return "\n".join(f'<h3>{h}</h3><ul id="act-{p}"></ul>'
                     f'<button id="older-{p}" type="button" hidden>{t(lang, "older")}</button>' for p, h in heads)


def paired_body(core, lang) -> str:
    return f'''<section id="home">
{_facts(core, lang)}
<p id="after-warning" class="warn">{t(lang, "after_pairing_warning")}</p>
<p id="mind-down" class="warn" hidden>{t(lang, "brain_down")}</p>
<div id="unlock-box"><button id="unlock-btn" type="button">{t(lang, "unlock")}</button>
<button id="lock-btn" type="button" hidden>{t(lang, "lock")}</button> <span id="unlock-state"></span></div>
<p id="presence-msg" class="warn" hidden>{t(lang, "hold_crown_to_confirm")}</p>
<section id="question-card" hidden><h2>{t(lang, "question")}</h2><p id="q-text"></p><p id="q-left"></p>
<button id="q-allow" type="button">{t(lang, "allow")}</button> <button id="q-deny" type="button">{t(lang, "deny")}</button></section>
<section id="notices-box"><h2>{t(lang, "notices")}</h2><ul id="notices"></ul>
<button id="notices-seen" type="button">{t(lang, "seen")}</button></section>
<section id="phones-box"><h2>{t(lang, "phones")}</h2><ul id="phones"></ul>
<div id="approvals"></div>
<button id="pair-new" type="button">{t(lang, "pair_a_new_phone")}</button>
<button id="sign-out-all" type="button">{t(lang, "sign_out_every_phone")}</button> <span class="small">({t(lang, "then_hold_crown")})</span>
<p class="small">{t(lang, "lost_phone_risk")}</p></section>
<section id="activity-box"><h2>{t(lang, "activity")}</h2>
{_activity_lists(lang)}</section>
</section>'''


def render_page(core, lang: str, paired: bool) -> str:
    other = "ar" if lang == "en" else "en"
    d = "rtl" if lang == "ar" else "ltr"
    body = paired_body(core, lang) if paired else unpaired_body(core, lang)
    return f'''<!doctype html>
<html lang="{lang}" dir="{d}">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{t(lang, "title")}</title><link rel="stylesheet" href="/static/app.css"></head>
<body data-paired="{"1" if paired else "0"}">
<header><h1>{t(lang, "title")}</h1><a id="lang-link" href="/?lang={other}">{t(lang, "language")}</a></header>
<noscript><p>{t(lang, "script_needed")}</p></noscript>
<main>
{body}
</main>
<script src="/static/app.js"></script>
</body></html>
'''
