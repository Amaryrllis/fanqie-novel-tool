from __future__ import annotations

from collections import Counter

from .models import LeaderboardSnapshot, TrendReport, now_iso


KEYWORDS = [
    "穿越",
    "重生",
    "系统",
    "无CP",
    "先婚后爱",
    "权谋",
    "争霸",
    "逃荒",
    "基建",
    "都市",
    "高武",
    "怪谈",
    "规则",
    "异能",
    "末世",
    "悬疑",
    "脑洞",
    "群像",
    "爽文",
    "甜宠",
    "双强",
    "复仇",
    "成长",
    "组织",
    "任务",
    "民俗",
    "神明",
    "副本",
    "升级",
]


class HeuristicDeconstructor:
    def analyze(self, snapshot: LeaderboardSnapshot) -> TrendReport:
        keyword_counts: Counter[str] = Counter()
        status_counts: Counter[str] = Counter()

        for book in snapshot.books:
            merged = f"{book.title} {book.category} {' '.join(book.tags)} {book.summary}"
            for keyword in KEYWORDS:
                if keyword in merged:
                    keyword_counts[keyword] += 1
            if book.status:
                status_counts[book.status] += 1

        observations = [
            "高概念要能一句话说清：主角身份、异常规则、代价和长期悬念需要同时出现。",
            "前 3 章必须交付读者承诺：核心异常、主角能力、第一次不可逆选择。",
            "20 章要形成完整小故事：第 1-5 章引爆，第 6-10 章完成首次副本，第 11-15 章扩大代价，第 16-20 章给出卷内高潮和新门槛。",
            "拆榜只能学习结构与读者需求，不应复刻书名、角色、桥段或专属设定。",
        ]
        if keyword_counts.get("权谋", 0) + keyword_counts.get("争霸", 0) >= 2:
            observations.append("榜单样本里权谋/争霸元素较强，可借鉴多方势力压迫、身份反差和阶段性胜利结构。")
        if keyword_counts.get("怪谈", 0) + keyword_counts.get("规则", 0) + keyword_counts.get("悬疑", 0) >= 2:
            observations.append("规则怪谈/悬疑元素适合做章节发动机：每章发现规则、误用规则、付出代价、获得新线索。")
        if keyword_counts.get("先婚后爱", 0) + keyword_counts.get("甜宠", 0) >= 2:
            observations.append("情感线可以作为强留存副线，但每章仍要有外部压力推动。")

        avoid_list = [
            "不要复制榜单作品的书名、人物名、专属组织名和标志性桥段。",
            "不要把热词堆成简介，缺少主角目标、冲突和代价。",
            "不要批量生成无意义章节或水文，投稿前要人工审校和连贯性检查。",
            "不要把公开榜单摘要当作可复用素材，拆书输出只保留结构洞察。",
        ]

        return TrendReport(
            source_name=snapshot.source_name,
            source_url=snapshot.source_url,
            generated_at=now_iso(),
            books=snapshot.books,
            keyword_counts=dict(keyword_counts.most_common()),
            status_counts=dict(status_counts.most_common()),
            observations=observations,
            avoid_list=avoid_list,
        )


def trend_report_to_markdown(report: TrendReport) -> str:
    rows = []
    for book in report.books:
        tags = "、".join(book.tags[:8])
        rows.append(
            f"| {book.rank} | {book.title} | {book.author} | {book.status} | "
            f"{book.readers} | {tags} |"
        )

    keyword_rows = [f"- {keyword}: {count}" for keyword, count in report.keyword_counts.items()]
    if not keyword_rows:
        keyword_rows = ["- 暂未从样本中提取到高频关键词。"]

    return "\n".join(
        [
            "# 番茄榜单拆书报告",
            "",
            f"- 数据源：{report.source_url}",
            f"- 生成时间：{report.generated_at}",
            "",
            "## 榜单样本",
            "",
            "| 排名 | 作品 | 作者 | 状态 | 在读 | 提取标签 |",
            "| --- | --- | --- | --- | --- | --- |",
            *rows,
            "",
            "## 高频信号",
            "",
            *keyword_rows,
            "",
            "## 可借鉴结构",
            "",
            *[f"- {item}" for item in report.observations],
            "",
            "## 不建议直接跟风",
            "",
            *[f"- {item}" for item in report.avoid_list],
            "",
        ]
    )

