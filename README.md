# Fanqie Novel Tool

这是一个后续可部署到 Ubuntu 云服务器的小说生产工具骨架，覆盖四件事：

1. 抓取番茄公开榜单，保存榜单快照。
2. 对榜单做拆书分析，提取题材、卖点、结构习惯。
3. 让 LLM 根据榜单趋势生成全新原创小说计划，默认 15 章、约 10 万字。
4. 调用 LLM 扩写章节；无 LLM 配置时生成趋势兜底计划和章节写作包。
5. 生成番茄投稿材料包，并保留可替换的投稿提交器接口。

默认实现不会绕过番茄登录、验证码、实名认证、人工审核或平台规则。`fanqie_manual` 提交器只生成投稿材料和人工发布清单；如果后续拿到官方允许的接口，可以新增提交器实现。

## 本地运行

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e .
novel-tool build --project-name 榜单趋势新书 --write-chapters
```

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e .
novel-tool build --project-name 榜单趋势新书 --write-chapters
```

不安装包也可以直接运行：

```bash
python -m noveltool build --project-name 榜单趋势新书 --write-chapters
```

默认不传 `--output` 时，工具会把生成文件写入档案区：

```text
archives/榜单趋势新书/
  runs/20260524-203000/
  latest/
  latest-run.txt
```

`runs/<时间戳>/` 保留每次手动或定时执行的完整结果，`latest/` 是最近一次结果的副本。也可以显式指定档案区和小说名：

```bash
novel-tool build --archive-root /srv/novel-archives --novel-name 榜单趋势新书 --write-chapters
```

如果继续使用 `--output`，则按指定目录输出，不自动进入档案区。

## 使用 LLM 生成计划并扩写章节

默认流程是：榜单抓取 -> 拆书分析 -> LLM 根据趋势生成全新小说计划 -> LLM 扩写章节。LLM 使用 OpenAI 兼容接口：

```bash
export NOVEL_LLM_API_KEY="你的 key"
export NOVEL_LLM_BASE_URL="https://api.openai.com"
export NOVEL_LLM_MODEL="你的模型名"
novel-tool build --project-name 榜单趋势新书 --write-chapters
```

默认每章目标字数是 `100000 / 15`，约 6666 字。实际平台连载常见章节更短，建议投稿前按编辑和活动规则拆分。

如果没有配置 LLM，工具会退回趋势兜底计划和章节写作包，并在 `pipeline-manifest.json` 中记录警告；不会再使用固定演示小说骨架。

## 邮件发送

生成完成后可以把运行摘要和本次生成目录的 zip 发到指定邮箱。SMTP 密码或授权码建议只放环境变量，不写进公开配置：

```bash
export NOVEL_SMTP_HOST="smtp.example.com"
export NOVEL_SMTP_PORT="587"
export NOVEL_SMTP_USERNAME="sender@example.com"
export NOVEL_SMTP_PASSWORD="邮箱授权码"
export NOVEL_EMAIL_FROM="sender@example.com"

novel-tool build --project-name 榜单趋势新书 --write-chapters --email-to editor@example.com
```

配置文件也支持：

```json
{
  "email": {
    "enabled": true,
    "to": "editor@example.com",
    "subject": "榜单趋势新书生成结果",
    "smtp_host": "smtp.example.com",
    "smtp_port": 587,
    "use_tls": true,
    "attach_zip": true,
    "max_attachment_mb": 20
  }
}
```

如果附件超过 `max_attachment_mb`，工具只发送摘要和本地输出路径，不附带 zip。只想发摘要可加：

```bash
novel-tool build --project-name 榜单趋势新书 --email-to editor@example.com --email-no-zip
```

## Ubuntu 部署

```bash
sudo apt update
sudo apt install -y python3 python3-venv
git clone <your-repo-url> fanqie-novel-tool
cd fanqie-novel-tool
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
novel-tool build --config config.example.json --archive-root /srv/novel-archives
```

## 定时执行

先准备一份配置文件，例如 `/srv/fanqie-novel-tool/config.prod.json`：

```json
{
  "project_name": "榜单趋势新书",
  "novel_name": "榜单趋势新书",
  "archive_root": "/srv/novel-archives",
  "write_chapters": true,
  "draft_mode": "llm",
  "chapters": 15,
  "target_words": 100000
}
```

生成一份 cron 文件，不安装：

```bash
novel-tool schedule create \
  --name jiucheng-nightly \
  --config /srv/fanqie-novel-tool/config.prod.json \
  --workdir /srv/fanqie-novel-tool \
  --python /srv/fanqie-novel-tool/.venv/bin/python \
  --archive-root /srv/novel-archives \
  --daily-at 02:00
```

确认输出无误后写入当前用户 crontab：

```bash
novel-tool schedule create \
  --name jiucheng-nightly \
  --config /srv/fanqie-novel-tool/config.prod.json \
  --workdir /srv/fanqie-novel-tool \
  --python /srv/fanqie-novel-tool/.venv/bin/python \
  --archive-root /srv/novel-archives \
  --daily-at 02:00 \
  --install
```

移除定时任务：

```bash
novel-tool schedule remove --name jiucheng-nightly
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
archives/榜单趋势新书/
  latest/
  latest-run.txt
  runs/
    20260524-203000/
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
