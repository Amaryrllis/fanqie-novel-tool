from __future__ import annotations

from pathlib import Path

from .io import ensure_dir, write_json, write_text
from .models import ProjectPlan, SubmissionPackage, now_iso


class ManualFanqieSubmissionAdapter:
    name = "fanqie_manual"

    def prepare(self, plan: ProjectPlan, output_dir: str) -> tuple[SubmissionPackage, list[str]]:
        package = self._build_package(plan)
        submission_dir = ensure_dir(Path(output_dir) / "04-submission")
        paths = [
            write_text(submission_dir / "submission-pack.md", submission_to_markdown(package)),
            write_json(submission_dir / "submission-payload.json", package),
            write_text(submission_dir / "fanqie-manual-checklist.md", manual_checklist_markdown()),
        ]
        return package, [str(path) for path in paths]

    def _build_package(self, plan: ProjectPlan) -> SubmissionPackage:
        concept = plan.concept
        tags = [
            "都市高武",
            "规则怪谈",
            "民俗悬疑",
            "组织任务",
            "轻群像",
            "无系统",
            "职业流",
        ]
        return SubmissionPackage(
            platform="番茄免费小说/番茄作家助手",
            prepared_at=now_iso(),
            title_options=[concept.working_title, *concept.alternate_titles],
            genre_lane=concept.genre_lane,
            tags=tags,
            target_words=plan.target_words,
            short_blurb=(
                "夜班路灯维修工沈烬能看见灯照不到的城市裂缝。"
                "每修好一盏异常路灯，他就能封存一条怪谈规则，也欠下更危险的夜班债。"
            ),
            long_synopsis=self._long_synopsis(plan),
            opening_checklist={
                "Hook": "第一章出现灯照不亮的路口和非灯类维修对象。",
                "Protagonist desire": "沈烬只想修完下班赚钱，但被父亲旧工号拖入异常。",
                "Conflict": "普通维修流程撞上怪谈规则，且组织和反派都在争夺他。",
                "Genre promise": "都市怪谈、规则能力、工单副本、组织任务。",
                "End pull": "每章结尾都推进父亲失踪、夜班债或旧神灯网。",
                "Content risk": "投稿前复核暴力尺度、封建迷信表达、低质重复、AI披露和原创性。",
            },
            risk_notes=[
                "需要在投稿当天核对番茄作家后台的最新创建作品、章节发布、签约和内容审核要求。",
                "工具不自动绕过登录、验证码、实名认证或人工审核。",
                "榜单拆解只用于结构学习，正文必须原创，避免复刻具体作品桥段。",
                "AI参与环节应保留记录；如平台要求声明，应按平台最新规则填写。",
            ],
            ai_use_record=[
                {
                    "area": "榜单拆解",
                    "ai_role": "提取公开榜单的题材与结构信号",
                    "human_role": "确认选题方向和合规边界",
                    "included_in_final_text": "否",
                    "notes": "不复用榜单正文素材",
                },
                {
                    "area": "大纲与章节包",
                    "ai_role": "生成20章结构、冲突链和写作提示",
                    "human_role": "审校、重写、确认原创性和平台适配",
                    "included_in_final_text": "部分可能进入最终稿",
                    "notes": "最终发布前需人工定稿",
                },
                {
                    "area": "正文草稿",
                    "ai_role": "可选扩写章节",
                    "human_role": "负责最终文字、事实核查、连续性和风格统一",
                    "included_in_final_text": "待确认",
                    "notes": "按实际使用填写",
                },
            ],
        )

    @staticmethod
    def _long_synopsis(plan: ProjectPlan) -> str:
        chapter_line = "；".join(
            f"{chapter.number}.{chapter.title}" for chapter in plan.chapter_beats[:20]
        )
        return (
            "旧城区路灯维修工沈烬在一次夜班中发现，城市中有一些灯并不是为了照明，"
            "而是在压住灯光外的怪谈规则。他第一次误修后获得封存规则的能力，"
            "也欠下必须偿还的夜班债。沈烬被迫加入异常维修组，与档案员林照夜、老灯匠周既明一起，"
            "处理无影公交站、试衣镜商场、白天黑影等工单。随着白昼基金会不断制造熄灯事件，"
            "沈烬发现父亲失踪和地下灯库有关，而整座城市的照明网络其实是在拖延旧神苏醒。"
            "前20章完成第一卷：沈烬从只想下班的普通维修工，成长为主动改写工单的人，"
            "在废弃灯塔点亮全城规则，救下旧城，同时看见更深层灯网里睁开的眼。"
            f"章节链：{chapter_line}"
        )


def submission_to_markdown(package: SubmissionPackage) -> str:
    ai_rows = [
        f"| {row['area']} | {row['ai_role']} | {row['human_role']} | {row['included_in_final_text']} | {row['notes']} |"
        for row in package.ai_use_record
    ]
    checklist_rows = [f"- {key}: {value}" for key, value in package.opening_checklist.items()]
    return "\n".join(
        [
            "# 投稿材料包",
            "",
            "## Target",
            "",
            f"- Platform: {package.platform}",
            f"- Genre lane: {package.genre_lane}",
            f"- Target words: {package.target_words}",
            f"- Prepared at: {package.prepared_at}",
            "",
            "## Title Options",
            "",
            *[f"{index}. {title}" for index, title in enumerate(package.title_options, start=1)],
            "",
            "## Tags",
            "",
            "、".join(package.tags),
            "",
            "## Short Blurb",
            "",
            package.short_blurb,
            "",
            "## Long Synopsis",
            "",
            package.long_synopsis,
            "",
            "## Opening Chapter Checklist",
            "",
            *checklist_rows,
            "",
            "## Risk Notes",
            "",
            *[f"- {note}" for note in package.risk_notes],
            "",
            "## AI-Use Record",
            "",
            "| Area | AI role | Human role | Included in final text? | Notes |",
            "| --- | --- | --- | --- | --- |",
            *ai_rows,
            "",
        ]
    )


def manual_checklist_markdown() -> str:
    return "\n".join(
        [
            "# 番茄人工投稿清单",
            "",
            "- 登录番茄作家助手或番茄小说作家专区。",
            "- 确认账号、实名、笔名、联系方式和连载权限正常。",
            "- 创建作品前核对最新作品信息要求、题材要求、内容发布规范和章节字数要求。",
            "- 使用 `submission-pack.md` 填写书名、简介、标签、目标读者和长梗概。",
            "- 先上传经人工审校的前 1-3 章，确认排版、敏感内容、原创性和连贯性。",
            "- 如平台要求 AI 使用说明，按 `05-ai-records/ai-use-log.md` 如实填写。",
            "- 发布后记录审核结果、驳回原因、修改时间和最终上线时间。",
            "",
            "后续如要做自动化，请新增 `SubmissionAdapter`，并只对官方允许的接口或人工授权的浏览器辅助流程启用。",
            "",
        ]
    )

