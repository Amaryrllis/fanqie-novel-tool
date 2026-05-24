from __future__ import annotations

from .models import (
    ChapterBeat,
    Character,
    ProjectPlan,
    StoryConcept,
    TrendReport,
    now_iso,
)


class TwentyChapterPlanner:
    def __init__(
        self,
        project_name: str,
        genre_lane: str,
        audience: str,
        chapters: int = 20,
        target_words: int = 200000,
    ) -> None:
        self.project_name = project_name
        self.genre_lane = genre_lane
        self.audience = audience
        self.chapters = chapters
        self.target_words = target_words

    def plan(self, report: TrendReport) -> ProjectPlan:
        concept = self._concept()
        chapter_beats = self._chapter_beats()
        return ProjectPlan(
            project_name=self.project_name,
            target_words=self.target_words,
            chapters=self.chapters,
            concept=concept,
            trend_report=report,
            chapter_beats=chapter_beats,
            generated_at=now_iso(),
        )

    def _concept(self) -> StoryConcept:
        return StoryConcept(
            working_title="《夜班修灯人：整座城欠我一盏灯》",
            alternate_titles=[
                "《我在旧城修补人间裂缝》",
                "《开局修灯，照出满城旧神》",
                "《灯灭之后，我接到了神明工单》",
            ],
            genre_lane=self.genre_lane,
            audience=self.audience,
            logline=(
                "旧城区夜班路灯维修工沈烬能看见城市里灯照不到的裂缝。"
                "每修好一盏异常路灯，他就能封存一条怪谈规则，"
                "也会被城市记录下一笔必须偿还的夜班债。"
            ),
            reader_promise=(
                "用普通职业处理超凡异常：工单、绝缘手套、断丝钳和维修流程，"
                "对抗民俗怪谈、白昼基金会和沉睡旧神。"
            ),
            selling_points=[
                "职业钩子：路灯维修工切入都市怪谈，日常工具变成规则武器。",
                "能力钩子：修灯即封印，每盏灯对应一条可调用但有代价的怪谈规则。",
                "代价钩子：能力会累计夜班债，债务到期必须完成危险工单。",
                "爽点钩子：别人恐惧怪谈，主角按工单排障、验电、封存。",
                "长线钩子：城市照明系统其实是旧神时代留下的封印网络。",
            ],
            world_rules=[
                "灯光覆盖处，怪谈必须遵守人间秩序；灯光照不到处，旧规则会短暂复苏。",
                "维修完成后，主角能借用一次被封存的规则，但会增加夜班债。",
                "夜班债不是金钱，而是城市要求主角替它修补越来越大的裂缝。",
                "白昼基金会主张熄灯释放旧神残骸，让人类获得进化资格。",
                "全城灯塔不是照明设施，而是推迟某位旧神苏醒的倒计时装置。",
            ],
            characters=[
                Character("沈烬", "主角", "夜班路灯维修工，承担读者代入和规则实操", "挣钱下班，查清父亲失踪真相", "父亲旧档案被城市登记为灯损"),
                Character("林照夜", "搭档", "档案员，解释规则并隐藏关键情报", "证明自己不是被修补出来的伪人", "她也曾被一盏灯救回"),
                Character("周既明", "导师", "老灯匠，提供旧城历史和反常识提醒", "守住第一座灯塔", "知道灯塔真正照着什么"),
                Character("白昼基金会", "对手组织", "制造白天的黑影和熄灯事件", "释放旧神残骸，推动新人类计划", "他们掌握主角父亲最后一次工单"),
            ],
        )

    def _chapter_beats(self) -> list[ChapterBeat]:
        per_chapter = max(1000, self.target_words // max(1, self.chapters))
        raw = [
            ("灯照不亮的路口", "开篇钩子", "沈烬接到夜班维修单，路灯完好却照不亮斑马线。", "他想快点下班，却发现工单对象不是灯，是一个站在暗处的人。", "维修系统弹出父亲十年前的工号。"),
            ("杆子里的求救声", "异常显形", "路灯杆内传来自己的求救声，暗处的人影开始模仿他的动作。", "他从逃避变成试图按维修流程验证异常。", "灯杆里喊出他母亲的名字。"),
            ("第一次误修", "能力觉醒", "沈烬误把封印流程当成普通检修，封住一条不能回头的规则。", "他从普通人变成欠债人。", "手背出现第一笔夜班债。"),
            ("全街熄灯", "组织邀请", "城市管理处夜班队找上门，要求他加入异常维修组。", "他拒绝牵扯，却因一条街同时熄灯被迫回头。", "黑暗里所有人影都朝他敬礼。"),
            ("无影公交站", "首个副本", "公交站牌显示已死亡乘客名单，末班车只接没有影子的人。", "他必须救下还活着的乘客，同时不暴露自己能看见名单。", "名单最后一行出现沈烬。"),
            ("灯光范围", "规则教学", "林照夜讲清灯光、阴影债务、封存物三条基础规则。", "沈烬想退场，但母亲旧档案指向同一条公交线。", "父亲失踪记录被标注为灯损。"),
            ("白天的黑影", "反派登场", "白昼基金会在正午制造黑影，抢夺公交副本封存物。", "沈烬第一次意识到对手不是怪谈，而是人。", "对方在太阳底下熄灭了一盏灯。"),
            ("断丝钳", "工具升级", "周既明交给他一把断丝钳，可剪断一次怪谈因果。", "他必须决定救人还是保留工具。", "钳口夹住的不是电线，是一段童年记忆。"),
            ("末班车失控", "小高潮", "公交怪谈摆脱站牌限制，全车乘客被迫循环最后一站。", "沈烬主动熄灭一盏灯，用暗区换取规则反制。", "他救下乘客，却让夜班债翻倍。"),
            ("家门口的工单", "代价爆发", "夜班债要求他午夜到岗，地点是自己家门口。", "他从旁观者变成家人安全的责任人。", "母亲门外挂着白昼基金会的通行牌。"),
            ("灯损档案", "家庭线展开", "沈烬查到父亲不是失踪，而是被城市记录为可替换灯芯。", "他愤怒质疑夜班队，却发现队里有人故意隐瞒。", "父亲档案被人改成正在维修。"),
            ("试衣镜商场", "第二副本", "废弃商场镜中多出一个人，试穿衣服会被替换身份。", "林照夜暴露她对镜中规则异常熟悉。", "镜子里的林照夜比现实多一段伤疤。"),
            ("被修补的人", "搭档反转", "林照夜承认自己曾死在旧灯塔事故中，被灯光规则补回。", "沈烬要决定是否信任一个规则漏洞。", "她的存在开始被城市回收。"),
            ("借规则打规则", "主角反击", "沈烬组合公交规则和镜中规则，反制镜中替身。", "他从按流程维修升级为主动设计维修方案。", "镜中人说父亲在地下灯库等他。"),
            ("白昼交易", "诱惑与选择", "白昼基金会提出交换：交出断丝钳，换父亲下落。", "沈烬动摇，但发现对方想要的是他的欠债资格。", "交易合同上签着父亲的名字。"),
            ("地下灯库", "深入核心", "沈烬短暂合作进入地下灯库，看到没有太阳的旧城模型。", "他发现城市不是保护人类，而是在拖延某个苏醒。", "灯库最深处封着一座闭眼的城。"),
            ("灯不是保护", "卷内大反转", "旧灯塔的光不是封印怪谈，而是让旧神继续睡着的麻醉。", "沈烬必须接受自己一直在修补更大的谎言。", "父亲的声音从旧神眼皮下传来。"),
            ("违规工单", "选择升级", "沈烬改写工单目标：不再只修灯，而是修人间裂缝。", "城市判定他违规，夜班债变成追缴令。", "全城维修员收到抓捕沈烬的通知。"),
            ("第一块神骨", "终局压迫", "白昼基金会释放第一块旧神残骸，全城影子开始拥有自我。", "沈烬要在被追捕时保护普通人撤进灯区。", "母亲的影子替他挡下一次追缴。"),
            ("废弃灯塔点亮", "卷内高潮", "沈烬点亮废弃灯塔，用欠债资格把全城规则拉回人间。", "他救下旧城，也确认父亲还活在更深层灯网。", "灯塔照出的不是城市，是一只睁开的眼。"),
        ]
        return [
            ChapterBeat(
                number=index,
                title=title,
                target_words=per_chapter,
                chapter_job=job,
                pov="沈烬",
                emotional_turn=turn,
                conflict=conflict,
                payoff=payoff,
                end_hook=hook,
                beats=[
                    "开场给出具体任务或危险，不空铺设定。",
                    "主角做出可见选择，选择带来新代价。",
                    "至少揭示一条规则、一个人物秘密或一个反派动作。",
                    "结尾留下下一章必须回答的问题。",
                ],
            )
            for index, (title, job, conflict, turn, hook) in enumerate(raw[: self.chapters], start=1)
            for payoff in [self._payoff_for(index)]
        ]

    @staticmethod
    def _payoff_for(index: int) -> str:
        if index in {5, 9, 14, 20}:
            return "阶段性爽点兑现：用规则救人、反杀或点亮关键灯。"
        if index in {3, 10, 17, 18}:
            return "代价兑现：能力不是免费外挂，选择会留下账单。"
        return "信息推进：新增规则、关系或长线真相。"


def plan_to_markdown(plan: ProjectPlan) -> str:
    concept = plan.concept
    character_rows = [
        f"| {char.name} | {char.role} | {char.function} | {char.desire} | {char.secret} |"
        for char in concept.characters
    ]
    chapter_rows = [
        f"| {chapter.number} | {chapter.title} | {chapter.target_words} | {chapter.chapter_job} | "
        f"{chapter.conflict} | {chapter.end_hook} |"
        for chapter in plan.chapter_beats
    ]
    return "\n".join(
        [
            f"# {plan.project_name}：20章写作计划",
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
            "## 前20章节奏表",
            "",
            "| 章 | 标题 | 目标字数 | 章节任务 | 冲突/压力 | 结尾钩子 |",
            "| --- | --- | --- | --- | --- | --- |",
            *chapter_rows,
            "",
            "## 制作说明",
            "",
            "- 20章是一个完整卷内故事：公交站副本、镜中商场副本、地下灯库真相和废弃灯塔高潮均有回收。",
            "- 20万字目标下，每章约1万字；如按平台连载体验，可拆成40-80个更短章节，但保留这20个故事单元。",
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
            "- 父亲最后一张工单与旧神眼皮下的声音有关。",
            "- 林照夜被灯光规则补回，她可能随时被城市回收。",
            "- 白昼基金会并非纯粹邪恶，他们掌握一部分城市谎言。",
            "- 废弃灯塔点亮后，下一卷进入更深层灯网。",
            "",
        ]
    )

