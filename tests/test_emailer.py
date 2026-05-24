import tempfile
import unittest
from pathlib import Path

from noveltool.emailer import (
    EmailConfigError,
    email_config_from_mapping,
    make_zip,
    pipeline_email_body,
    validate_email_config,
)
from noveltool.models import PipelineResult


class EmailerTest(unittest.TestCase):
    def test_email_config_from_mapping(self):
        config = email_config_from_mapping(
            {
                "enabled": True,
                "to": "a@example.com,b@example.com",
                "smtp_host": "smtp.example.com",
                "smtp_port": 465,
                "username": "sender@example.com",
                "password": "secret",
                "use_ssl": True,
            }
        )
        self.assertTrue(config.enabled)
        self.assertEqual(config.to, ("a@example.com", "b@example.com"))
        self.assertEqual(config.smtp_port, 465)
        self.assertTrue(config.use_ssl)

    def test_validate_email_config_requires_credentials(self):
        config = email_config_from_mapping({"enabled": True, "to": "a@example.com"})
        with self.assertRaises(EmailConfigError):
            validate_email_config(config)

    def test_make_zip_and_body(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "run"
            root.mkdir()
            (root / "chapter.md").write_text("content", encoding="utf-8")
            zip_path = make_zip(root, Path(tmp) / "run.zip")
            self.assertTrue(zip_path.exists())
            result = PipelineResult(
                output_dir=str(root),
                snapshot_path=str(root / "snapshot.json"),
                deconstruction_path=str(root / "deconstruction.md"),
                plan_path=str(root / "plan.md"),
                bible_path=str(root / "bible.md"),
                chapter_paths=[str(root / "chapter.md")],
                submission_paths=[],
                warnings=[],
                archive_dir=str(Path(tmp) / "archive"),
                latest_dir=str(Path(tmp) / "archive" / "latest"),
                run_id="manual",
            )
            body = pipeline_email_body(result, "已附带 zip。")
            self.assertIn("输出目录", body)
            self.assertIn("运行编号: manual", body)
            self.assertIn("已附带 zip", body)


if __name__ == "__main__":
    unittest.main()
