"""Render a Telegram-friendly digest message."""

from __future__ import annotations

import html
from datetime import datetime

from .aggregator import DigestResult
from .fetcher import Article

SOURCE_EMOJI = {
    "OpenAI": "🤖",
    "Google AI": "🔍",
    "DeepMind": "🧠",
    "Anthropic": "🟠",
    "MIT Tech Review": "📘",
    "TechCrunch AI": "💻",
    "The Verge AI": "📰",
    "VentureBeat AI": "📈",
    "arXiv cs.AI": "📄",
    "Hugging Face": "🤗",
}


def _fmt_time(published: datetime | None) -> str:
    if published is None:
        return ""
    try:
        local = published.astimezone()
    except (ValueError, OSError):
        local = published
    return local.strftime("%H:%M %d/%m")


def render_digest(result: DigestResult, max_articles: int) -> str:
    if not result.articles:
        return (
            "📭 *Không có bài viết AI mới* trong lần quét này.\n"
            f"Đã rà {result.total_fetched} bài từ các nguồn."
        )

    by_source: dict[str, list[Article]] = {}
    for art in result.articles:
        by_source.setdefault(art.source, []).append(art)

    now = datetime.now().astimezone().strftime("%d/%m/%Y %H:%M")
    lines: list[str] = [
        f"🧠 *Bản tin AI tổng hợp* — {now}",
        f"_{result.new_count} bài mới nhất từ các nguồn uy tín_",
        "",
    ]

    for source, arts in by_source.items():
        emoji = SOURCE_EMOJI.get(source, "📰")
        lines.append(f"{emoji} *{html.escape(source)}*")
        for art in arts:
            t = _fmt_time(art.published)
            time_tag = f" · 🕐{t}" if t else ""
            lines.append(
                f"• <a href='{art.link}'>{html.escape(art.title)}</a>{time_tag}"
            )
        lines.append("")

    if max_articles and result.new_count >= max_articles:
        lines.append(
            f"💡 _Có thể còn nhiều tin hơn — đã rà {result.total_fetched} bài._"
        )

    lines.append("_Bot tổng hợp AI News — tự động mỗi 12h & 17h_")
    return "\n".join(lines)
