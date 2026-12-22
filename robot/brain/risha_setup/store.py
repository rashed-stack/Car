"""Atomic writes with a previous copy, and reads that fall back to it (design 1.5, 2.4).

Every file setupd writes goes through write_atomic: (1) with keep_prev, copy the current file to `.<name>.prev.tmp`,
fsync, rename to `<name>.prev`; (2) write `.<name>.tmp<pid>` (O_CREAT|O_EXCL, the given mode), fsync; (3) fchmod to
the planned mode; (4) rename over the file; (5) fsync the folder. Each step has a named fault point used only by
tests (the `fault=` argument; no environment switch exists). A PowerCut raised by a fault point is a power cut: the
process is gone, nothing is tidied (the temp file stays, as it would on the robot). Any other error removes the
temp file and raises; the old file stays."""
from __future__ import annotations

import errno
import json
import os
import re
import stat
from pathlib import Path

STEPS = ("prev_copy", "prev_rename", "tmp_write", "tmp_fsync", "rename", "dir_fsync")


class PowerCut(BaseException):
    """Raised by a test's fault point: the power went at this step."""


def _hit(fault, step, path):
    if fault is not None:
        fault(step, str(path))


def _fsync_dir(folder: Path) -> None:
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def _write_tmp(tmp: Path, data: bytes, mode: int, fault, step_write, step_fsync, path) -> None:
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, mode)
    try:
        _hit(fault, step_write, path)
        view = memoryview(data)
        while view:
            n = os.write(fd, view)
            view = view[n:]
        _hit(fault, step_fsync, path)
        os.fsync(fd)
        os.fchmod(fd, mode)
    finally:
        os.close(fd)


def read_plain(path) -> bytes:
    """A plain file's bytes. Never through a symbolic link, and never a wait: a FIFO, a folder or a device planted at
    a file's name is an OSError at once (re-check S1A-R110: a FIFO made the start hang)."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC)
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise OSError(errno.EINVAL, "not a plain file", str(path))
        with os.fdopen(os.dup(fd), "rb") as f:
            return f.read()
    finally:
        os.close(fd)


def write_atomic(path, data: bytes, mode: int = 0o600, keep_prev: bool = False, fault=None) -> None:
    path = Path(path)
    folder = path.parent
    if isinstance(data, str):
        data = data.encode("utf-8")
    tmp = folder / f".{path.name}.tmp{os.getpid()}"
    ptmp = folder / f".{path.name}.prev.tmp{os.getpid()}"
    try:
        if keep_prev and path.exists():
            old = read_plain(path)
            for p in (ptmp, tmp):
                if p.exists():
                    p.unlink()
            _write_tmp(ptmp, old, mode, fault, "prev_copy", "prev_copy", path)
            _hit(fault, "prev_rename", path)
            os.replace(ptmp, folder / f"{path.name}.prev")
        if tmp.exists():
            tmp.unlink()
        _write_tmp(tmp, data, mode, fault, "tmp_write", "tmp_fsync", path)
        _hit(fault, "rename", path)
        os.replace(tmp, path)
        _hit(fault, "dir_fsync", path)
        _fsync_dir(folder)
    except PowerCut:
        raise
    except BaseException:
        for p in (tmp, ptmp):
            try:
                p.unlink()
            except FileNotFoundError:
                pass
        raise


def remove_temps(folder) -> int:
    """Leftover temp files of a cut write are never read; start removes them (setupd is the only writer)."""
    n = 0
    for p in Path(folder).glob(".*.tmp*"):
        if re.search(r"\.tmp\d+$", p.name):
            try:
                p.unlink()
                n += 1
            except OSError:
                pass
    return n


def _load(path: Path, check):
    try:
        raw = read_plain(path)
        data = json.loads(raw.decode("utf-8"))
    except (OSError, ValueError, RecursionError, UnicodeDecodeError):
        return None
    if check is not None and not check(data):
        return None
    return data


def read_json(path, check=None):
    """-> (data, how): how is "ok", "prev" (the file was bad or missing and .prev was good), "absent" (neither file
    exists) or "bad" (a file exists and neither copy loads)."""
    path = Path(path)
    prev = path.with_name(path.name + ".prev")
    if not path.exists() and not prev.exists():
        return None, "absent"
    data = _load(path, check) if path.exists() else None
    if data is not None:
        return data, "ok"
    data = _load(prev, check) if prev.exists() else None
    if data is not None:
        return data, "prev"
    return None, "bad"


FOLDERS = ("tls",)                       # the only folder setupd keeps inside setup/
PUBLIC_FILES = {"cert.pem": 0o644}      # every other file setupd keeps is 0600, every folder 0700 (design 2.3)


BAD_NAME = re.compile(r"\.bad\d*$")      # what set_aside names a bad entry


def check_folder(folder) -> tuple:
    """Review S1A-11: at start, look at every entry of `setup/` (and of `setup/tls/`) without following links.
    -> (bad, fixed): `bad` names an entry that is a symbolic link, not a plain file (or the folder `tls`), one set aside
    by an earlier start, or not owned by this process (setupd then treats its store as DAMAGED); `fixed` lists (name, old mode) of files and folders whose mode
    was not the planned one and was put back (0600 for files, 0644 for the certificate, 0700 for folders)."""
    folder = Path(folder)
    bad, fixed = [], []
    uid = os.geteuid()

    def look(d: Path, prefix: str):
        try:
            names = sorted(os.listdir(d))
        except OSError:
            bad.append(prefix or ".")
            return
        for name in names:
            p = d / name
            try:
                st = os.lstat(p)
            except OSError:
                continue
            label = prefix + name
            plain = stat.S_ISDIR(st.st_mode) if label in FOLDERS else stat.S_ISREG(st.st_mode)
            if not plain or BAD_NAME.search(name):
                bad.append(label)
                continue
            if st.st_uid != uid:
                bad.append(label)
                continue
            want = 0o700 if stat.S_ISDIR(st.st_mode) else PUBLIC_FILES.get(name, 0o600)
            if stat.S_IMODE(st.st_mode) != want:
                os.chmod(p, want)                     # lstat said a plain file or folder
                fixed.append((label, stat.S_IMODE(st.st_mode)))
            if stat.S_ISDIR(st.st_mode) and not prefix:
                look(p, label + "/")
    look(folder, "")
    return bad, fixed


def set_aside(folder, bad) -> list:
    """Re-check S1A-R110: every bad entry `check_folder` named is renamed to `<name>.bad` in its own folder (a rename
    follows no link and opens nothing), so nothing that reads or writes the file of that name meets it. It stays in the
    folder, so every later start finds it and the store stays DAMAGED until a factory reset. The data root's `lock`
    is never moved. -> the names moved."""
    moved = []
    for label in bad:
        p = Path(folder) / label
        if label in (".", "lock") or label.endswith("/") or BAD_NAME.search(p.name):
            continue
        to = next(q for q in (p.with_name(f"{p.name}.bad{n or ''}") for n in range(1000)) if not os.path.lexists(q))
        try:
            os.rename(p, to)
            moved.append(label)
        except OSError:
            pass
    return moved


def ensure_dir(path, mode: int) -> Path:
    path = Path(path)
    if not path.is_dir():
        os.mkdir(path, mode)
    os.chmod(path, mode)
    return path


class History:
    """Numbered versions with times (design 2.3: policy/history/connectors.<UTC>.<n>.json; every version kept until
    a factory reset). S1 provides it; the table step (S2) uses it."""

    def __init__(self, folder, stem: str, clock, fault=None):
        self.folder, self.stem, self.clock, self.fault = Path(folder), stem, clock, fault

    def versions(self) -> list:
        out = []
        for p in self.folder.glob(f"{self.stem}.*.json"):
            m = re.fullmatch(re.escape(self.stem) + r"\.(\d{8}T\d{6}Z)\.(\d+)\.json", p.name)
            if m:
                out.append((int(m.group(2)), m.group(1), p))
        return sorted(out)

    def add(self, data: bytes) -> int:
        import datetime as _dt
        ensure_dir(self.folder, 0o700)
        n = (self.versions()[-1][0] + 1) if self.versions() else 1
        stamp = _dt.datetime.fromtimestamp(self.clock.wall(), _dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        write_atomic(self.folder / f"{self.stem}.{stamp}.{n}.json", data, 0o600, fault=self.fault)
        return n
