"""Configuration loading from environment / .env file."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    bot_token: str
    chat_ids: tuple[str, ...]
    schedule_times: tuple[str, ...] = ("12:00", "17:00")
    max_articles: int = 15
    max_per_source: int = 5
    request_timeout: float = 15.0
    seen_db_path: str = "data/seen.json"
    sources_path: str = ""
    tz_name: str = "Asia/Ho_Chi_Minh"


def _parse_chat_ids(raw: str) -> tuple[str, ...]:
    """Accept numeric chat ids (123456789) or public channel/@username."""
    parts = [p.strip() for p in raw.split(",") if p.strip()]
    out: list[str] = []
    for p in parts:
        if p.lstrip("-").isdigit() or p.startswith("@"):
            out.append(p)
        else:
            raise ValueError(
                f"Giá trị chat id không hợp lệ: {p!r}. Dùng số id (ví dụ 123456789) "
                "hoặc @tên_kênh_public. Lưu ý: @AITungbt_bot là username của BOT, "
                "không phải chat id của bạn."
            )
    return tuple(out)


def _default_sources_path() -> str:
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    return os.path.join(root, "sources.json")


def load_settings(env_file: str | None = None) -> Settings:
    load_dotenv(env_file)

    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is not set. Create a bot with @BotFather and "
            "add the token to a .env file."
        )

    chat_raw = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not chat_raw:
        raise RuntimeError(
            "TELEGRAM_CHAT_ID is not set. Message your bot once, then read the "
            "chat id (see README) and put it in .env."
        )

    schedule = os.getenv("SCHEDULE_TIMES", "12:00,17:00").replace(";", ",").split(",")
    times = tuple(t.strip() for t in schedule if t.strip())

    max_articles = int(os.getenv("MAX_ARTICLES", "15"))
    max_per_source = int(os.getenv("MAX_PER_SOURCE", "5"))
    timeout = float(os.getenv("REQUEST_TIMEOUT", "15"))
    seen_db = os.getenv("SEEN_DB_PATH", "data/seen.json")
    sources_path = os.getenv("SOURCES_PATH", "") or _default_sources_path()
    tz = os.getenv("TZ_NAME", "Asia/Ho_Chi_Minh")

    return Settings(
        bot_token=token,
        chat_ids=_parse_chat_ids(chat_raw),
        schedule_times=times,
        max_articles=max_articles,
        max_per_source=max_per_source,
        request_timeout=timeout,
        seen_db_path=seen_db,
        sources_path=sources_path,
        tz_name=tz,
    )
