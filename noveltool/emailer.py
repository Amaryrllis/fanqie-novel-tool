from __future__ import annotations

import os
import smtplib
import tempfile
import zipfile
from dataclasses import dataclass
from email.message import EmailMessage
from pathlib import Path
from typing import Any

from .models import PipelineResult


@dataclass(frozen=True)
class EmailConfig:
    enabled: bool = False
    to: tuple[str, ...] = ()
    subject: str = ""
    from_address: str = ""
    smtp_host: str = ""
    smtp_port: int = 587
    username: str = ""
    password: str = ""
    use_tls: bool = True
    use_ssl: bool = False
    attach_zip: bool = True
    max_attachment_mb: int = 20


class EmailConfigError(RuntimeError):
    pass


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _mapping_bool(data: dict[str, Any], key: str, env_name: str, default: bool) -> bool:
    if key in data:
        value = data[key]
        if isinstance(value, str):
            return value.strip().lower() in {"1", "true", "yes", "on"}
        return bool(value)
    return _env_bool(env_name, default)


def _split_recipients(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        parts = value.split(",")
    else:
        parts = list(value)
    return tuple(item.strip() for item in parts if str(item).strip())


def email_config_from_mapping(mapping: dict[str, Any] | None) -> EmailConfig:
    data = mapping or {}
    smtp_port = int(data.get("smtp_port") or os.getenv("NOVEL_SMTP_PORT", "587"))
    username = str(data.get("username") or os.getenv("NOVEL_SMTP_USERNAME", ""))
    from_address = str(data.get("from_address") or os.getenv("NOVEL_EMAIL_FROM", "") or username)
    return EmailConfig(
        enabled=_mapping_bool(data, "enabled", "NOVEL_EMAIL_ENABLED", False),
        to=_split_recipients(data.get("to") or os.getenv("NOVEL_EMAIL_TO")),
        subject=str(data.get("subject") or os.getenv("NOVEL_EMAIL_SUBJECT", "")),
        from_address=from_address,
        smtp_host=str(data.get("smtp_host") or os.getenv("NOVEL_SMTP_HOST", "")),
        smtp_port=smtp_port,
        username=username,
        password=str(data.get("password") or os.getenv("NOVEL_SMTP_PASSWORD", "")),
        use_tls=_mapping_bool(data, "use_tls", "NOVEL_SMTP_USE_TLS", True),
        use_ssl=_mapping_bool(data, "use_ssl", "NOVEL_SMTP_USE_SSL", False),
        attach_zip=_mapping_bool(data, "attach_zip", "NOVEL_EMAIL_ATTACH_ZIP", True),
        max_attachment_mb=int(data.get("max_attachment_mb") or os.getenv("NOVEL_EMAIL_MAX_MB", "20")),
    )


def validate_email_config(config: EmailConfig) -> None:
    if not config.enabled:
        return
    missing = []
    if not config.to:
        missing.append("to")
    if not config.from_address:
        missing.append("from_address/NOVEL_EMAIL_FROM")
    if not config.smtp_host:
        missing.append("smtp_host/NOVEL_SMTP_HOST")
    if not config.username:
        missing.append("username/NOVEL_SMTP_USERNAME")
    if not config.password:
        missing.append("password/NOVEL_SMTP_PASSWORD")
    if missing:
        raise EmailConfigError("邮件发送配置不完整: " + ", ".join(missing))


def pipeline_email_body(result: PipelineResult, attachment_note: str = "") -> str:
    lines = [
        "小说工具运行完成。",
        "",
        f"输出目录: {result.output_dir}",
    ]
    if result.archive_dir:
        lines.extend(
            [
                f"档案区: {result.archive_dir}",
                f"运行编号: {result.run_id}",
                f"最新副本: {result.latest_dir}",
            ]
        )
    lines.extend(
        [
            "",
            f"榜单快照: {result.snapshot_path}",
            f"拆书报告: {result.deconstruction_path}",
            f"写作计划: {result.plan_path or '未生成'}",
            f"章节文件: {len(result.chapter_paths)} 个",
            f"投稿材料: {len(result.submission_paths)} 个",
        ]
    )
    if result.warnings:
        lines.append("")
        lines.append("警告:")
        lines.extend(f"- {warning}" for warning in result.warnings)
    if attachment_note:
        lines.append("")
        lines.append(attachment_note)
    return "\n".join(lines) + "\n"


def make_zip(source_dir: str | Path, target_zip: str | Path) -> Path:
    source = Path(source_dir)
    target = Path(target_zip)
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in source.rglob("*"):
            if path.is_file():
                archive.write(path, path.relative_to(source))
    return target


def _prepare_zip_attachment(
    result: PipelineResult,
    config: EmailConfig,
    temp_dir: str,
) -> tuple[Path | None, str]:
    if not config.attach_zip:
        return None, "未附带 zip：配置关闭附件发送。"

    zip_path = make_zip(
        result.output_dir,
        Path(temp_dir) / f"{Path(result.output_dir).name or 'novel-run'}.zip",
    )
    max_bytes = config.max_attachment_mb * 1024 * 1024
    size = zip_path.stat().st_size
    if size > max_bytes:
        return None, f"未附带 zip：附件 {size / 1024 / 1024:.1f} MB 超过上限 {config.max_attachment_mb} MB。"

    return zip_path, f"已附带 zip：{zip_path.name}，{size / 1024 / 1024:.1f} MB。"


def send_pipeline_email(result: PipelineResult, config: EmailConfig) -> str:
    validate_email_config(config)
    if not config.enabled:
        return "邮件发送未启用。"

    subject = config.subject or f"小说工具运行完成：{result.run_id or Path(result.output_dir).name}"
    message = EmailMessage()
    message["From"] = config.from_address
    message["To"] = ", ".join(config.to)
    message["Subject"] = subject

    with tempfile.TemporaryDirectory() as temp_dir:
        zip_path, attachment_note = _prepare_zip_attachment(result, config, temp_dir)
        message.set_content(pipeline_email_body(result, attachment_note), charset="utf-8")
        if zip_path is not None:
            message.add_attachment(
                zip_path.read_bytes(),
                maintype="application",
                subtype="zip",
                filename=zip_path.name,
            )

        try:
            if config.use_ssl:
                smtp = smtplib.SMTP_SSL(config.smtp_host, config.smtp_port, timeout=30)
            else:
                smtp = smtplib.SMTP(config.smtp_host, config.smtp_port, timeout=30)
            with smtp:
                if config.use_tls and not config.use_ssl:
                    smtp.starttls()
                smtp.login(config.username, config.password)
                smtp.send_message(message)
        except (OSError, smtplib.SMTPException) as exc:
            raise RuntimeError(f"SMTP 发送失败: {exc}") from exc

    return f"邮件已发送到: {', '.join(config.to)}"
