from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from .archive import ArchivePaths, resolve_archive_paths, sync_latest
from .emailer import EmailConfigError, email_config_from_mapping, send_pipeline_email
from .io import write_json
from .pipeline import build_project, scout_only
from .scheduler import (
    ScheduleSpec,
    cron_from_daily_at,
    install_cron,
    remove_cron,
    render_cron_block,
    write_schedule_file,
)


def _add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--output", help="输出目录；不传则写入 archives/<小说名>/runs/<时间戳>")
    parser.add_argument("--archive-root", help="档案区根目录")
    parser.add_argument("--novel-name", help="小说名；用于档案区文件夹命名")
    parser.add_argument("--run-id", help="本次运行编号；默认使用当前时间")
    parser.add_argument("--no-latest", action="store_true", help="不更新 latest 目录")
    parser.add_argument("--config", help="JSON 配置文件，会覆盖命令行默认值")
    parser.add_argument("--rank-url", default="https://fanqienovel.com/rank", help="番茄榜单 URL")
    parser.add_argument("--top-n", type=int, default=10, help="抓取前 N 本")
    parser.add_argument("--offline", action="store_true", help="使用离线样例数据")
    parser.add_argument("--email-to", help="生成完成后发送到指定邮箱，多个邮箱用逗号分隔")
    parser.add_argument("--email-subject", help="邮件主题")
    parser.add_argument("--email-no-zip", action="store_true", help="只发送摘要，不附带生成目录 zip")
    parser.add_argument("--email-max-mb", type=int, help="zip 附件最大 MB，默认 20")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="novel-tool", description="番茄榜单拆书与小说生产工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    build = subparsers.add_parser("build", help="手动抓榜、拆书、生成20章计划、章节包和投稿材料")
    _add_common_args(build)
    build.add_argument("--project-name", default="旧城灯约", help="项目名")
    build.add_argument("--genre-lane", default="都市怪谈高武", help="题材赛道")
    build.add_argument("--audience", default="番茄读者，偏规则怪谈、组织任务、轻群像", help="目标读者")
    build.add_argument("--chapters", type=int, default=20, help="章节数")
    build.add_argument("--target-words", type=int, default=200000, help="目标总字数")
    build.add_argument("--write-chapters", action="store_true", help="生成前 N 章写作包或正文")
    build.add_argument("--draft-mode", choices=["packet", "llm"], default="packet", help="章节生成模式")

    scout = subparsers.add_parser("scout", help="手动抓榜并生成拆书报告")
    _add_common_args(scout)

    schedule = subparsers.add_parser("schedule", help="生成或安装 Ubuntu cron 定时任务")
    schedule_subparsers = schedule.add_subparsers(dest="schedule_command", required=True)

    create = schedule_subparsers.add_parser("create", help="创建定时任务配置")
    create.add_argument("--name", required=True, help="定时任务名称")
    create.add_argument("--config", required=True, help="定时运行使用的 JSON 配置文件")
    create.add_argument("--workdir", default=".", help="部署目录，cron 会先 cd 到这里")
    create.add_argument("--python", default=sys.executable or "python3", help="Python 可执行文件")
    create.add_argument("--archive-root", default="archives", help="定时输出档案区")
    create.add_argument("--mode", choices=["build", "scout"], default="build", help="定时运行命令")
    create.add_argument("--daily-at", default="02:00", help="每天执行时间，格式 HH:MM")
    create.add_argument("--cron", help="自定义 cron 表达式，会覆盖 --daily-at")
    create.add_argument("--schedule-dir", default="schedules", help="cron 文件保存目录")
    create.add_argument("--log-dir", default="logs", help="定时任务日志目录")
    create.add_argument("--install", action="store_true", help="写入当前用户 crontab")

    remove = schedule_subparsers.add_parser("remove", help="从当前用户 crontab 移除定时任务")
    remove.add_argument("--name", required=True, help="定时任务名称")

    return parser


def _load_config(path: str | None) -> dict[str, Any]:
    if not path:
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _cfg(config: dict[str, Any], args: argparse.Namespace, key: str, default: Any = None) -> Any:
    return config.get(key, getattr(args, key, default))


def _cfg_bool(config: dict[str, Any], args: argparse.Namespace, key: str) -> bool:
    return bool(config.get(key, getattr(args, key, False)))


def _resolve_output(
    command: str,
    args: argparse.Namespace,
    config: dict[str, Any],
    default_novel_name: str,
) -> tuple[str, ArchivePaths | None]:
    configured_output = getattr(args, "output", None) or config.get("output")
    if configured_output:
        return str(configured_output), None

    novel_name = str(getattr(args, "novel_name", None) or config.get("novel_name") or default_novel_name)
    archive_root = str(getattr(args, "archive_root", None) or config.get("archive_root") or "archives")
    run_id = getattr(args, "run_id", None) or config.get("run_id")
    paths = resolve_archive_paths(archive_root, novel_name, run_id=run_id)
    return str(paths.run_dir), paths


def _finalize_archive(result, paths: ArchivePaths | None, update_latest: bool) -> None:
    if paths is None:
        return
    result.archive_dir = str(paths.archive_dir)
    result.latest_dir = str(paths.latest_dir)
    result.run_id = paths.run_id
    write_json(Path(result.output_dir) / "pipeline-manifest.json", result)
    if update_latest:
        try:
            sync_latest(paths)
        except OSError as exc:
            result.warnings.append(f"本次运行已保存，但 latest 副本更新失败：{exc}")
            write_json(Path(result.output_dir) / "pipeline-manifest.json", result)


def _print_result(result) -> None:
    print(f"输出目录: {result.output_dir}")
    if result.archive_dir:
        print(f"档案区: {result.archive_dir}")
        print(f"运行编号: {result.run_id}")
        if result.latest_dir:
            print(f"最新副本: {result.latest_dir}")
    if result.warnings:
        print("警告:")
        for warning in result.warnings:
            print(f"- {warning}")
    print(f"榜单快照: {result.snapshot_path}")
    print(f"拆书报告: {result.deconstruction_path}")
    if result.plan_path:
        print(f"写作计划: {result.plan_path}")
    if result.chapter_paths:
        print(f"章节文件: {len(result.chapter_paths)} 个")
    if result.submission_paths:
        print(f"投稿材料: {len(result.submission_paths)} 个")


def _resolve_email_mapping(config: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    email = dict(config.get("email") or {})
    if getattr(args, "email_to", None):
        email["enabled"] = True
        email["to"] = args.email_to
    if getattr(args, "email_subject", None):
        email["subject"] = args.email_subject
    if getattr(args, "email_no_zip", False):
        email["attach_zip"] = False
    if getattr(args, "email_max_mb", None) is not None:
        email["max_attachment_mb"] = args.email_max_mb
    return email


def _send_email_if_configured(result, config: dict[str, Any], args: argparse.Namespace) -> None:
    email_config = email_config_from_mapping(_resolve_email_mapping(config, args))
    if not email_config.enabled:
        return
    try:
        status = send_pipeline_email(result, email_config)
        print(status)
    except (EmailConfigError, OSError, RuntimeError) as exc:
        result.warnings.append(f"邮件发送失败：{exc}")
        write_json(Path(result.output_dir) / "pipeline-manifest.json", result)


def _handle_schedule(args: argparse.Namespace) -> int:
    if args.schedule_command == "remove":
        remove_cron(args.name)
        print(f"已移除定时任务: {args.name}")
        return 0

    cron = args.cron or cron_from_daily_at(args.daily_at)
    spec = ScheduleSpec(
        name=args.name,
        cron=cron,
        workdir=args.workdir,
        config_path=args.config,
        python_path=args.python,
        archive_root=args.archive_root,
        mode=args.mode,
        log_dir=args.log_dir,
    )
    path = write_schedule_file(spec, args.schedule_dir)
    print(f"定时任务文件: {path}")
    print(render_cron_block(spec).strip())
    if args.install:
        install_cron(spec)
        print(f"已写入当前用户 crontab: {args.name}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "schedule":
        return _handle_schedule(args)

    config = _load_config(getattr(args, "config", None))
    if args.command == "scout":
        output_dir, archive_paths = _resolve_output("scout", args, config, "榜单观察")
        result = scout_only(
            output_dir=output_dir,
            rank_url=_cfg(config, args, "rank_url"),
            top_n=int(_cfg(config, args, "top_n")),
            offline=_cfg_bool(config, args, "offline"),
        )
    elif args.command == "build":
        project_name = str(_cfg(config, args, "project_name"))
        output_dir, archive_paths = _resolve_output("build", args, config, project_name)
        result = build_project(
            output_dir=output_dir,
            project_name=project_name,
            genre_lane=_cfg(config, args, "genre_lane"),
            audience=_cfg(config, args, "audience"),
            rank_url=_cfg(config, args, "rank_url"),
            top_n=int(_cfg(config, args, "top_n")),
            chapters=int(_cfg(config, args, "chapters")),
            target_words=int(_cfg(config, args, "target_words")),
            write_chapters=_cfg_bool(config, args, "write_chapters"),
            draft_mode=_cfg(config, args, "draft_mode"),
            offline=_cfg_bool(config, args, "offline"),
        )
    else:
        parser.error("未知命令")

    update_latest = not bool(config.get("no_latest", getattr(args, "no_latest", False)))
    _finalize_archive(result, archive_paths, update_latest)
    _send_email_if_configured(result, config, args)
    _print_result(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
