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
            f"本章“{chapter.title}”要服务于全书读者承诺：{concept.reader_promise}"
            f"开场直接进入具体场景和压力，主角的可见目标必须清楚。"
            f"核心冲突是：{chapter.conflict}"
            f"中段通过错误判断、信息反转或关系压力加码，让情节发生不可逆变化。"
            f"结尾落实钩子：{chapter.end_hook}"
            f"全章保持{concept.genre_lane}的质感：冲突具体、代价明确、信息逐步揭开，避免复刻榜单作品桥段。"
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
            "输出要符合连载小说正文习惯：开场有运动感，主角目标清楚，冲突具体，行动明确，节奏紧，结尾有钩子。"
        )
        user_prompt = "\n".join(
            [
                f"项目：{plan.project_name}",
                f"主书名：{plan.concept.working_title}",
                f"类型：{plan.concept.genre_lane}",
                f"一句话梗概：{plan.concept.logline}",
                f"读者承诺：{plan.concept.reader_promise}",
                f"章节：第{chapter.number}章 {chapter.title}",
                f"目标字数：{chapter.target_words}字左右。若一次无法写满，先写高密度完整草稿，不要灌水，不要重复心理活动。",
                f"章节任务：{chapter.chapter_job}",
                f"POV：{chapter.pov}",
                f"情绪转折：{chapter.emotional_turn}",
                f"冲突压力：{chapter.conflict}",
                f"爽点/回收：{chapter.payoff}",
                f"结尾钩子：{chapter.end_hook}",
                "分场节拍：",
                *[f"- {beat}" for beat in chapter.beats],
                "连续性要求：",
                *[f"- 角色：{char.name}，作用：{char.function}，欲望：{char.desire}" for char in plan.concept.characters[:6]],
                "请直接输出正文，章标题保留在第一行。",
            ]
        )
        content = self.client.generate(system_prompt, user_prompt, max_tokens=9000)
        if not content.startswith("#"):
            content = f"# 第{chapter.number:03d}章 {chapter.title}\n\n{content}"
        return content
