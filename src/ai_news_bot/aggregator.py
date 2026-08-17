"""Filter, rank and select AI articles for a digest."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from .fetcher import Article
from .store import SeenStore

logger = logging.getLogger(__name__)

# Global keyword whitelist applied to feed entries without their own keywords.
AI_KEYWORDS = (
    "artificial intelligence",
    "machine learning",
    "deep learning",
    "neural network",
    "llm",
    "large language model",
    "gpt",
    "openai",
    "anthropic",
    "claude",
    "gemini",
    "chatbot",
    "chatgpt",
    "ai ",
    " ai",
    "ai,",
    "ai:",
    "ai.",
    "transformer",
    "generative",
    "diffusion model",
    "foundation model",
    "multimodal",
    "ai agent",
    "copilot",
    "inference",
    "training run",
)


@dataclass(frozen=True)
class DigestResult:
    articles: list[Article]
    new_count: int
    total_fetched: int


def _text_hits(text: str, keywords: tuple[str, ...]) -> int:
    lowered = text.lower()
    return sum(1 for kw in keywords if kw in lowered)


def _select_articles(
    raw: list[tuple[str, list[dict]]],
    seen: SeenStore,
    max_articles: int,
    max_age_days: int = 3,
    max_per_source: int | None = None,
) -> DigestResult:
    cutoff = datetime.now(UTC) - timedelta(days=max_age_days)
    candidates: list[Article] = []
    seen_keys: list[str] = []

    for source_name, entries in raw:
        for e in entries:
            title = e["title"]
            published = e["published"]
            if published and published < cutoff:
                continue

            keywords = tuple(
                str(k).strip().lower() for k in e.get("keywords", ()) if str(k).strip()
            )
            if not keywords:
                keywords = AI_KEYWORDS

            score = _text_hits(f"{title} {e['summary']}", keywords)
            if score == 0:
                continue

            art = Article(
                title=title,
                link=e["link"],
                source=source_name,
                published=published,
                summary=e["summary"],
            )
            key = art.dedupe_key
            if not seen.is_seen(key):
                candidates.append(art)
                seen_keys.append(key)

    seen.mark_seen(seen_keys)

    candidates.sort(
        key=lambda a: a.published or datetime.min.replace(tzinfo=UTC),
        reverse=True,
    )

    selected: list[Article] = []
    if max_per_source:
        per_source: dict[str, int] = {}
        for art in candidates:
            if len(selected) >= max_articles:
                break
            if per_source.get(art.source, 0) >= max_per_source:
                continue
            per_source[art.source] = per_source.get(art.source, 0) + 1
            selected.append(art)
    else:
        selected = candidates[:max_articles]

    return DigestResult(
        articles=selected,
        new_count=len(selected),
        total_fetched=sum(len(entries) for _, entries in raw),
    )
