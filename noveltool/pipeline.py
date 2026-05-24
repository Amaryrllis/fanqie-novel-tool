from __future__ import annotations

from pathlib import Path

from .deconstruct import HeuristicDeconstructor, trend_report_to_markdown
from .io import ensure_dir, write_json, write_text
from .llm import LLMError
from .models import PipelineResult
from .planner import TwentyChapterPlanner, bible_to_markdown, plan_to_markdown
from .sources import FanqieRankProvider, FixtureRankProvider
from .submission import ManualFanqieSubmissionAdapter
from .writer import LLMChapterWriter, PacketChapterWriter


def build_project(
    output_dir: str,
    project_name: str = "旧城灯约",
    genre_lane: str = "都市怪谈高武",
    audience: str = "番茄读者，偏规则怪谈、组织任务、轻群像",
    rank_url: str = "https://fanqienovel.com/rank",
    top_n: int = 10,
    chapters: int = 20,
    target_words: int = 200000,
    write_chapters: bool = False,
    draft_mode: str = "packet",
    offline: bool = False,
) -> PipelineResult:
    root = ensure_dir(output_dir)
    warnings: list[str] = []
    for child in ["00-data", "01-bible", "02-outline", "03-chapters", "04-submission", "05-ai-records"]:
        ensure_dir(root / child)

    provider = FixtureRankProvider() if offline else FanqieRankProvider(rank_url)
    try:
        snapshot = provider.fetch(top_n=top_n)
    except RuntimeError as exc:
        warnings.append(f"实时抓榜失败，已使用离线样例数据：{exc}")
        snapshot = FixtureRankProvider().fetch(top_n=top_n)

    snapshot_path = write_json(root / "00-data" / "leaderboard-snapshot.json", snapshot)

    deconstructor = HeuristicDeconstructor()
    report = deconstructor.analyze(snapshot)
    deconstruction_path = write_text(
        root / "02-outline" / "fanqie-rank-deconstruction.md",
        trend_report_to_markdown(report),
    )

    planner = TwentyChapterPlanner(
        project_name=project_name,
        genre_lane=genre_lane,
        audience=audience,
        chapters=chapters,
        target_words=target_words,
    )
    plan = planner.plan(report)
    plan_path = write_text(root / "02-outline" / "20-chapter-writing-plan.md", plan_to_markdown(plan))
    bible_path = write_text(root / "01-bible" / "series-bible.md", bible_to_markdown(plan))
    write_json(root / "00-data" / "project-plan.json", plan)

    chapter_paths: list[str] = []
    if write_chapters:
        if draft_mode == "llm":
            try:
                chapter_paths = LLMChapterWriter().write_chapters(plan, str(root))
            except LLMError as exc:
                warnings.append(f"LLM 写作失败，已退回章节写作包模式：{exc}")
                chapter_paths = PacketChapterWriter().write_chapters(plan, str(root))
        else:
            chapter_paths = PacketChapterWriter().write_chapters(plan, str(root))

    _, submission_paths = ManualFanqieSubmissionAdapter().prepare(plan, str(root))
    ai_log_path = write_text(root / "05-ai-records" / "ai-use-log.md", ai_use_log_markdown(project_name))
    submission_paths.append(str(ai_log_path))

    result = PipelineResult(
        output_dir=str(root),
        snapshot_path=str(snapshot_path),
        deconstruction_path=str(deconstruction_path),
        plan_path=str(plan_path),
        bible_path=str(bible_path),
        chapter_paths=chapter_paths,
        submission_paths=submission_paths,
        warnings=warnings,
    )
    write_json(root / "pipeline-manifest.json", result)
    return result


def scout_only(
    output_dir: str,
    rank_url: str = "https://fanqienovel.com/rank",
    top_n: int = 10,
    offline: bool = False,
) -> PipelineResult:
    root = ensure_dir(output_dir)
    ensure_dir(root / "00-data")
    ensure_dir(root / "02-outline")
    warnings: list[str] = []
    provider = FixtureRankProvider() if offline else FanqieRankProvider(rank_url)
    try:
        snapshot = provider.fetch(top_n=top_n)
    except RuntimeError as exc:
        warnings.append(f"实时抓榜失败，已使用离线样例数据：{exc}")
        snapshot = FixtureRankProvider().fetch(top_n=top_n)
    snapshot_path = write_json(root / "00-data" / "leaderboard-snapshot.json", snapshot)
    report = HeuristicDeconstructor().analyze(snapshot)
    deconstruction_path = write_text(
        root / "02-outline" / "fanqie-rank-deconstruction.md",
        trend_report_to_markdown(report),
    )
    result = PipelineResult(
        output_dir=str(root),
        snapshot_path=str(snapshot_path),
        deconstruction_path=str(deconstruction_path),
        plan_path="",
        bible_path="",
        chapter_paths=[],
        submission_paths=[],
        warnings=warnings,
    )
    write_json(root / "pipeline-manifest.json", result)
    return result


def ai_use_log_markdown(project_name: str) -> str:
    return "\n".join(
        [
            "# AI 使用记录",
            "",
            f"Project: {project_name}",
            "Target platform: 番茄免费小说/番茄作家助手",
            "",
            "| Area | AI role | Human role | Included in final text? | Notes |",
            "| --- | --- | --- | --- | --- |",
            "| 榜单拆解 | 提取公开榜单结构信号 | 判断是否采用、避免复刻 | 否 | 只用于市场和结构分析 |",
            "| 设定/大纲 | 生成卖点、规则、角色和20章计划 | 审核原创性、平台适配、逻辑 | 部分可能进入 | 最终以人工定稿为准 |",
            "| 正文草稿 | 可选生成章节草稿 | 改写、审校、删改、定稿 | 待确认 | 按实际使用更新 |",
            "| 投稿材料 | 整理简介、梗概、风险清单 | 核对平台最新规则后提交 | 是 | 不应省略必需披露 |",
            "",
            "投稿前复核：平台规则、AI 使用披露、版权原创性、敏感内容、章节连贯性。",
            "",
        ]
    )

