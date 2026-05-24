from __future__ import annotations

from pathlib import Path

from .io import ensure_dir, write_text
from .llm import LLMError, OpenAICompatibleChatClient
from .models import ChapterBeat, ProjectPlan


class PacketChapterWriter:
    def write_chapters(self, plan: ProjectPlan, output_dir: str) -> list[str]:
        chapter_dir = ensure_dir(Path(output_dir) / "03-chapters")
        paths: list[str] = []
        for chapter in plan.chapter_beats:
            path = chapter_dir / f"chapter-{chapter.number:03d}.md"
            write_text(path, self._packet(plan, chapter))
            paths.append(str(path))
        return paths

    def _packet(self, plan: ProjectPlan, chapter: ChapterBeat) -> str:
        beats = "\n".join(f"- {beat}" for beat in chapter.beats)
        return "\n".join(
            [
                f"# 第{chapter.number:03d}章 {chapter.title}",
                "",
                f"- 目标字数：{chapter.target_words}",
                f"- POV：{chapter.pov}",
                f"- 章节任务：{chapter.chapter_job}",
                f"- 情绪转折：{chapter.emotional_turn}",
                f"- 冲突压力：{chapter.conflict}",
                f"- 爽点/回收：{chapter.payoff}",
                f"- 结尾钩子：{chapter.end_hook}",
                "",
                "## 分场节拍",
                "",
                beats,
                "",
                "## 正文草稿方向",
                "",
                self._compressed_draft(plan, chapter),
                "",
                "## 扩写提示",
                "",
                "按上面的冲突链扩写为完整章节。每 1200-1800 字要出现一次新压力、规则变化、人物选择或信息回收，避免空泛环境描写和重复心理活动。",
                "",
            ]
        )

    @staticmethod
    def _compressed_draft(plan: ProjectPlan, chapter: ChapterBeat) -> str:
        concept = plan.concept
        return (
            f"沈烬在“{chapter.title}”这一章的核心动作是处理一张看似普通、实则会改写现实的夜班工单。"
            f"开场要先给出具体场景和危险，让读者立刻明白这不是普通维修。"
            f"他按照维修工的经验排查问题，却发现{chapter.conflict}"
            f"本章中段用一次错误判断或被迫选择加压，推动他从“只想下班”走向“必须负责”。"
            f"结尾落实钩子：{chapter.end_hook}"
            f"全章保持{concept.genre_lane}的质感：规则清楚、代价明确、动作具体、信息逐步揭开。"
        )


class LLMChapterWriter:
    def __init__(self, client: OpenAICompatibleChatClient | None = None) -> None:
        self.client = client or OpenAICompatibleChatClient()

    def write_chapters(self, plan: ProjectPlan, output_dir: str) -> list[str]:
        if not self.client.configured:
            raise LLMError("LLM 写作模式需要配置 NOVEL_LLM_API_KEY 和 NOVEL_LLM_MODEL。")

        chapter_dir = ensure_dir(Path(output_dir) / "03-chapters")
        paths: list[str] = []
        for chapter in plan.chapter_beats:
            path = chapter_dir / f"chapter-{chapter.number:03d}.md"
            text = self._write_one(plan, chapter)
            write_text(path, text)
            paths.append(str(path))
        return paths

    def _write_one(self, plan: ProjectPlan, chapter: ChapterBeat) -> str:
        system_prompt = (
            "你是中文网文小说写作助手。你必须写原创内容，不能复刻榜单作品情节、角色、书名或专属设定。"
            "输出要符合连载小说正文习惯：冲突具体、行动明确、节奏紧、结尾有钩子。"
        )
        user_prompt = "\n".join(
            [
                f"项目：{plan.project_name}",
                f"类型：{plan.concept.genre_lane}",
                f"读者承诺：{plan.concept.reader_promise}",
                f"章节：第{chapter.number}章 {chapter.title}",
                f"目标字数：{chapter.target_words}字左右。若一次无法写满，先写高密度完整草稿，不要灌水。",
                f"章节任务：{chapter.chapter_job}",
                f"POV：{chapter.pov}",
                f"情绪转折：{chapter.emotional_turn}",
                f"冲突压力：{chapter.conflict}",
                f"爽点/回收：{chapter.payoff}",
                f"结尾钩子：{chapter.end_hook}",
                "分场节拍：",
                *[f"- {beat}" for beat in chapter.beats],
                "请直接输出正文，章标题保留在第一行。",
            ]
        )
        content = self.client.generate(system_prompt, user_prompt, max_tokens=7000)
        if not content.startswith("#"):
            content = f"# 第{chapter.number:03d}章 {chapter.title}\n\n{content}"
        return content

