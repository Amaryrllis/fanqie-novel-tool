from __future__ import annotations

import html
import json
import re
import urllib.error
import urllib.request
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path

from ..models import LeaderboardSnapshot, RankedBook, now_iso


DEFAULT_RANK_URL = "https://fanqienovel.com/rank"
MAX_SUMMARY_CHARS = 240
USER_AGENT = (
    "Mozilla/5.0 (compatible; NovelPlanningBot/0.1; "
    "+https://example.invalid/noveltool)"
)


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        text = re.sub(r"\s+", " ", html.unescape(data)).strip()
        if text:
            self.parts.append(text)


def _plain_text_tokens(source: str) -> list[str]:
    parser = _TextExtractor()
    parser.feed(source)
    return parser.parts


def _is_rank_marker(value: str) -> re.Match[str] | None:
    return re.fullmatch(r"#?\s*(\d{1,2})", value.strip())


def _is_noise(value: str) -> bool:
    text = value.strip()
    if not text:
        return True
    if text in {"*", "-", "·", "榜单说明"}:
        return True
    if re.fullmatch(r"[+-]?\d+", text):
        return True
    if text.startswith("Image:"):
        return True
    if text.startswith("最近更新"):
        return True
    if text.startswith("统计时间"):
        return True
    return False


def _extract_tags(summary: str) -> list[str]:
    tags: list[str] = []
    bracketed = re.findall(r"[〖【\[]([^〖〗【】\[\]]+)[〗】\]]", summary)
    for chunk in bracketed:
        pieces = re.split(r"[+×xX/、·，,｜| ]+", chunk)
        tags.extend(piece.strip() for piece in pieces if piece.strip())
    return list(dict.fromkeys(tags))


def _truncate_summary(summary: str, max_chars: int = MAX_SUMMARY_CHARS) -> str:
    text = re.sub(r"\s+", "\n", summary).strip()
    if len(text) <= max_chars:
        return text
    return f"{text[:max_chars].rstrip()}..."


def _extract_json_array_after_marker(source: str, marker: str) -> list[dict] | None:
    marker_index = source.find(marker)
    if marker_index < 0:
        return None
    start = source.find("[", marker_index)
    if start < 0:
        return None

    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(source)):
        char = source[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
        elif char == "[":
            depth += 1
        elif char == "]":
            depth -= 1
            if depth == 0:
                raw = source[start : index + 1]
                try:
                    value = json.loads(raw)
                except json.JSONDecodeError:
                    return None
                if isinstance(value, list):
                    return [item for item in value if isinstance(item, dict)]
                return None
    return None


def _format_readers(value: str | int | None) -> str:
    if value in (None, ""):
        return ""
    try:
        count = int(value)
    except (TypeError, ValueError):
        return f"在读:{value}"
    if count >= 10000:
        return f"在读:{count / 10000:.1f}万".replace(".0万", "万")
    return f"在读:{count}"


def _format_timestamp(value: str | int | None) -> str:
    if value in (None, ""):
        return ""
    try:
        timestamp = int(value)
    except (TypeError, ValueError):
        return str(value)
    return datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M")


def _status_from_creation_status(value: str | int | None) -> str:
    mapping = {
        "0": "已完结",
        "1": "连载中",
        "2": "暂停更新",
    }
    return mapping.get(str(value), "")


def _parse_embedded_rank_json(
    source: str,
    top_n: int,
    source_url: str,
) -> list[RankedBook]:
    records = _extract_json_array_after_marker(source, '"book_list":')
    if not records:
        return []

    books: list[RankedBook] = []
    for index, item in enumerate(records[:top_n], start=1):
        title = str(item.get("bookName") or item.get("book_name") or "").strip()
        if not title:
            continue
        raw_summary = str(item.get("abstract") or "").strip()
        summary = _truncate_summary(raw_summary)
        rank = int(item.get("currentPos") or item.get("rank") or index)
        category = str(item.get("categoryV2") or item.get("category") or "").strip()
        book_url = source_url
        book_id = item.get("bookId") or item.get("book_id")
        if book_id:
            book_url = f"https://fanqienovel.com/page/{book_id}"
        books.append(
            RankedBook(
                rank=rank,
                title=title,
                author=str(item.get("author") or "").strip(),
                category=category,
                status=_status_from_creation_status(item.get("creationStatus")),
                readers=_format_readers(item.get("read_count") or item.get("readCount")),
                summary=summary,
                source_url=book_url,
                tags=_extract_tags(raw_summary),
                updated_at=_format_timestamp(item.get("lastChapterUpdateTime")),
                raw={
                    "bookId": item.get("bookId"),
                    "wordNumber": item.get("wordNumber"),
                    "lastChapterTitle": item.get("lastChapterTitle"),
                    "rankPosDiff": item.get("rankPosDiff"),
                },
            )
        )
    return books


def _parse_block(rank: int, block: list[str], source_url: str) -> RankedBook | None:
    cleaned = [item for item in block if not _is_noise(item)]
    if len(cleaned) < 2:
        return None

    title = cleaned[0]
    author = cleaned[1] if len(cleaned) > 1 else ""
    status_index = -1
    status = ""
    for index, item in enumerate(cleaned[2:], start=2):
        if item in {"连载中", "已完结", "完结", "暂停更新"}:
            status_index = index
            status = item
            break

    if status_index >= 0:
        summary_parts = cleaned[2:status_index]
        tail = cleaned[status_index + 1 :]
    else:
        summary_parts = cleaned[2:]
        tail = []

    readers = ""
    updated_at = ""
    for item in tail:
        if item.startswith("在读"):
            readers = item.replace("：", ":")
        elif re.search(r"\d{4}-\d{2}-\d{2}", item):
            updated_at = item

    raw_summary = " ".join(summary_parts).strip()
    summary = _truncate_summary(raw_summary)
    return RankedBook(
        rank=rank,
        title=title,
        author=author,
        status=status,
        readers=readers,
        summary=summary,
        source_url=source_url,
        tags=_extract_tags(raw_summary),
        updated_at=updated_at,
        raw={"tokens": cleaned},
    )


def parse_rank_html(source: str, top_n: int = 10, source_url: str = DEFAULT_RANK_URL) -> list[RankedBook]:
    embedded_books = _parse_embedded_rank_json(source, top_n=top_n, source_url=source_url)
    if embedded_books:
        return embedded_books

    tokens = _plain_text_tokens(source)
    start = 0
    for index, token in enumerate(tokens):
        if "统计时间" in token or "排行榜每天下午" in token:
            start = index
            break

    tokens = tokens[start:]
    books: list[RankedBook] = []
    marker_indexes: list[tuple[int, int]] = []
    for index, token in enumerate(tokens):
        match = re.fullmatch(r"#\s*(\d{1,2})", token.strip())
        if match:
            marker_indexes.append((index, int(match.group(1))))

    for pos, (index, rank) in enumerate(marker_indexes):
        if rank < 1 or rank > top_n:
            continue
        end = marker_indexes[pos + 1][0] if pos + 1 < len(marker_indexes) else len(tokens)
        block = tokens[index + 1 : end]
        book = _parse_block(rank, block, source_url)
        if book is not None:
            books.append(book)
        if len(books) >= top_n:
            break

    return books


class FanqieRankProvider:
    name = "fanqie_rank"

    def __init__(self, url: str = DEFAULT_RANK_URL, timeout_seconds: int = 20) -> None:
        self.url = url
        self.timeout_seconds = timeout_seconds

    def fetch(self, top_n: int = 10) -> LeaderboardSnapshot:
        request = urllib.request.Request(self.url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout_seconds) as response:
                body = response.read()
                charset = response.headers.get_content_charset() or "utf-8"
                source = body.decode(charset, errors="replace")
        except urllib.error.URLError as exc:
            raise RuntimeError(f"无法抓取番茄榜单: {exc}") from exc

        books = parse_rank_html(source, top_n=top_n, source_url=self.url)
        if not books:
            raise RuntimeError("已抓取页面，但没有解析到榜单作品。可能是页面结构变化。")

        return LeaderboardSnapshot(
            source_name=self.name,
            source_url=self.url,
            fetched_at=now_iso(),
            books=books,
            notes=[
                "公开页面抓取结果，仅用于题材趋势分析。",
                "请遵守目标站点规则、robots、访问频率和版权要求。",
            ],
        )


class FixtureRankProvider:
    name = "fixture_rank"

    def __init__(self, fixture_path: str | Path | None = None) -> None:
        if fixture_path is None:
            fixture_path = Path(__file__).resolve().parents[1] / "fixtures" / "fanqie_rank_sample.json"
        self.fixture_path = Path(fixture_path)

    def fetch(self, top_n: int = 10) -> LeaderboardSnapshot:
        data = json.loads(self.fixture_path.read_text(encoding="utf-8"))
        books = [RankedBook(**item) for item in data["books"][:top_n]]
        return LeaderboardSnapshot(
            source_name=self.name,
            source_url=data.get("source_url", "fixture://fanqie_rank_sample"),
            fetched_at=now_iso(),
            books=books,
            notes=["离线样例数据，用于无网络环境调试。"],
        )
