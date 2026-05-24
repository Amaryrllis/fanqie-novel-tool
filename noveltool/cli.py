from __future__ import annotations

import argparse
import json
from pathlib import Path

from .pipeline import build_project, scout_only


def _add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--output", required=True, help="输出目录")
    parser.add_argument("--rank-url", default="https://fanqienovel.com/rank", help="番茄榜单 URL")
    parser.add_argument("--top-n", type=int, default=10, help="抓取前 N 本")
    parser.add_argument("--offline", action="store_true", help="使用离线样例数据")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="novel-tool", description="番茄榜单拆书与小说生产工具")
    subparsers = parser.add_subparsers(dest="command", required=True)

    build = subparsers.add_parser("build", help="抓榜、拆书、生成20章计划、章节包和投稿材料")
    _add_common_args(build)
    build.add_argument("--project-name", default="旧城灯约", help="项目名")
    build.add_argument("--genre-lane", default="都市怪谈高武", help="题材赛道")
    build.add_argument("--audience", default="番茄读者，偏规则怪谈、组织任务、轻群像", help="目标读者")
    build.add_argument("--chapters", type=int, default=20, help="章节数")
    build.add_argument("--target-words", type=int, default=200000, help="目标总字数")
    build.add_argument("--write-chapters", action="store_true", help="生成前 N 章写作包或正文")
    build.add_argument("--draft-mode", choices=["packet", "llm"], default="packet", help="章节生成模式")
    build.add_argument("--config", help="JSON 配置文件，会覆盖命令行默认值")

    scout = subparsers.add_parser("scout", help="只抓榜并生成拆书报告")
    _add_common_args(scout)

    return parser


def _load_config(path: str | None) -> dict:
    if not path:
        return {}
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "scout":
        result = scout_only(
            output_dir=args.output,
            rank_url=args.rank_url,
            top_n=args.top_n,
            offline=args.offline,
        )
    elif args.command == "build":
        config = _load_config(args.config)
        result = build_project(
            output_dir=config.get("output", args.output),
            project_name=config.get("project_name", args.project_name),
            genre_lane=config.get("genre_lane", args.genre_lane),
            audience=config.get("audience", args.audience),
            rank_url=config.get("rank_url", args.rank_url),
            top_n=int(config.get("top_n", args.top_n)),
            chapters=int(config.get("chapters", args.chapters)),
            target_words=int(config.get("target_words", args.target_words)),
            write_chapters=bool(config.get("write_chapters", args.write_chapters)),
            draft_mode=config.get("draft_mode", args.draft_mode),
            offline=bool(config.get("offline", args.offline)),
        )
    else:
        parser.error("未知命令")

    print(f"输出目录: {result.output_dir}")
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
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

