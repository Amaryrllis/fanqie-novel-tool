from __future__ import annotations

import json
import re
from typing import Any

from .llm import LLMError, OpenAICompatibleChatClient
from .models import (
    ChapterBeat,
    Character,
    ProjectPlan,
    StoryConcept,
    TrendReport,
    now_iso,
)


class LLMTrendPlanner:
    def __init__(
        self,
        project_name: str,
        genre_lane: str,
        audience: str,
        chapters: int = 15,
        target_words: int = 100000,
        client: OpenAICompatibleChatClient | None = None,
    ) -> None:
        self.project_name = project_name
        self.genre_lane = genre_lane
        self.audience = audience
        self.chapters = chapters
        self.target_words = target_words
        self.client = client or OpenAICompatibleChatClient()

    def plan(self, report: TrendReport) -> ProjectPlan:
        if not self.client.configured:
            raise LLMError("LLM 新书计划需要配置 NOVEL_LLM_API_KEY 和 NOVEL_LLM_MODEL。")

        raw = self.client.generate(
            system_prompt=self._system_prompt(),
            user_prompt=self._user_prompt(report),
            max_tokens=7000,
        )
        data = _extract_json_object(raw)
        return project_plan_from_mapping(
            data,
            report=report,
            fallback_project_name=self.project_name,
            fallback_genre_lane=self.genre_lane,
            fallback_audience=self.audience,
            chapters=self.chapters,
            target_words=self.target_words,
        )

    def _system_prompt(self) -> str:
        return (
            "你是中文网文新书策划助手。你的任务是根据榜单趋势生成全新原创小说计划。"
            "必须学习结构趋势，不得复刻榜单作品的书名、角色、组织、专属设定或桥段。"
            "计划必须适合连载试读：前3章交付读者承诺，每章有冲突、选择、后果或新信息。"
            "只输出 JSON，不要输出 Markdown，不要解释。"
        )

    def _user_prompt(self, report: TrendReport) -> str:
        trend_summary = {
            "source": report.source_url,
            "keyword_counts": report.keyword_counts,
            "status_counts": report.status_counts,
            "observations": report.observations,
            "avoid": report.avoid_list,
            "sample_books": [
                {
                    "rank": book.rank,
                    "title": book.title,
                    "author": book.author,
                    "status": book.status,
                    "tags": book.tags[:8],
                    "summary": book.summary[:180],
                }
                for book in report.books[:10]
            ],
        }
        schema = {
            "project_name": "项目名，可用主书名或简短代号",
            "genre_lane": "题材赛道",
            "audience": "目标读者",
            "working_title": "《主书名》",
            "alternate_titles": ["《备选1》", "《备选2》", "《备选3》"],
            "logline": "一句话梗概",
            "reader_promise": "读者承诺",
            "selling_points": ["3-6条卖点"],
            "world_rules": ["3-6条世界或故事规则"],
            "characters": [
                {
                    "name": "角色名",
                    "role": "主角/搭档/对手等",
                    "function": "叙事功能",
                    "desire": "显性欲望",
                    "secret": "秘密或反转",
                }
            ],
            "chapters": [
                {
                    "number": 1,
                    "title": "章节标题",
                    "chapter_job": "hook/setup/escalation/reveal/reversal/payoff等",
                    "pov": "视角角色",
                    "emotional_turn": "本章情绪转折",
                    "conflict": "具体冲突/压力",
                    "payoff": "本章小回收/爽点",
                    "end_hook": "结尾钩子",
                    "beats": ["4-6个分场节拍，每个都包含冲突、选择、后果或新信息"],
                }
            ],
        }
        return "\n".join(
            [
                f"目标：生成全新原创小说计划，{self.chapters}章，总字数约{self.target_words}字。",
                f"用户指定赛道：{self.genre_lane}",
                f"目标读者：{self.audience}",
                "要求：",
                f"- 必须输出正好 {self.chapters} 个章节。",
                f"- 每章 target_words 将由程序自动设为约 {self.target_words // max(1, self.chapters)} 字。",
                "- 不要沿用样本作品的专属设定，不要写同人，不要写榜单作品续作。",
                "- 前3章必须完成高概念、主角欲望、核心冲突、能力/规则/关系钩子的交付。",
                "- 第15章必须完成一个阶段性故事闭环，并留下下一卷门槛。",
                "榜单趋势摘要：",
                json.dumps(trend_summary, ensure_ascii=False),
                "请严格按这个 JSON schema 输出：",
                json.dumps(schema, ensure_ascii=False),
            ]
        )


class TrendFallbackPlanner:
    def __init__(
        self,
        project_name: str,
        genre_lane: str,
        audience: str,
        chapters: int = 15,
        target_words: int = 100000,
    ) -> None:
        self.project_name = project_name
        self.genre_lane = genre_lane
        self.audience = audience
        self.chapters = chapters
        self.target_words = target_words

    def plan(self, report: TrendReport) -> ProjectPlan:
        keywords = [key for key, _count in sorted(report.keyword_counts.items(), key=lambda item: -item[1])]
        primary = keywords[0] if keywords else self.genre_lane
        secondary = keywords[1] if len(keywords) > 1 else "成长"
        title = f"《{primary}边界》"
        concept = StoryConcept(
            working_title=title,
            alternate_titles=[f"《{primary}观察员》", f"《{secondary}试炼》", "《第十五章之后》"],
            genre_lane=self.genre_lane,
            audience=self.audience,
            logline=f"一个普通人被卷入{primary}与{secondary}交织的异常事件，必须在十五个连续危机中建立自己的规则。",
            reader_promise=f"榜单趋势驱动的{self.genre_lane}新书方案：高概念开局、清晰规则、连续升级、阶段闭环。",
            selling_points=[
                f"结合榜单高频信号：{primary}。",
                f"副线承接趋势：{secondary}。",
                "每章围绕冲突、选择、后果或新信息推进。",
                "第15章完成阶段性故事闭环，并抬出下一阶段门槛。",
            ],
            world_rules=[
                "主角每次解决外部危机，都必须付出一个可追踪代价。",
                "对手势力并非单纯阻挠，而是掌握更早版本的真相。",
                "所有单元事件都必须回到主线秘密，不能变成可替换副本。",
            ],
            characters=[
                Character("主角", "主角", "承担读者代入、选择和代价", "从被动求生变成主动破局", "与核心规则存在未揭示关联"),
                Character("搭档", "搭档", "提供信息差、情感压力和反向选择", "证明自己的判断没有错", "曾经参与过旧事件"),
                Character("对手", "对手", "制造阶段压迫并代表另一套价值观", "拿到核心规则的控制权", "知道主角身份的另一种解释"),
            ],
        )
        per_chapter = max(1000, self.target_words // max(1, self.chapters))
        chapter_beats = []
        jobs = [
            "hook",
            "setup",
            "choice",
            "consequence",
            "first payoff",
            "new pressure",
            "relationship turn",
            "rule reveal",
            "reversal",
            "midpoint payoff",
            "cost",
            "opponent pressure",
            "counterattack",
            "final squeeze",
            "arc payoff",
        ]
        for number in range(1, self.chapters + 1):
            job = jobs[min(number - 1, len(jobs) - 1)]
            chapter_beats.append(
                ChapterBeat(
                    number=number,
                    title=f"{primary}事件-{number:02d}",
                    target_words=per_chapter,
                    chapter_job=job,
                    pov="主角",
                    emotional_turn="从被动承受到主动判断" if number <= 5 else "从局部胜利转向更大代价",
                    conflict=f"主角面对与{primary}相关的具体危机，必须在安全和真相之间做选择。",
                    payoff="获得一个可用线索或规则，但付出后续代价。",
                    end_hook="新的证据指向更大的幕后规则。" if number < self.chapters else "阶段危机解决，但下一层真相开启。",
                    beats=[
                        "开场以具体危险或任务进入。",
                        "主角提出目标并遭遇具体阻力。",
                        "信息差扩大，迫使主角改变策略。",
                        "主角做出选择，带来可见后果。",
                        "结尾留下下一章必须回答的问题。",
                    ],
                )
            )
        return ProjectPlan(
            project_name=self.project_name,
            target_words=self.target_words,
            chapters=self.chapters,
            concept=concept,
            trend_report=report,
            chapter_beats=chapter_beats,
            generated_at=now_iso(),
        )


def _extract_json_object(raw: str) -> dict[str, Any]:
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < start:
        raise LLMError("LLM 新书计划没有返回 JSON 对象。")
    try:
        value = json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise LLMError(f"LLM 新书计划 JSON 解析失败: {exc}") from exc
    if not isinstance(value, dict):
        raise LLMError("LLM 新书计划 JSON 顶层必须是对象。")
    return value


def project_plan_from_mapping(
    data: dict[str, Any],
    report: TrendReport,
    fallback_project_name: str,
    fallback_genre_lane: str,
    fallback_audience: str,
    chapters: int,
    target_words: int,
) -> ProjectPlan:
    concept = StoryConcept(
        working_title=str(data.get("working_title") or data.get("title") or fallback_project_name),
        alternate_titles=[str(item) for item in data.get("alternate_titles", [])][:5],
        genre_lane=str(data.get("genre_lane") or fallback_genre_lane),
        audience=str(data.get("audience") or fallback_audience),
        logline=str(data.get("logline") or ""),
        reader_promise=str(data.get("reader_promise") or ""),
        selling_points=[str(item) for item in data.get("selling_points", [])],
        world_rules=[str(item) for item in data.get("world_rules", [])],
        characters=[
            Character(
                name=str(item.get("name") or "未命名角色"),
                role=str(item.get("role") or ""),
                function=str(item.get("function") or ""),
                desire=str(item.get("desire") or ""),
                secret=str(item.get("secret") or ""),
            )
            for item in data.get("characters", [])
            if isinstance(item, dict)
        ],
    )
    per_chapter = max(1000, target_words // max(1, chapters))
    raw_chapters = [item for item in data.get("chapters", []) if isinstance(item, dict)]
    chapter_beats: list[ChapterBeat] = []
    for index in range(chapters):
        item = raw_chapters[index] if index < len(raw_chapters) else {}
        beats = item.get("beats", [])
        chapter_beats.append(
            ChapterBeat(
                number=index + 1,
                title=str(item.get("title") or f"第{index + 1}章"),
                target_words=per_chapter,
                chapter_job=str(item.get("chapter_job") or "escalation"),
                pov=str(item.get("pov") or "主角"),
                emotional_turn=str(item.get("emotional_turn") or "局势升级"),
                conflict=str(item.get("conflict") or "主角面对新的具体压力并必须做出选择。"),
                payoff=str(item.get("payoff") or "获得阶段性信息或代价回收。"),
                end_hook=str(item.get("end_hook") or "新的问题出现，推动下一章。"),
                beats=[str(beat) for beat in beats] if isinstance(beats, list) else [str(beats)],
            )
        )
    return ProjectPlan(
        project_name=str(data.get("project_name") or fallback_project_name),
        target_words=target_words,
        chapters=chapters,
        concept=concept,
        trend_report=report,
        chapter_beats=chapter_beats,
        generated_at=now_iso(),
    )


def plan_to_markdown(plan: ProjectPlan) -> str:
    concept = plan.concept
    character_rows = [
        f"| {char.name} | {char.role} | {char.function} | {char.desire} | {char.secret} |"
        for char in concept.characters
    ] or ["|  |  |  |  |  |"]
    chapter_rows = [
        f"| {chapter.number} | {chapter.title} | {chapter.target_words} | {chapter.chapter_job} | "
        f"{chapter.conflict} | {chapter.end_hook} |"
        for chapter in plan.chapter_beats
    ]
    return "\n".join(
        [
            f"# {plan.project_name}：{plan.chapters}章写作计划",
            "",
            f"- 目标字数：{plan.target_words}",
            f"- 章节数：{plan.chapters}",
            f"- 单章建议字数：约 {plan.target_words // max(1, plan.chapters)}",
            f"- 生成时间：{plan.generated_at}",
            "",
            "## 书名方案",
            "",
            f"- 主书名：{concept.working_title}",
            *[f"- 备选：{title}" for title in concept.alternate_titles],
            "",
            "## 一句话梗概",
            "",
            concept.logline,
            "",
            "## 读者承诺",
            "",
            concept.reader_promise,
            "",
            "## 核心卖点",
            "",
            *[f"- {item}" for item in concept.selling_points],
            "",
            "## 世界规则",
            "",
            *[f"- {item}" for item in concept.world_rules],
            "",
            "## 角色表",
            "",
            "| 角色 | 功能 | 叙事作用 | 欲望 | 秘密 |",
            "| --- | --- | --- | --- | --- |",
            *character_rows,
            "",
            f"## 前{plan.chapters}章节奏表",
            "",
            "| 章 | 标题 | 目标字数 | 章节任务 | 冲突/压力 | 结尾钩子 |",
            "| --- | --- | --- | --- | --- | --- |",
            *chapter_rows,
            "",
            "## 制作说明",
            "",
            f"- {plan.chapters}章应形成一个阶段性完整故事，最后一章回收主冲突并打开下一阶段门槛。",
            "- 正文发布前应做人审：连续性、原创性、平台内容规范、AI使用披露和敏感内容。",
            "",
        ]
    )


def bible_to_markdown(plan: ProjectPlan) -> str:
    concept = plan.concept
    return "\n".join(
        [
            f"# {plan.project_name} 设定圣经",
            "",
            "## 定位",
            "",
            f"- 类型：{concept.genre_lane}",
            f"- 受众：{concept.audience}",
            f"- 核心承诺：{concept.reader_promise}",
            "",
            "## 不可改设定",
            "",
            *[f"- {rule}" for rule in concept.world_rules],
            "",
            "## 主要角色",
            "",
            *[
                f"### {char.name}\n- 角色：{char.role}\n- 功能：{char.function}\n- 欲望：{char.desire}\n- 秘密：{char.secret}\n"
                for char in concept.characters
            ],
            "## 长线伏笔",
            "",
            *[f"- 第{chapter.number}章钩子：{chapter.end_hook}" for chapter in plan.chapter_beats[-3:]],
            "",
        ]
    )
