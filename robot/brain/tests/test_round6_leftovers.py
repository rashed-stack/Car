"""Round 6, M601 (design/rev-c/round6/DESIGN-MIND.md section 7.3, plan check P17): when the disk fills up at the moment
a note (or any state file) is written, _atomic_write leaves no temp file holding the text, the old file is unchanged
and the original error is raised."""
import errno
import os

import pytest

from risha_brain import policy as P


def _leftovers(folder):
    return sorted(p.name for p in folder.iterdir() if ".tmp" in p.name)


def _disk_full(*_a, **_k):
    raise OSError(errno.ENOSPC, "No space left on device")


@pytest.mark.parametrize("where", ["write", "fsync"])
def test_m601_disk_full_leaves_no_temp_file(tmp_path, monkeypatch, where):
    target = tmp_path / "memory.md"
    P._atomic_write(target, "- old note\n")
    before = target.read_bytes()
    if where == "fsync":
        monkeypatch.setattr(P.os, "fsync", _disk_full)
    else:
        real_fdopen = os.fdopen

        def fdopen(fd, *a, **k):
            f = real_fdopen(fd, *a, **k)

            class Full:
                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    f.close()
                    return False

                def write(self, _data):
                    raise OSError(errno.ENOSPC, "No space left on device")

                def flush(self):
                    f.flush()

                def fileno(self):
                    return f.fileno()
            return Full()
        monkeypatch.setattr(P.os, "fdopen", fdopen)
    with pytest.raises(OSError) as e:
        P._atomic_write(target, "- Ana likes tea\n- 12 Elm Street is where Mia lives\n")
    assert e.value.errno == errno.ENOSPC
    assert _leftovers(tmp_path) == []
    assert target.read_bytes() == before


def test_m601_failed_cleanup_keeps_the_original_error(tmp_path, monkeypatch):
    target = tmp_path / "memory.md"
    monkeypatch.setattr(P.os, "fsync", _disk_full)

    def unlink(_p, *a, **k):
        raise PermissionError(errno.EACCES, "cannot remove")
    monkeypatch.setattr(P.os, "unlink", unlink)
    with pytest.raises(OSError) as e:
        P._atomic_write(target, "- a note\n")
    assert e.value.errno == errno.ENOSPC


def test_m601_normal_write_unchanged(tmp_path):
    target = tmp_path / "x.json"
    P._atomic_write(target, b"{}")
    assert target.read_bytes() == b"{}"
    assert _leftovers(tmp_path) == []
    assert (target.stat().st_mode & 0o777) == 0o600
