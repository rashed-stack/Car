"""The phone store (design 2.6, 1.5, CH-32, CH-33, DS05, DS10, DS11, DS12).

`setup/phones.json` (with `.prev`) holds at most 4 entries; each holds only the SHA-256 of its credential. The
revoked list `setup/revoked.json` (append-only, hashes only) is written BEFORE the store at every remove, sign-out
and lapse, and every lookup and the `.prev` fallback refuse a revoked hash: an entry that comes back from `.prev`
with a revoked hash keeps its place (so the robot never falls back to the open first-phone pairing) but can never
sign in. A store that fails to load with its `.prev` is DAMAGED, never empty (CH-07).

A new pairing is PENDING (in memory) until the new phone's first request with its cookie within 60 s; only then is
it audited `pair_ok` (synced) and written (DS12, 1.5). Notices of new phones are derived from the store: every
entry has a `paired_seq`; every phone keeps `told_upto`, the highest `paired_seq` it was told about (DS10). The
sequence number is used in place of the wall time so a clock set back cannot hide a notice."""
from __future__ import annotations

import base64
import datetime as _dt
import hashlib
import hmac
import json
import math
import re
import secrets
import unicodedata

from . import config as C
from . import store

BAD_CATEGORIES = ("Cc", "Cf", "Cn", "Co", "Cs", "Zl", "Zp")      # Cn: unassigned, so shown as anything or nothing
# Unicode's Default_Ignorable_Code_Point property (DerivedCoreProperties.txt; the standard library has no lookup for
# it): characters that show as nothing, the Hangul fillers U+3164, U+115F, U+1160 and U+FFA0 among them; and the
# braille blank U+2800, which shows as a space but is not one (review S1A-05). Re-check S1A-R105 added others that
# show as nothing: the null note head U+1D159, the Khitan filler U+16FE4, the Egyptian marks U+13430 to U+13455, and the
# stand-ins U+FFFC and U+FFFD.
INVISIBLE = re.compile("[\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u202a-\u202e"
                       "\u2060-\u206f\u2800\u3164\ufe00-\ufe0f\ufeff\uffa0\ufff0-\ufff8\ufffc\ufffd\U00013430-\U00013455\U00016fe4\U0001bca0-\U0001bca3"
                       "\U0001d159\U0001d173-\U0001d17a\U000e0000-\U000e0fff]")


# Re-check S1A-R105: letters of other alphabets drawn like a Latin one, and the Latin characters drawn alike, each
# taken as one letter when two names are compared (name_key).
LOOKALIKE = str.maketrans(dict(zip(
    "\u0410\u0412\u0415\u041a\u041c\u041d\u041e\u0420\u0421\u0422\u0423\u0425\u0406\u0405\u0408\u04ae\u051a\u051c"
    "\u0430\u0435\u043e\u0440\u0441\u0443\u0445\u0456\u0455\u0458\u04bb\u0501\u051b\u051d\u04cf\u043a"
    "\u0391\u0392\u0395\u0396\u0397\u0399\u039a\u039c\u039d\u039f\u03a1\u03a4\u03a5\u03a7"
    "\u03bf\u03bd\u03b9\u03b1\u03c1\u03c5\u03ba\u03c7\u03f2\u03f3"
    "Il1|0\u06a9\u06c1",
    "ABEKMHOPCTYXISJYQW" "aeopcyxisjhdqwik" "ABEZHIKMNOPTYX" "oviapukxcj" "iiiio\u0643\u0647"))
    | {"\u0640": ""}                                         # the Arabic stretching line, which is no letter
    # S1A-R203: letters drawn like "O" in alphabets that may stand beside Latin letters (Hebrew samekh, Malayalam TTHA,
    # Myanmar WA, Ethiopic pharyngeal A, the Chinese zero), every apostrophe and hyphen, two more forms of the heh, and
    # the Lisu letters, which are Latin capitals in all but name
    | dict.fromkeys(map(ord, "\u05e1\u0d20\u101d\u12d0\u3007"), "o")
    | dict.fromkeys(map(ord, "\u2018\u2019\u201b\u02b9\u02bb\u02bc\u02bd\u02c8\u2032\u05f3\ua78c`"), "'")
    | dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2015\u2212\u05be"), "-")
    | dict.fromkeys(map(ord, "\u06be\u06d5"), "\u0647")
    | {0xa4d0 + i: c for i, c in enumerate("BP?DT?GK?JC?ZF?MNLSR??VH??WXY?A?E?IOU") if c != "?"})
# Alphabets a name may use beside Latin letters. A few of their letters and digits are drawn like a Latin letter: those
# known are folded (LOOKALIKE, BESIDE_LATIN), the rest is a written limit (design 1.7). Any other pair is refused.
MIXABLE = frozenset(("ARABIC", "HEBREW", "CJK", "HIRAGANA", "KATAKANA", "KATAKANA-HIRAGANA", "HANGUL", "BOPOMOFO",
                     "IDEOGRAPHIC", "DEVANAGARI", "BENGALI", "GURMUKHI", "GUJARATI", "TAMIL", "TELUGU", "KANNADA",
                     "MALAYALAM", "SINHALA", "THAI", "LAO", "TIBETAN", "MYANMAR", "KHMER", "ETHIOPIC", "SYRIAC",
                     "THAANA", "MODIFIER"))


def alphabets(name: str) -> set:
    """The alphabets of the name's letters that may not be mixed with each other: the first word of each letter's
    Unicode name (the standard library has no script lookup), those of MIXABLE left out."""
    return {unicodedata.name(ch, "?").split(" ")[0] for ch in unicodedata.normalize("NFKC", name)
            if unicodedata.category(ch).startswith("L")} - MIXABLE


# S1A-R203: signs that look like a Latin letter only where they stand next to one: the Arabic five (Arabic and Persian)
# and the lone heh like "o", the alef like "l". Elsewhere they are what they are.
BESIDE_LATIN = {"\u0665": "o", "\u06f5": "o", "\u0647": "o", "\u0627": "i"}


def _latin(ch: str) -> bool:
    return unicodedata.category(ch).startswith("L") and unicodedata.name(ch, "").startswith("LATIN ")


def as_drawn(name: str) -> str:
    """The name with what is drawn alike by its place made one (S1A-R203): the Persian yeh is the Arabic yeh at the
    start and in the middle of a word and the dotless one at its end, as it is drawn; every digit of every alphabet is
    the plain digit; and BESIDE_LATIN."""
    out = []
    for i, ch in enumerate(name):
        if ch in BESIDE_LATIN and (_latin(name[i - 1:i] or " ") or _latin(name[i + 1:i + 2] or " ")):
            ch = BESIDE_LATIN[ch]
        elif ch == "\u06cc":
            after = next((c for c in name[i + 1:] if not unicodedata.category(c).startswith("M")), " ")
            joined = after != "\u0621" and unicodedata.name(after, "").startswith(("ARABIC LETTER", "ARABIC TATWEEL"))
            ch = "\u064a" if joined else "\u0649"
        elif unicodedata.category(ch) == "Nd":
            ch = str(unicodedata.decimal(ch))
        out.append(ch)
    return "".join(out)


def iso(t: float) -> str:
    return _dt.datetime.fromtimestamp(t, _dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def cred_hash(value: str) -> str:
    return hashlib.sha256(value.encode("ascii", "replace")).hexdigest()


def new_credential() -> str:
    """32 random bytes, base64url without padding: 43 characters."""
    return base64.urlsafe_b64encode(secrets.token_bytes(32)).rstrip(b"=").decode("ascii")


def clean_name(name: str) -> str:
    """The name as stored and shown: NFC, every run of space separators (category Zs, the no-break space and the
    ideographic space among them) made one plain space, no space at either end (review S1A-05)."""
    n = unicodedata.normalize("NFC", name)
    out, space = [], False
    for ch in n:
        if unicodedata.category(ch) == "Zs":
            space = True
            continue
        if space and out:
            out.append(" ")
        space = False
        out.append(ch)
    return "".join(out)


def name_key(name: str) -> str:
    """What two names are compared on: the cleaned name, NFKC (so a full-width or other compatibility look-alike
    is the same name), look-alike letters made one (LOOKALIKE: a Cyrillic or Greek letter drawn like a Latin one is
    that letter, "I", "l", "1" and "|" are one, "0" and "O" are one; as_drawn), case folded, a second dot over an "i"
    or a "j" left out, a hamza over either yeh one, NFKC again."""
    n = unicodedata.normalize("NFKC", clean_name(name).replace("\u00b4", "'"))
    n = re.sub("(?<=[ij])\u0307+", "", as_drawn(n).translate(LOOKALIKE).casefold())
    return unicodedata.normalize("NFKC", n.replace("\u0649\u0654", "\u0626"))


def name_problem(name, others=()) -> str | None:
    """Design 2.7 (DS06), made stricter by review S1A-05: after clean_name, 1 to 32 characters; no character of the
    categories Cc, Cf, Cn, Co, Cs, Zl, Zp and no invisible character; not starting with a combining mark; not mixing
    Latin, Cyrillic, Greek or another alphabet with look-alike letters (S1A-R105); not blank; not equal to a paired phone's name compared on name_key."""
    if type(name) is not str:
        return "name_type"
    n = clean_name(name)
    if name and not n:
        return "name_blank"
    if not 1 <= len(n) <= 32:
        return "name_length"
    if any(unicodedata.category(ch) in BAD_CATEGORIES for ch in n) or INVISIBLE.search(n):
        return "name_characters"
    if unicodedata.category(n[0]).startswith("M"):
        return "name_characters"
    if len(alphabets(n)) > 1:
        return "name_mixed"
    if not n.strip():
        return "name_blank"
    key = name_key(n)
    if any(key == name_key(o) for o in others):
        return "name_taken"
    return None


def _store_ok(d) -> bool:
    if not isinstance(d, dict) or d.get("format") != 1 or not isinstance(d.get("phones"), list):
        return False
    if len(d["phones"]) > C.MAX_PHONES:
        return False
    for p in d["phones"]:
        if not isinstance(p, dict) or not isinstance(p.get("id"), str) or not isinstance(p.get("name"), str):
            return False
        if not isinstance(p.get("cred_sha256"), str) or not isinstance(p.get("paired_seq"), int):
            return False
        c = p.get("last_used_counted", 0)              # review S1A-12: Infinity or NaN would never lapse
        if type(c) not in (int, float) or not math.isfinite(c) or c < 0:
            return False
    return True


def _revoked_ok(d) -> bool:
    return isinstance(d, dict) and isinstance(d.get("revoked"), list) and all(isinstance(x, str) for x in d["revoked"])


class Pending:
    def __init__(self, entry: dict, cred: str, created_mono: float, attempt_id: str):
        self.entry, self.cred, self.created_mono, self.attempt_id = entry, cred, created_mono, attempt_id
        self.cred_sha = cred_hash(cred)


class PhoneStore:
    def __init__(self, folder, clock, lapse_counted, audit, fault=None):
        self.folder = folder
        self.path = folder / "phones.json"
        self.revoked_path = folder / "revoked.json"
        self.clock, self.audit, self.fault = clock, audit, fault
        self.lapse_counted = lapse_counted          # a function: the lapse clock's counted() (set after start)
        self.pending: dict = {}                     # cred_sha -> Pending
        self.rotate: dict = {}                      # phone id -> new credential to deliver (sign out every phone)
        self.marker_path = folder / "paired_once"
        self.damaged = False
        rev, rhow = store.read_json(self.revoked_path, _revoked_ok)
        self.revoked = set(rev["revoked"]) if rev else set()
        paired_once = self.marker_path.exists() or self.marker_path.is_symlink()
        # review S1A-07: once a phone was paired, the revoked list exists (written with the marker); its absence
        # then means it was lost, never "nothing was revoked"
        revoked_lost = rhow == "bad" or (rhow == "absent" and paired_once)
        data, how = store.read_json(self.path, _store_ok)
        why = None
        if how == "bad":
            why = "unreadable"
        elif how == "prev" and (revoked_lost or rhow == "absent"):
            why = "prev_without_revoked_list"
        elif paired_once and (how == "absent" or not data["phones"]):
            why = "paired_before_store_gone"            # S1A-07: never the open first-phone pairing again
        if why:
            self.damaged = True
            self.phones = []
            audit.record("store_damaged", file="phones.json", why=why)
            return
        if how == "prev":
            audit.record("store_fallback", file="phones.json")
        self.phones = list(data["phones"]) if data else []
        for p in self.phones:                       # DS11: .prev never brings back a revoked credential
            if p.get("cred_sha256") and p["cred_sha256"] in self.revoked:
                p["cred_sha256"] = ""
                p["revoked"] = True
        if self.phones and not paired_once:         # a cut between the first store write and the marker
            self._mark_paired_once()

    def _mark_paired_once(self) -> None:
        """S1A-07: after the first pairing is in the store, the revoked list (empty) and the marker `paired_once`
        are written; only a factory reset removes them. With the marker, a missing or empty store is DAMAGED."""
        if not self.revoked_path.exists():
            store.write_atomic(self.revoked_path, json.dumps({"revoked": sorted(self.revoked)}).encode(), 0o600,
                               keep_prev=True, fault=self.fault)
        store.write_atomic(self.marker_path, json.dumps({"format": 1, "paired_at": iso(self.clock.wall())}).encode(),
                           0o600, fault=self.fault)

    # ---- reading
    def entries(self) -> list:
        return list(self.phones)

    def count(self) -> int:
        return len(self.phones)

    def by_id(self, pid):
        return next((p for p in self.phones if p["id"] == pid), None)

    def max_counted(self) -> float:
        return max((float(p.get("last_used_counted", 0)) for p in self.phones), default=0.0)

    def lookup(self, cred: str | None):
        """-> ("phone", entry) | ("pending", Pending) | (None, None). Constant-time compares over every entry."""
        if not cred or self.damaged or len(cred) > 64:
            return None, None
        h = cred_hash(cred)
        found = None
        for p in self.phones:
            stored = p.get("cred_sha256") or ""
            if hmac.compare_digest(stored.encode(), h.encode()) and stored and h not in self.revoked:
                found = ("phone", p)
        if found:
            return found
        for sha, pend in list(self.pending.items()):
            if hmac.compare_digest(sha.encode(), h.encode()) and h not in self.revoked:
                return "pending", pend
        return None, None

    def is_lapsed(self, p) -> bool:
        return (self.lapse_counted() - float(p.get("last_used_counted", 0))) > C.SESSION_IDLE_DAYS * 86400

    def names(self, exclude_id=None) -> list:
        return [p["name"] for p in self.phones if p["id"] != exclude_id]

    # ---- writing
    def _save(self) -> None:
        data = {"format": 1, "phones": self.phones}
        store.write_atomic(self.path, json.dumps(data, ensure_ascii=False, sort_keys=True).encode(), 0o600,
                           keep_prev=True, fault=self.fault)

    def _revoke(self, hashes) -> None:
        new = [h for h in hashes if h and h not in self.revoked]
        if not new:
            return
        self.revoked.update(new)
        store.write_atomic(self.revoked_path, json.dumps({"revoked": sorted(self.revoked)}).encode(), 0o600,
                           keep_prev=True, fault=self.fault)

    def new_id(self) -> str:
        while True:
            pid = "p_" + secrets.token_hex(4)
            if not self.by_id(pid):
                return pid

    def add_pending(self, name: str, paired_by: str, attempt_id: str) -> Pending:
        cred = new_credential()
        seq = max((int(p.get("paired_seq", 0)) for p in self.phones), default=0) + 1
        wall = self.clock.wall()
        entry = {"id": self.new_id(), "name": clean_name(name), "cred_sha256": cred_hash(cred),
                 "paired_at": iso(wall), "paired_by": paired_by, "paired_seq": seq, "last_used": iso(wall),
                 "last_used_counted": self.lapse_counted(), "told_upto": seq, "seen_upto": ""}
        pend = Pending(entry, cred, self.clock.mono(), attempt_id)
        self.pending[pend.cred_sha] = pend
        return pend

    def confirm_pending(self, pend: Pending) -> dict:
        """1.5: the audit line pair_ok (synced) first, then the store."""
        self.pending.pop(pend.cred_sha, None)
        if self.count() >= C.MAX_PHONES:
            raise ValueError("full")
        self.audit.record_sync("pair_ok", phone=pend.entry["id"], name_len=len(pend.entry["name"]),
                               by=pend.entry["paired_by"])
        self.phones.append(pend.entry)
        self._save()
        if not self.marker_path.exists():
            self._mark_paired_once()
        return pend.entry

    def drop_pending(self, pend: Pending, why: str) -> None:
        if self.pending.pop(pend.cred_sha, None) is not None:
            self.audit.record("pair_pending_dropped", why=why, attempt=pend.attempt_id)

    def touch(self, p) -> bool:
        """Write last_used at most once an hour per phone; True when written (the answer then renews the cookie)."""
        now = self.lapse_counted()
        if now - float(p.get("last_used_counted", 0)) < C.LAST_USED_WRITE_S:
            return False
        p["last_used"] = iso(self.clock.wall())
        p["last_used_counted"] = now
        self._save()
        return True

    def lapse(self, p) -> None:
        """CH-33: the entry stays, marked lapsed, its credential hash cleared and revoked first."""
        self._revoke([p.get("cred_sha256")])
        p["cred_sha256"] = ""
        p["lapsed"] = True
        self._save()
        self.rotate.pop(p["id"], None)

    def remove(self, pid: str) -> dict:
        p = self.by_id(pid)
        self._revoke([p.get("cred_sha256")])
        self.phones = [x for x in self.phones if x["id"] != pid]
        self._save()
        self.rotate.pop(pid, None)
        return p

    def sign_out_others(self, keep_id: str) -> list:
        """CH-03: every other entry goes at once (revoked first); the tapping phone gets a new credential, delivered
        on its next request (deliver_rotation), when its old one is revoked. Returns the removed ids."""
        others = [p for p in self.phones if p["id"] != keep_id]
        self._revoke([p.get("cred_sha256") for p in others])
        self.phones = [p for p in self.phones if p["id"] == keep_id]
        self._save()
        self.rotate = {keep_id: new_credential()}
        return [p["id"] for p in others]

    def deliver_rotation(self, p) -> str | None:
        cred = self.rotate.pop(p["id"], None)
        if cred is None:
            return None
        old = p.get("cred_sha256")
        self._revoke([old])
        p["cred_sha256"] = cred_hash(cred)
        self._save()
        return cred

    def rename(self, pid: str, name: str) -> None:
        self.by_id(pid)["name"] = clean_name(name)
        self._save()

    def mark_told(self, pid: str, upto_seq: int, seen_upto: str | None = None) -> None:
        p = self.by_id(pid)
        changed = False
        if upto_seq > int(p.get("told_upto", 0)):
            p["told_upto"] = upto_seq
            changed = True
        if seen_upto is not None and seen_upto > (p.get("seen_upto") or ""):
            p["seen_upto"] = seen_upto
            changed = True
        if changed:
            self._save()

    def untold(self, pid: str) -> list:
        """The new-phone notices this phone has not been told about, derived from the store (DS10)."""
        me = self.by_id(pid)
        upto = int(me.get("told_upto", 0))
        out = []
        for p in sorted(self.phones, key=lambda x: x["paired_seq"]):
            if p["paired_seq"] > upto and p["id"] != pid:
                by = self.by_id(p["paired_by"])
                out.append({"kind": "phone_paired", "seq": p["paired_seq"], "name": p["name"],
                            "paired_at": p["paired_at"],
                            "by": "crown" if p["paired_by"] == "crown" else (by["name"] if by else p["paired_by"])})
        return out
