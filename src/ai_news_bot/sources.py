"""Default feed sources of reputable AI publications."""

from __future__ import annotations

import json
from dataclasses import dataclass

# Fallback sources used when sources.json is missing.
DEFAULT_SOURCES = [
    {
        "name": "OpenAI",
        "url": "https://openai.com/news/rss.xml",
        "lang": "en",
        "keywords": [],
    },
    {
        "name": "Google AI",
        "url": "https://blog.google/technology/ai/rss/",
        "lang": "en",
        "keywords": [],
    },
    {
        "name": "MIT Tech Review",
        "url": "https://www.technologyreview.com/topic/artificial-intelligence/feed/",
        "lang": "en",
        "keywords": [],
    },
    {
        "name": "TechCrunch AI",
        "url": "https://techcrunch.com/category/artificial-intelligence/feed/",
        "lang": "en",
        "keywords": [],
    },
    {
        "name": "The Verge AI",
        "url": "https://www.theverge.com/rss/ai-artificial-intelligence/index.xml",
        "lang": "en",
        "keywords": [],
    },
    {
        "name": "VentureBeat AI",
        "url": "https://venturebeat.com/category/ai/feed/",
        "lang": "en",
        "keywords": [],
    },
    {
        "name": "arXiv cs.AI",
        "url": "http://export.arxiv.org/rss/cs.AI",
        "lang": "en",
        "keywords": [],
    },
    {
        "name": "Hugging Face",
        "url": "https://huggingface.co/blog/feed.xml",
        "lang": "en",
        "keywords": [],
    },
    {
        "name": "DeepMind",
        "url": "https://deepmind.google/blog/rss.xml",
        "lang": "en",
        "keywords": [],
    },
    {
        "name": "Anthropic",
        "url": "https://www.anthropic.com/feed.xml",
        "lang": "en",
        "keywords": [],
    },
]


@dataclass(frozen=True)
class Source:
    name: str
    url: str
    lang: str = "en"
    keywords: tuple[str, ...] = ()


def load_sources(path: str) -> list[Source]:
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        raw = DEFAULT_SOURCES
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid sources file {path}: {exc}") from exc

    sources: list[Source] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip()
        url = str(item.get("url", "")).strip()
        if not name or not url:
            continue
        sources.append(
            Source(
                name=name,
                url=url,
                lang=str(item.get("lang", "en")),
                keywords=tuple(
                    str(k).strip() for k in item.get("keywords", []) if str(k).strip()
                ),
            )
        )
    return sources
