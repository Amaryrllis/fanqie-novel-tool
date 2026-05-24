from __future__ import annotations

from typing import Protocol

from .models import (
    LeaderboardSnapshot,
    ProjectPlan,
    SubmissionPackage,
    TrendReport,
)


class RankProvider(Protocol):
    name: str

    def fetch(self, top_n: int) -> LeaderboardSnapshot:
        ...


class Deconstructor(Protocol):
    def analyze(self, snapshot: LeaderboardSnapshot) -> TrendReport:
        ...


class StoryPlanner(Protocol):
    def plan(self, report: TrendReport) -> ProjectPlan:
        ...


class ChapterWriter(Protocol):
    def write_chapters(self, plan: ProjectPlan, output_dir: str) -> list[str]:
        ...


class SubmissionAdapter(Protocol):
    name: str

    def prepare(self, plan: ProjectPlan, output_dir: str) -> tuple[SubmissionPackage, list[str]]:
        ...


rank_providers: dict[str, RankProvider] = {}
deconstructors: dict[str, Deconstructor] = {}
story_planners: dict[str, StoryPlanner] = {}
chapter_writers: dict[str, ChapterWriter] = {}
submission_adapters: dict[str, SubmissionAdapter] = {}


def register_rank_provider(name: str, provider: RankProvider) -> None:
    rank_providers[name] = provider


def register_deconstructor(name: str, deconstructor: Deconstructor) -> None:
    deconstructors[name] = deconstructor


def register_story_planner(name: str, planner: StoryPlanner) -> None:
    story_planners[name] = planner


def register_chapter_writer(name: str, writer: ChapterWriter) -> None:
    chapter_writers[name] = writer


def register_submission_adapter(name: str, adapter: SubmissionAdapter) -> None:
    submission_adapters[name] = adapter

