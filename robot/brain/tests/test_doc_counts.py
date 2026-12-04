"""Review B22: the documented test count comes from a run, and a stale figure is caught."""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import doc_counts  # noqa: E402

LOG = "....\n========== 3 failed, 510 passed in 48.96s ==========\n"


def _docs(tmp_path, figure):
    for n in doc_counts.DOCS:
        (tmp_path / n).write_text(f"intro\nSuite: <!-- suite-count -->{figure}<!-- /suite-count -->\nend\n")


def test_b22_figure_is_read_from_the_summary_line():
    assert doc_counts.figure_from_log(LOG, "2026-12-04") == "3 failed, 510 passed in 49 s (2026-12-04)"


def test_b22_check_fails_on_a_planted_stale_figure_and_passes_after_write(tmp_path):
    _docs(tmp_path, "508 passed in 49 s (2026-12-03)")            # planted stale figure
    log = tmp_path / "run.txt"
    log.write_text(LOG)
    args = ["--log", str(log), "--root", str(tmp_path), "--date", "2026-12-04"]
    assert doc_counts.main(args + ["--check"]) == 1
    assert doc_counts.main(args) == 0
    assert doc_counts.main(args + ["--check"]) == 0
    assert "intro\nSuite: <!-- suite-count -->3 failed, 510 passed in 49 s (2026-12-04)" in (tmp_path / "README.md").read_text()


def test_b22_a_document_without_the_marker_fails_the_check(tmp_path):
    _docs(tmp_path, "3 failed, 510 passed in 49 s (2026-12-04)")
    (tmp_path / "VERIFICATION.md").write_text("508 tests passed\n")
    log = tmp_path / "run.txt"
    log.write_text(LOG)
    assert doc_counts.main(["--log", str(log), "--root", str(tmp_path), "--check"]) == 1


def test_b22_the_shipped_documents_carry_the_marker():
    for n in doc_counts.DOCS:
        assert doc_counts.MARK.search((ROOT / n).read_text(encoding="utf-8")), f"{n} has no suite-count marker"
