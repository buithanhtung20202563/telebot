"""Telegram bot that sends an AI news digest on a daily schedule."""

from __future__ import annotations

import logging
from datetime import time

from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    ApplicationBuilder,
    CallbackContext,
    CommandHandler,
    MessageHandler,
    filters,
)

from .aggregator import DigestResult, _select_articles
from .config import Settings
from .fetcher import fetch_all
from .formatter import render_digest
from .sources import load_sources
from .store import SeenStore

logger = logging.getLogger(__name__)


class NewsBot:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.seen = SeenStore(settings.seen_db_path)
        self.sources = load_sources(settings.sources_path)

    def build_digest(self) -> DigestResult:
        raw = fetch_all(self.sources, timeout=self.settings.request_timeout)
        return _select_articles(
            raw,
            self.seen,
            max_articles=self.settings.max_articles,
            max_per_source=self.settings.max_per_source,
        )

    async def _send_digest(self, app: Application, chat_id: int) -> None:
        result = self.build_digest()
        text = render_digest(result, self.settings.max_articles)
        await app.bot.send_message(
            chat_id=chat_id, text=text, parse_mode=ParseMode.HTML
        )

    async def _scheduled_digest(self, context: CallbackContext) -> None:
        app = context.application
        for chat_id in self.settings.chat_ids:
            try:
                await app.bot.send_chat_action(chat_id=chat_id, action="typing")
                await self._send_digest(app, chat_id)
            except Exception:
                logger.exception("Failed to send digest to %s", chat_id)

    async def _cmd_start(self, update: Update, context: CallbackContext) -> None:
        chat = update.effective_chat
        chat_id = chat.id if chat else None
        logger.info(
            "Received /start from chat_id=%s chat_type=%s username=%s",
            chat_id,
            chat.type if chat else None,
            chat.username if chat else None,
        )
        if chat_id is None:
            return
        msg = (
            "👋 Chào bạn! Tôi là bot tổng hợp tin AI.\n\n"
            "Mỗi ngày tôi sẽ gửi cho bạn bản tin tổng hợp các bài viết về AI "
            "từ các nguồn uy tín (OpenAI, Google AI, MIT Tech Review, "
            "TechCrunch, arXiv...).\n\n"
            f"📋 *Chat ID của bạn:* `{chat_id}`\n\n"
            "⏰ Lịch gửi mặc định: 12:00 và 17:00\n"
            "/digest — gửi bản tin ngay bây giờ\n"
            "/help — trợ giúp"
        )
        await context.bot.send_message(
            chat_id=chat_id, text=msg, parse_mode=ParseMode.MARKDOWN
        )

    async def _cmd_digest(self, update: Update, context: CallbackContext) -> None:
        chat_id = update.effective_chat.id if update.effective_chat else None
        if chat_id is None:
            return
        await context.bot.send_chat_action(chat_id=chat_id, action="typing")
        result = self.build_digest()
        await context.bot.send_message(
            chat_id=chat_id,
            text=render_digest(result, self.settings.max_articles),
            parse_mode=ParseMode.HTML,
        )

    async def _cmd_help(self, update: Update, context: CallbackContext) -> None:
        chat_id = update.effective_chat.id if update.effective_chat else None
        if chat_id is None:
            return
        await context.bot.send_message(
            chat_id=chat_id,
            text=(
                "📚 *Cách dùng:*\n"
                "/start — chào hỏi\n"
                "/digest — lấy bản tin AI ngay\n"
                "/help — hướng dẫn này\n\n"
                "Lịch gửi tự động: 12:00 và 17:00 hằng ngày."
            ),
            parse_mode=ParseMode.MARKDOWN,
        )

    def _register_jobs(self, app: Application) -> None:
        """Schedule daily digest jobs for each configured time."""
        for raw_time in self.settings.schedule_times:
            try:
                hour, minute = (int(x) for x in raw_time.split(":"))
                app.job_queue.run_daily(
                    self._scheduled_digest,
                    time=time(hour=hour, minute=minute),
                    name="digest",
                )
                logger.info("Scheduled daily digest at %s", raw_time)
            except (ValueError, TypeError) as exc:
                logger.warning("Invalid schedule time %r: %s", raw_time, exc)

    def build_application(self) -> Application:
        async def _post_init(app: Application) -> None:
            try:
                await app.bot.delete_webhook()
            except Exception:
                logger.debug("delete_webhook failed", exc_info=True)
            self._register_jobs(app)

        app = (
            ApplicationBuilder()
            .token(self.settings.bot_token)
            .read_timeout(self.settings.request_timeout)
            .write_timeout(self.settings.request_timeout)
            .post_init(_post_init)
            .build()
        )
        app.add_handler(CommandHandler("start", self._cmd_start))
        app.add_handler(CommandHandler("digest", self._cmd_digest))
        app.add_handler(CommandHandler("help", self._cmd_help))
        app.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, self._echo_chat_id)
        )
        return app

    async def _echo_chat_id(self, update: Update, context: CallbackContext) -> None:
        chat = update.effective_chat
        if chat is None:
            return
        logger.info(
            "Received message from chat_id=%s chat_type=%s username=%s",
            chat.id,
            chat.type,
            chat.username,
        )
        await context.bot.send_message(
            chat_id=chat.id,
            text=(
                f"✅ Bot đã nhận tin nhắn.\n"
                f"`Chat ID của bạn là: {chat.id}`\n\n"
                "Copy số này vào `TELEGRAM_CHAT_ID` trong file `.env` "
                "rồi khởi động lại bot."
            ),
            parse_mode=ParseMode.MARKDOWN,
        )

    def run(self) -> None:
        app = self.build_application()
        logger.info(
            "Starting bot. Schedule: %s, chats: %s",
            self.settings.schedule_times,
            self.settings.chat_ids,
        )
        app.run_polling(allowed_updates=Update.ALL_TYPES)

    def send_once(self) -> None:
        """Send a digest immediately to all chats (for testing / cron)."""
        import asyncio

        async def _main() -> None:
            app = self.build_application()
            await app.initialize()
            try:
                result = self.build_digest()
                text = render_digest(result, self.settings.max_articles)
                for chat_id in self.settings.chat_ids:
                    await app.bot.send_message(
                        chat_id=chat_id, text=text, parse_mode=ParseMode.HTML
                    )
                    logger.info("Sent once-digest to %s", chat_id)
            finally:
                await app.shutdown()

        asyncio.run(_main())
