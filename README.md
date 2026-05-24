# Fanqie Novel Tool

这是一个后续可部署到 Ubuntu 云服务器的小说生产工具骨架，覆盖四件事：

1. 抓取番茄公开榜单，保存榜单快照。
2. 对榜单做拆书分析，提取题材、卖点、结构习惯。
3. 生成 20 章、约 20 万字的完整故事写作计划，并可生成前 20 章写作包或调用 LLM 扩写。
4. 生成番茄投稿材料包，并保留可替换的投稿提交器接口。

默认实现不会绕过番茄登录、验证码、实名认证、人工审核或平台规则。`fanqie_manual` 提交器只生成投稿材料和人工发布清单；如果后续拿到官方允许的接口，可以新增提交器实现。

## 本地运行

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
novel-tool build --output outputs/jiucheng --write-chapters
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
novel-tool build --output outputs\jiucheng --write-chapters
```

不安装包也可以直接运行：

```bash
python -m noveltool build --output outputs/jiucheng --write-chapters
```

## 使用 LLM 扩写章节

默认 `draft_mode=packet` 会生成每章写作包，适合人工或后续模型扩写。要让工具调用 OpenAI 兼容接口扩写：

```bash
export NOVEL_LLM_API_KEY="你的 key"
export NOVEL_LLM_BASE_URL="https://api.openai.com"
export NOVEL_LLM_MODEL="你的模型名"
novel-tool build --output outputs/jiucheng --write-chapters --draft-mode llm
```

每章目标字数默认是 `target_words / chapters`，即 20 章约 20 万字时每章约 1 万字。实际平台连载常见章节更短，建议投稿前按编辑和活动规则拆分。

## Ubuntu 部署

```bash
sudo apt update
sudo apt install -y python3 python3-venv
git clone <your-repo-url> fanqie-novel-tool
cd fanqie-novel-tool
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
novel-tool build --output /srv/novels/jiucheng --write-chapters
```

可用 cron 做每日榜单快照：

```cron
0 16 * * * cd /srv/fanqie-novel-tool && . .venv/bin/activate && novel-tool scout --output /srv/novels/daily-scout
```

## 扩展点

核心接口在 `noveltool/extensions.py`：

- `RankProvider`：替换榜单来源，如官方 API、缓存、第三方数据仓库。
- `Deconstructor`：替换拆书策略，如接入更复杂的标签模型。
- `StoryPlanner`：替换写作计划生成策略。
- `ChapterWriter`：替换章节生成器，如多段式长文生成、审校流水线。
- `SubmissionAdapter`：替换投稿提交器，如人工浏览器辅助、官方授权 API。

## 输出结构

```text
outputs/jiucheng/
  00-data/
  01-bible/
  02-outline/
  03-chapters/
  04-submission/
  05-ai-records/
  pipeline-manifest.json
```

## 平台规则提醒

番茄官网帮助中心显示，作品会涉及创建作品、章节发布、内容审核、原创首发、抄袭规则等要求；内容发布规范明确禁止批量无意义内容、恶意水文、侵权和违规内容。工具会保留 AI 使用记录，并在投稿包中提醒人工复核平台最新要求。

