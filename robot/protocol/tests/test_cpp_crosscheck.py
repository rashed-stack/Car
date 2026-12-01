"""Compile the C++17 cross-check of the framing rules and run every frame vector through it."""
import os
import shutil
import subprocess

import pytest

from conftest import ROOT


@pytest.mark.skipif(shutil.which("g++") is None, reason="g++ not installed")
def test_cpp_framing_matches_every_frame_vector(tmp_path, vectors):
    exe = str(tmp_path / "crosscheck")
    src = os.path.join(ROOT, "tests", "cpp", "crosscheck.cpp")
    subprocess.run(["g++", "-std=c++17", "-O1", "-Wall", "-Wextra", "-Werror", "-fno-exceptions", "-o", exe, src], check=True)
    frames = [v for v in vectors["vectors"] if v["kind"] == "frame"]
    text = "".join("%s %s\n" % (v["hex"], v["raw_hex"]) for v in frames)
    out = subprocess.run([exe], input=text.encode(), stdout=subprocess.PIPE, check=True).stdout.decode().strip()
    assert out == "ok %d" % len(frames)
