"""Every media file in the repository is in the asset register (HUB-021)."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]
REGISTER = ROOT / "docs" / "assets" / "README.md"
MEDIA = {
    ".avif",
    ".gif",
    ".jpeg",
    ".jpg",
    ".mp3",
    ".mp4",
    ".png",
    ".svg",
    ".wav",
    ".webm",
    ".webp",
}
ROW = re.compile(r"^\|\s*\[[^\]]+\]\(([^)\s]+)\)")


def _is_media(path: str) -> bool:
    return Path(path).suffix.lower() in MEDIA


def _media_files() -> set[Path]:
    if shutil.which("git") is None or not (ROOT / ".git").exists():
        pytest.skip("needs a Git checkout")
    listed = subprocess.run(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout.decode()
    return {
        (ROOT / name).resolve()
        for name in listed.split("\0")
        if name and _is_media(name) and (ROOT / name).is_file()
    }


def _registered() -> set[Path]:
    rows = (ROW.match(line) for line in REGISTER.read_text("utf-8").splitlines())
    return {
        (REGISTER.parent / row.group(1)).resolve()
        for row in rows
        if row and _is_media(row.group(1))
    }


def test_every_media_file_is_registered() -> None:
    missing = sorted(
        p.relative_to(ROOT).as_posix() for p in _media_files() - _registered()
    )
    assert not missing, f"Add these files to docs/assets/README.md: {missing}"


def test_every_registered_file_exists() -> None:
    gone = sorted(os.path.relpath(p, ROOT) for p in _registered() if not p.is_file())
    assert not gone, f"Remove or fix these rows in docs/assets/README.md: {gone}"
