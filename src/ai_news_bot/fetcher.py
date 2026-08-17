"""RSS fetching and parsing."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from html import unescape

import feedparser
import httpx

logger = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0 Safari/537.36 AI-NewsBot/1.0"
)


@dataclass(frozen=True)
class Article:
    title: str
    link: str
    source: str
    published: datetime | None
    summary: str = ""

    @property
    def dedupe_key(self) -> str:
        norm = re.sub(r"[^a-z0-9]+", "", self.title.lower())
        return f"{self.source}:{norm or self.link}"


def _parse_published(entry: feedparser.FeedParserDict) -> datetime | None:
    for attr in ("published_parsed", "updated_parsed"):
        parsed = entry.get(attr)
        if parsed:
            try:
                return datetime(*parsed[:6], tzinfo=UTC)
            except (ValueError, OverflowError):
                return None
    return None


def _fetch_feed(client: httpx.Client, source) -> list[dict]:
    url = source.url
    resp = client.get(url)
    resp.raise_for_status()
    parsed = feedparser.parse(resp.content)
    if parsed.get("bozo") and not parsed.entries:
        logger.warning(
            "Feed parse issue for %s: %s", source.name, parsed.get("bozo_exception")
        )
    out: list[dict] = []
    for entry in parsed.entries:
        link = entry.get("link", "").strip()
        title = entry.get("title", "").strip()
        if not title or not link:
            continue
        out.append(
            {
                "title": unescape(title),
                "link": link,
                "published": _parse_published(entry),
                "summary": unescape(
                    (entry.get("summary") or entry.get("description") or "").strip()
                ),
            }
        )
    return out


def fetch_all(sources, timeout: float = 15.0) -> list[tuple[str, list[dict]]]:
    """Fetch every source in parallel with an async-capable thread pool."""
    results: list[tuple[str, list[dict]]] = []
    with httpx.Client(
        timeout=timeout,
        headers={"User-Agent": USER_AGENT},
        follow_redirects=True,
    ) as client:
        for source in sources:
            try:
                entries = _fetch_feed(client, source)
                logger.info("Fetched %d entries from %s", len(entries), source.name)
                results.append((source.name, entries))
            except httpx.HTTPError as exc:
                logger.warning(
                    "Failed to fetch %s (%s): %s", source.name, source.url, exc
                )
            except Exception:
                logger.exception("Unexpected error fetching %s", source.name)
    return results
