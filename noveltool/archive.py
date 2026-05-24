from __future__ import annotations

import re
import shutil
import os
import stat
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .io import ensure_dir, write_text


@dataclass(frozen=True)
class ArchivePaths:
    archive_dir: Path
    run_dir: Path
    latest_dir: Path
    run_id: str


def make_run_id(now: datetime | None = None) -> str:
    value = now or datetime.now().astimezone()
    return value.strftime("%Y%m%d-%H%M%S")


def safe_folder_name(name: str) -> str:
    cleaned = name.strip().replace("《", "").replace("》", "")
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "-", cleaned)
    cleaned = re.sub(r"\s+", "-", cleaned)
    cleaned = re.sub(r"-{2,}", "-", cleaned).strip("-. ")
    return cleaned or "untitled-novel"


def resolve_archive_paths(
    archive_root: str | Path,
    novel_name: str,
    run_id: str | None = None,
) -> ArchivePaths:
    archive_dir = Path(archive_root) / safe_folder_name(novel_name)
    actual_run_id = run_id or make_run_id()
    return ArchivePaths(
        archive_dir=archive_dir,
        run_dir=archive_dir / "runs" / actual_run_id,
        latest_dir=archive_dir / "latest",
        run_id=actual_run_id,
    )


def sync_latest(paths: ArchivePaths) -> None:
    ensure_dir(paths.archive_dir)
    if paths.latest_dir.exists():
        shutil.rmtree(paths.latest_dir, onerror=_make_writable_and_retry)
    shutil.copytree(paths.run_dir, paths.latest_dir)
    write_text(paths.archive_dir / "latest-run.txt", f"{paths.run_id}\n")


def _make_writable_and_retry(function, path, _exc_info) -> None:
    os.chmod(path, stat.S_IWRITE)
    function(path)
