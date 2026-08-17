"""Command-line entry point for the AI news bot."""

from __future__ import annotations

import argparse
import logging
import sys


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Telegram bot tổng hợp tin AI.")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Gửi bản tin ngay một lần rồi thoát (dùng cho test / cron).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Chỉ quét và in bản tin ra console, không gửi lên Telegram.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Bật log chi tiết.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    from .bot import NewsBot
    from .config import load_settings
    from .formatter import render_digest

    settings = load_settings()
    bot = NewsBot(settings)

    if args.dry_run:
        result = bot.build_digest()
        print(render_digest(result, settings.max_articles))
        return 0

    if args.once:
        bot.send_once()
        return 0

    bot.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
