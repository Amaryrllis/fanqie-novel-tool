from __future__ import annotations

import shlex
import subprocess
import posixpath
from dataclasses import dataclass
from pathlib import Path

from .archive import safe_folder_name
from .io import ensure_dir, write_text


@dataclass(frozen=True)
class ScheduleSpec:
    name: str
    cron: str
    workdir: str
    config_path: str
    python_path: str = "python3"
    archive_root: str = "archives"
    mode: str = "build"
    log_dir: str = "logs"


def cron_from_daily_at(value: str) -> str:
    hour_text, minute_text = value.strip().split(":", 1)
    hour = int(hour_text)
    minute = int(minute_text)
    if hour < 0 or hour > 23 or minute < 0 or minute > 59:
        raise ValueError("--daily-at 必须是 HH:MM，小时 0-23，分钟 0-59。")
    return f"{minute} {hour} * * *"


def render_cron_block(spec: ScheduleSpec) -> str:
    name = safe_folder_name(spec.name)
    workdir = shlex.quote(spec.workdir)
    python_path = shlex.quote(spec.python_path)
    config_path = shlex.quote(spec.config_path)
    archive_root = shlex.quote(spec.archive_root)
    log_file = shlex.quote(posixpath.join(spec.log_dir.replace("\\", "/"), f"{name}.log"))
    command = (
        f"cd {workdir} && mkdir -p {shlex.quote(spec.log_dir)} && "
        f"{python_path} -m noveltool {spec.mode} --config {config_path} "
        f"--archive-root {archive_root} >> {log_file} 2>&1"
    )
    return "\n".join(
        [
            f"# BEGIN novel-tool {name}",
            f"{spec.cron} {command}",
            f"# END novel-tool {name}",
            "",
        ]
    )


def write_schedule_file(spec: ScheduleSpec, schedule_dir: str | Path = "schedules") -> Path:
    target_dir = ensure_dir(schedule_dir)
    path = target_dir / f"{safe_folder_name(spec.name)}.cron"
    return write_text(path, render_cron_block(spec))


def _without_existing_block(text: str, name: str) -> str:
    safe_name = safe_folder_name(name)
    start = f"# BEGIN novel-tool {safe_name}"
    end = f"# END novel-tool {safe_name}"
    lines = text.splitlines()
    output: list[str] = []
    skipping = False
    for line in lines:
        if line.strip() == start:
            skipping = True
            continue
        if skipping and line.strip() == end:
            skipping = False
            continue
        if not skipping:
            output.append(line)
    return "\n".join(output).strip()


def install_cron(spec: ScheduleSpec) -> None:
    current = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    existing = current.stdout if current.returncode == 0 else ""
    merged = _without_existing_block(existing, spec.name)
    block = render_cron_block(spec).strip()
    final = f"{merged}\n\n{block}\n" if merged else f"{block}\n"
    subprocess.run(["crontab", "-"], input=final, text=True, check=True)


def remove_cron(name: str) -> None:
    current = subprocess.run(["crontab", "-l"], capture_output=True, text=True)
    if current.returncode != 0:
        return
    final = _without_existing_block(current.stdout, name)
    subprocess.run(["crontab", "-"], input=f"{final}\n" if final else "", text=True, check=True)
