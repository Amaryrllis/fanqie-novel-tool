import unittest

from noveltool.models import TrendReport
from noveltool.planner import LLMTrendPlanner


class FakeClient:
    configured = True

    def generate(self, system_prompt, user_prompt, max_tokens=0):
        return """
        {
          "project_name": "新书计划",
          "genre_lane": "都市悬疑",
          "audience": "番茄读者",
          "working_title": "《雾线之外》",
          "alternate_titles": ["《失真清单》"],
          "logline": "主角发现城市中的失踪案都被同一张清单提前写下。",
          "reader_promise": "悬疑推进、规则反转、阶段破局。",
          "selling_points": ["清单高概念", "每章一条新证据"],
          "world_rules": ["清单不能被公开", "每次修改清单都会替换一段记忆"],
          "characters": [
            {"name": "许临", "role": "主角", "function": "调查与选择", "desire": "救回妹妹", "secret": "曾经写过第一版清单"}
          ],
          "chapters": [
            {"number": 1, "title": "清单出现", "chapter_job": "hook", "pov": "许临", "emotional_turn": "从怀疑到恐惧", "conflict": "妹妹名字出现在清单上", "payoff": "救下一名陌生人", "end_hook": "清单出现许临签名", "beats": ["收到清单", "核对失踪案", "做出选择", "发现签名"]}
          ]
        }
        """


class PlannerTest(unittest.TestCase):
    def test_llm_planner_parses_json_and_fills_chapters(self):
        report = TrendReport(
            source_name="fixture",
            source_url="fixture://rank",
            generated_at="now",
            books=[],
            keyword_counts={"悬疑": 2},
            status_counts={},
            observations=[],
            avoid_list=[],
        )
        plan = LLMTrendPlanner(
            project_name="新书计划",
            genre_lane="都市悬疑",
            audience="番茄读者",
            chapters=15,
            target_words=100000,
            client=FakeClient(),
        ).plan(report)
        self.assertEqual(plan.chapters, 15)
        self.assertEqual(plan.target_words, 100000)
        self.assertEqual(plan.concept.working_title, "《雾线之外》")
        self.assertEqual(len(plan.chapter_beats), 15)
        self.assertEqual(plan.chapter_beats[0].target_words, 6666)


if __name__ == "__main__":
    unittest.main()
