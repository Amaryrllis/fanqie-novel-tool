import tempfile
import unittest
from pathlib import Path

from noveltool.pipeline import build_project


class PipelineTest(unittest.TestCase):
    def test_build_project_offline(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = build_project(
                output_dir=tmp,
                offline=True,
                write_chapters=True,
                chapters=20,
                target_words=200000,
            )
            root = Path(tmp)
            self.assertTrue((root / "00-data" / "leaderboard-snapshot.json").exists())
            self.assertTrue((root / "02-outline" / "20-chapter-writing-plan.md").exists())
            self.assertEqual(len(result.chapter_paths), 20)
            self.assertTrue((root / "04-submission" / "submission-pack.md").exists())


if __name__ == "__main__":
    unittest.main()

