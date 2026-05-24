from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


@dataclass
class RankedBook:
    rank: int
    title: str
    author: str = ""
    category: str = ""
    status: str = ""
    readers: str = ""
    summary: str = ""
    source_url: str = ""
    tags: list[str] = field(default_factory=list)
    updated_at: str = ""
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass
class LeaderboardSnapshot:
    source_name: str
    source_url: str
    fetched_at: str
    books: list[RankedBook]
    notes: list[str] = field(default_factory=list)


@dataclass
class TrendReport:
    source_name: str
    source_url: str
    generated_at: str
    books: list[RankedBook]
    keyword_counts: dict[str, int]
    status_counts: dict[str, int]
    observations: list[str]
    avoid_list: list[str]


@dataclass
class Character:
    name: str
    role: str
    function: str
    desire: str
    secret: str = ""


@dataclass
class StoryConcept:
    working_title: str
    alternate_titles: list[str]
    genre_lane: str
    audience: str
    logline: str
    reader_promise: str
    selling_points: list[str]
    world_rules: list[str]
    characters: list[Character]


@dataclass
class ChapterBeat:
    number: int
    title: str
    target_words: int
    chapter_job: str
    pov: str
    emotional_turn: str
    conflict: str
    payoff: str
    end_hook: str
    beats: list[str]


@dataclass
class ProjectPlan:
    project_name: str
    target_words: int
    chapters: int
    concept: StoryConcept
    trend_report: TrendReport
    chapter_beats: list[ChapterBeat]
    generated_at: str


@dataclass
class SubmissionPackage:
    platform: str
    prepared_at: str
    title_options: list[str]
    genre_lane: str
    tags: list[str]
    target_words: int
    short_blurb: str
    long_synopsis: str
    opening_checklist: dict[str, str]
    risk_notes: list[str]
    ai_use_record: list[dict[str, str]]


@dataclass
class PipelineResult:
    output_dir: str
    snapshot_path: str
    deconstruction_path: str
    plan_path: str
    bible_path: str
    chapter_paths: list[str]
    submission_paths: list[str]
    warnings: list[str]
    archive_dir: str = ""
    latest_dir: str = ""
    run_id: str = ""


def to_dict(value: Any) -> Any:
    if hasattr(value, "__dataclass_fields__"):
        return asdict(value)
    if isinstance(value, list):
        return [to_dict(item) for item in value]
    if isinstance(value, dict):
        return {key: to_dict(item) for key, item in value.items()}
    return value
