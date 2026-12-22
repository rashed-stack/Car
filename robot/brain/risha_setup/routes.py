"""ROUTES: the one declared route table (design 2.5) and its handlers. app.py builds the router from it and
nothing else; test_setup_requests checks the two are the same set. Access levels: PUBLIC, PAIR_START, ATTEMPT,
SESSION, UNLOCKED, FRESH, PRESENCE (2.5). Every POST route is FRESH or PRESENCE except POST_NOT_FRESH (2.8, DC05)."""
from __future__ import annotations

import asyncio
import re
from dataclasses import dataclass
from pathlib import Path

from starlette.responses import JSONResponse, Response

from . import config as C
from . import linkproto as L
from .checks import cookie_header
from .core import MindDown, MindRefused
from .audit import KEPT_PER_KIND, KINDS as AUDIT_KINDS, PAGE_LINES, PLACES
from .phones import name_problem
from . import views

HERE = Path(__file__).resolve().parent

PHONE = (("str", L.PHONE_RE, 10), True)
ANY_STR = lambda n: ("str", r"(?s)^.*$", n)   # noqa: E731


@dataclass(frozen=True)
class Route:
    method: str
    path: str
    access: str
    body: dict | None
    handler: object
    stage: str = "S1"


def j(obj, status=200):
    return JSONResponse(obj, status_code=status)


def ctx(request):
    return request.scope["risha"]


# ---------------------------------------------------------------- public
async def page(core, request):
    lang = views.pick_lang(request.query_params.get("lang"), request.headers.get("accept-language", ""))
    c = ctx(request)
    html = views.render_page(core, lang, paired=c["phone"] is not None)
    return Response(html, media_type="text/html; charset=utf-8")


STATIC = {"/static/app.js": ("static/app.js", "text/javascript; charset=utf-8"),
          "/static/app.css": ("static/app.css", "text/css; charset=utf-8"),
          "/i18n/en.json": ("i18n/en.json", "application/json; charset=utf-8"),
          "/i18n/ar.json": ("i18n/ar.json", "application/json; charset=utf-8")}


async def static(core, request):
    rel, mt = STATIC[request.url.path]
    return Response((HERE / rel).read_bytes(), media_type=mt)


def facts_of(core) -> dict:
    st = core.mind_status if core.mind_up else {}
    battery = st.get("battery")
    return {"name": st.get("name") if core.mind_up else None,
            "battery": battery if type(battery) is int else None,
            "mode": core.mode,
            "pair": not core.phones.damaged and core.phones.count() + len(core.phones.pending) < C.MAX_PHONES}


async def facts(core, request):
    return j(facts_of(core))


# ---------------------------------------------------------------- pairing
async def pair_start(core, request):
    c = ctx(request)
    status, out = core.pair_start(c["peer"])
    if status != 200:
        return j({"ok": False, "why": out}, status)
    a, cookie = out
    c["set_cookies"].append(cookie_header(C.PAIR_COOKIE, cookie, C.ATTEMPT_S))
    await core.flush()
    return j({"token": a.token, "state": "wait"})


async def pair_state(core, request):
    return j(core.attempt_view(ctx(request)["attempt"]))


async def pair_code(core, request):
    c = ctx(request)
    b = c["body"]
    t0 = core.clock.real()
    status, ans, cred = core.submit_code(c["attempt"], b["code"], b["name"], b["fingerprint_checked"])
    if cred:
        c["set_cookies"].append(cookie_header(C.COOKIE, cred, C.COOKIE_MAX_AGE))
        c["set_cookies"].append(cookie_header(C.PAIR_COOKIE, "", 0))
    await core.flush()
    # review S1A-06 (DS24): every answer to a code leaves no sooner than PAIR_CODE_FLOOR_S after it was taken, so
    # the time of the answer does not tell a counted wrong code (written and synced) from no live code
    c["release_slot"]()                      # review S1A-R108: the wait holds no slot a new visitor needs
    rest = C.PAIR_CODE_FLOOR_S - (core.clock.real() - t0)
    if rest > 0:
        await asyncio.sleep(rest)
    return j(ans, status)


async def pair_finish(core, request):
    c = ctx(request)
    status, ans, cred = core.finish(c["attempt"])
    if cred:
        c["set_cookies"].append(cookie_header(C.COOKIE, cred, C.COOKIE_MAX_AGE))
        c["set_cookies"].append(cookie_header(C.PAIR_COOKIE, "", 0))
    await core.flush()
    return j(ans, status)


# ---------------------------------------------------------------- session
async def session(core, request):
    c = ctx(request)
    p = c["phone"]
    pid = p["id"]
    now = core.clock.mono()
    mine = core.unlocked(pid)
    pres = core.presence if core.presence and core.presence["phone"] == pid else None
    await core.flush()
    return j({"phone": pid, "name": p["name"], "token": core.token_for(p["cred_sha256"]),
              "unlock": {"mine": mine, "left_s": int(core.deadline_mono - now) if mine else 0,
                         "fresh_left_s": max(0, int(C.FRESH_S - (now - core.unlocked_mono))) if mine else 0},
              "question": bool(mine and core.question is not None),
              "notices": len(core.notices_for(pid)), "mind": "up" if core.mind_up else "down",
              "presence": {"action": pres["action"], "left_s": max(0, int(pres["until"] - now))} if pres else None,
              "change": core.change_seq})


async def wait(core, request):
    try:
        since = int(request.query_params.get("since", "0"))
    except ValueError:
        since = 0
    changed = await core.wait_change(since, core.cfg.wait_s)
    return j({"changed": changed, "change": core.change_seq})


async def unlock(core, request):
    pid = ctx(request)["phone"]["id"]
    core.unlock(pid)
    brain = "down"
    try:
        r = await core.mind("unlock", phone=pid)
        brain = "up" if r.get("ok") else "refused"
    except MindDown:
        brain = "down"
    except MindRefused:
        brain = "refused"
    await core.flush()
    return j({"ok": True, "brain": brain, "left_s": C.UNLOCK_S})


async def lock(core, request):
    status, why = core.lock(ctx(request)["phone"]["id"])       # review S1A-04: the holder only
    await core.flush()
    if status != 200:
        return j({"ok": False, "why": why}, status)
    return j({"ok": True})


async def phones(core, request):
    me = ctx(request)["phone"]["id"]
    out = []
    for p in core.phones.entries():
        by = p.get("paired_by")
        byname = "crown" if by == "crown" else ((core.phones.by_id(by) or {}).get("name") or "a removed phone")
        out.append({"id": p["id"], "name": p["name"], "paired_at": p.get("paired_at"), "paired_by": byname,
                    "last_used": p.get("last_used"), "lapsed": bool(p.get("lapsed") or p.get("revoked")),
                    "this": p["id"] == me})
    return j(out)


async def phones_waiting(core, request):
    return j(core.waiting_for(ctx(request)["phone"]["id"]))


async def rename(core, request):
    c = ctx(request)
    me, b = c["phone"]["id"], c["body"]
    if b["phone"] != me and not core.fresh(me):                         # DS19: another phone needs FRESH
        return j({"ok": False, "why": "not_fresh"}, 403)
    if core.phones.by_id(b["phone"]) is None:
        return j({"ok": False, "why": "no_phone"}, 404)
    why = name_problem(b["name"], core.phones.names(exclude_id=b["phone"]))
    if why:
        return j({"ok": False, "why": why}, 400)
    core.phones.rename(b["phone"], b["name"])
    core.audit.record("phone_renamed", phone=b["phone"], by=me)
    core.bump("phones")
    return j({"ok": True})


async def pair_new(core, request):
    status, why = core.open_window(ctx(request)["phone"]["id"])
    await core.flush()
    if status != 200:
        return j({"ok": False, "why": why}, status)
    return j({"ok": True, "seconds": C.WINDOW_S})


async def approve(core, request):
    c = ctx(request)
    b = c["body"]
    status, ans = core.approve(c["phone"]["id"], b["attempt"], b["allow"], b.get("tag", ""))
    return j(ans, status)


async def remove(core, request):
    c = ctx(request)
    status, why = core.remove_phone(c["phone"]["id"], c["body"]["phone"])
    await core.flush()
    if status != 200:
        return j({"ok": False, "why": why}, status)
    return j({"ok": True})


async def sign_out_all(core, request):
    status, why = core.ask_presence(ctx(request)["phone"]["id"], "sign_out_all")
    await core.flush()
    if status != 202:
        return j({"ok": False, "why": why}, status)
    return j({"hold_crown": True}, 202)


async def question(core, request):
    pid = ctx(request)["phone"]["id"]
    try:
        r = await core.mind("question", phone=pid)
    except MindDown:
        return j({"ok": False, "why": "mind_down"}, 503)
    except MindRefused as e:
        return j({"ok": False, "why": e.code}, 409)
    return j(r.get("question"))


async def answer(core, request):
    c = ctx(request)
    pid, b = c["phone"]["id"], c["body"]
    try:
        await core.mind("answer", question=b["question"], allow=b["allow"], phone=pid)
        ok, why = True, None
    except MindDown:
        core.audit.record("answer_sent", question=b["question"], allow=b["allow"], phone=pid, ok=False,
                          why="mind_down")
        return j({"ok": False, "why": "mind_down"}, 503)
    except MindRefused as e:
        ok, why = False, e.code
    core.audit.record("answer_sent", question=b["question"], allow=b["allow"], phone=pid, ok=ok, why=why)
    return j({"ok": ok, "why": why}, 200 if ok else 409)


ISO = re.compile(L.ISO_RE)
PLACE_ID = re.compile(L.ISO_RE[:-1] + r"/([0-9]{1,9})$")          # a line's id: its time and its number in that time


async def activity(core, request):
    """The owner's activity list (attempts_logged), newest first. Each line has a `place`, and each place its own room
    in the answer, so no number of lines of one place moves a line of another off the page (S1A-01, S1A-R101):
    `kept` (wrong codes, lockouts, two devices on one code, phones, unlocks: nothing an unpaired device can repeat),
    `attempts` (what it can), `general` (refused requests, link, start and stop) and `brain`. The first answer holds
    the newest PAGE_LINES of each place and beside them the newest KEPT_PER_KIND of every kind of line (marked
    `pinned` when older than that run of newest lines). `group=pairing|general`, `place=` and `kind=` choose lines;
    `before=` pages back from a line's `id` (or a time). A query that is not understood is a 400, never the newest
    lines without a word (S1A-R111)."""
    q = request.query_params
    since, before, group, place, kind = (q.get(k) for k in ("since", "before", "group", "place", "kind"))
    at = PLACE_ID.fullmatch(before) if before is not None else None
    if ((since is not None and not ISO.fullmatch(since)) or (before is not None and not at and not ISO.fullmatch(before))
            or group not in (None, "pairing", "general") or place not in (None, "brain", *PLACES)
            or (kind is not None and kind not in AUDIT_KINDS)):
        return j({"ok": False, "why": "bad_query"}, 400)
    limit = (before.rsplit("/", 1)[0], int(before.rsplit("/", 1)[1])) if at else (before, -1)
    first = before is None and kind is None and group is None

    def chosen(g):
        for key, x in core.audit.page_lines(g):
            if ((since is None or key[0] > since) and (before is None or key < limit)
                    and (kind is None or x.get("kind") == kind) and (place is None or x["place"] == place)):
                yield x

    def room(lines):
        """The newest PAGE_LINES and, in a first answer, the newest KEPT_PER_KIND of each kind."""
        got, n = [], {}
        for i, x in enumerate(lines):
            n[x.get("kind")] = n.get(x.get("kind"), 0) + 1
            if i < PAGE_LINES:
                got.append(x)
            elif first and n[x.get("kind")] <= KEPT_PER_KIND:
                got.append(dict(x, pinned=True))
        return got
    out = []
    if group == "pairing":
        out += list(chosen("pairing"))[:PAGE_LINES]
    elif group is None and place in (None, "kept", "attempts"):
        lines = list(chosen("pairing"))
        for p in ("kept", "attempts"):
            out += room([x for x in lines if x["place"] == p])
    if group in (None, "general") and place in (None, "general"):
        out += room(chosen("general"))
    if group in (None, "general") and place in (None, "brain") and core.mind_up and before is None and kind is None:
        try:
            args = {"limit": PAGE_LINES}
            if since:
                args["since"] = since
            r = await core.mind("audit", **args)
            brain = [dict(x, source="brain", group="general", place="brain") for x in (r.get("lines") or [])
                     if isinstance(x, dict)]
            brain.sort(key=lambda x: str(x.get("ts", "")), reverse=True)
            out += brain[:PAGE_LINES]
        except (MindDown, MindRefused):
            pass
    out.sort(key=lambda x: str(x.get("ts", "")), reverse=True)
    return j(out)


async def notices(core, request):
    return j(core.notices_for(ctx(request)["phone"]["id"]))


async def notices_seen(core, request):
    c = ctx(request)
    pid, upto = c["phone"]["id"], c["body"]["upto"]
    seq = max([n.get("seq", 0) for n in core.notices_for(pid) if n["ts"] <= upto] + [0])
    core.phones.mark_told(pid, seq, upto)
    return j({"ok": True})


ROUTES = (
    Route("GET", "/", "PUBLIC", None, page),
    Route("GET", "/static/app.js", "PUBLIC", None, static),
    Route("GET", "/static/app.css", "PUBLIC", None, static),
    Route("GET", "/i18n/en.json", "PUBLIC", None, static),
    Route("GET", "/i18n/ar.json", "PUBLIC", None, static),
    Route("GET", "/api/facts", "PUBLIC", None, facts),
    Route("POST", "/api/pair/start", "PAIR_START", {}, pair_start),
    Route("GET", "/api/pair/state", "ATTEMPT", None, pair_state),
    Route("POST", "/api/pair/code", "ATTEMPT", {"code": (ANY_STR(16), True), "name": (ANY_STR(128), True),
                                                "fingerprint_checked": (("bool",), True)}, pair_code),
    Route("POST", "/api/pair/finish", "ATTEMPT", {}, pair_finish),
    Route("GET", "/api/session", "SESSION", None, session),
    Route("GET", "/api/wait", "SESSION", None, wait),
    Route("POST", "/api/unlock", "SESSION", {}, unlock),
    Route("POST", "/api/lock", "SESSION", {}, lock),
    Route("GET", "/api/phones", "SESSION", None, phones),
    Route("GET", "/api/phones/waiting", "UNLOCKED", None, phones_waiting),
    Route("POST", "/api/phones/rename", "SESSION", {"phone": PHONE, "name": (ANY_STR(128), True)}, rename),
    Route("POST", "/api/phones/pair-new", "FRESH", {}, pair_new),
    Route("POST", "/api/phones/approve", "UNLOCKED", {"attempt": (("str", r"^a_[0-9a-f]{8}$", 10), True),
                                                     "allow": (("bool",), True), "tag": (ANY_STR(8), False)},
          approve),
    Route("POST", "/api/phones/remove", "FRESH", {"phone": PHONE}, remove),
    Route("POST", "/api/phones/sign-out-all", "PRESENCE", {"confirm": (("const", True), True)}, sign_out_all),
    Route("GET", "/api/question", "UNLOCKED", None, question),
    Route("POST", "/api/question/answer", "UNLOCKED", {"question": (("str", L.QUESTION_RE, 16), True),
                                                      "allow": (("bool",), True)}, answer),
    Route("GET", "/api/activity", "SESSION", None, activity),
    Route("GET", "/api/notices", "SESSION", None, notices),
    Route("POST", "/api/notices/seen", "SESSION", {"upto": (("str", L.ISO_RE, 40), True)}, notices_seen),
)

# 2.8 (DC05): every POST route is FRESH or PRESENCE except these
POST_NOT_FRESH = frozenset(("/api/pair/start", "/api/pair/code", "/api/pair/finish", "/api/unlock", "/api/lock",
                            "/api/question/answer", "/api/phones/approve", "/api/phones/rename",
                            "/api/notices/seen"))
