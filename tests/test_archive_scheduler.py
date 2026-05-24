import tempfile
import unittest
from pathlib import Path

from noveltool.archive import resolve_archive_paths, safe_folder_name
from noveltool.cli import main
from noveltool.scheduler import ScheduleSpec, cron_from_daily_at, render_cron_block


class ArchiveSchedulerTest(unittest.TestCase):
    def test_safe_folder_name_keeps_chinese_and_removes_invalid_chars(self):
        self.assertEqual(safe_folder_name("《趋势:新书》"), "趋势-新书")

    def test_resolve_archive_paths(self):
        paths = resolve_archive_paths("archives", "榜单趋势新书", run_id="manual")
        self.assertEqual(paths.archive_dir, Path("archives") / "榜单趋势新书")
        self.assertEqual(paths.run_dir, Path("archives") / "榜单趋势新书" / "runs" / "manual")
        self.assertEqual(paths.latest_dir, Path("archives") / "榜单趋势新书" / "latest")

    def test_cli_build_uses_archive_when_output_is_omitted(self):
        with tempfile.TemporaryDirectory() as tmp:
            exit_code = main(
                [
                    "build",
                    "--archive-root",
                    tmp,
                    "--project-name",
                    "榜单趋势新书",
                    "--run-id",
                    "manual",
                    "--offline",
                    "--write-chapters",
                    "--draft-mode",
                    "packet",
                ]
            )
            root = Path(tmp) / "榜单趋势新书"
            self.assertEqual(exit_code, 0)
            self.assertTrue((root / "runs" / "manual" / "02-outline" / "15-chapter-writing-plan.md").exists())
            self.assertTrue((root / "latest" / "02-outline" / "15-chapter-writing-plan.md").exists())
            self.assertTrue((root / "latest-run.txt").exists())

    def test_scheduler_render(self):
        spec = ScheduleSpec(
            name="jiucheng-nightly",
            cron=cron_from_daily_at("02:30"),
            workdir="/srv/fanqie-novel-tool",
            config_path="/srv/fanqie-novel-tool/config.prod.json",
            python_path="/srv/fanqie-novel-tool/.venv/bin/python",
            archive_root="/srv/novel-archives",
        )
        block = render_cron_block(spec)
        self.assertIn("30 2 * * *", block)
        self.assertIn("python -m noveltool build", block)
        self.assertIn("--archive-root /srv/novel-archives", block)


if __name__ == "__main__":
    unittest.main()
