# AI News Telegram Bot

Bot Telegram tổng hợp tin tức/bài viết về AI từ các nguồn uy tín và tự động
gửi bản tin vào **12:00** và **17:00** mỗi ngày.

## Tính năng

- Quét RSS từ các nguồn uy tín: OpenAI, Google AI, DeepMind, Anthropic,
  MIT Tech Review, TechCrunch AI, The Verge AI, VentureBeat AI, arXiv cs.AI,
  Hugging Face.
- Lọc bài theo chủ đề AI (từ khoá tự động).
- Tránh gửi trùng bài đã gửi trước đó (lưu trong `data/seen.json`).
- Lịch gửi tự động 12:00 và 17:00 (tuỳ chỉnh qua `.env`).
- Gửi bản tin ngay khi cần với lệnh `/digest`.

## Cài đặt

```bash
uv sync
cp .env.example .env
```

## Cấu hình

Sửa file `.env`:

| Biến | Mô tả |
|------|-------|
| `TELEGRAM_BOT_TOKEN` | Token bot tạo bằng [@BotFather](https://t.me/BotFather) |
| `TELEGRAM_CHAT_ID` | ID chat của bạn (nhiều ID cách nhau bằng dấu phẩy) |
| `SCHEDULE_TIMES` | Lịch gửi, mặc định `12:00,17:00` |
| `MAX_ARTICLES` | Số bài tối đa mỗi bản tin |
| `MAX_PER_SOURCE` | Số bài tối đa từ mỗi nguồn (tránh arXiv lấn át) |
| `TZ_NAME` | Múi giờ cho lịch, mặc định `Asia/Ho_Chi_Minh` |
| `SOURCES_PATH` | File danh sách nguồn (mặc định `sources.json`) |

### Lấy TELEGRAM_CHAT_ID

**Cách nhanh:** chạy bot (`uv run ai-news-bot`) rồi gửi bất kỳ tin nhắn nào cho bot.
Bot sẽ tự động trả lời kèm `Chat ID` của bạn — copy vào `.env` và khởi động lại.

Cách thủ công:
1. Mở chat với bot vừa tạo, gửi `/start`.
2. Truy cập:
   `https://api.telegram.org/bot<TOKEN>/getUpdates`
3. Lấy số `chat.id` trong kết quả JSON (nếu chat cá nhân thì là `id` của bạn).

⚠️ **Lưu ý:** `@TenBot` là *username của bot*, không phải chat id. Giá trị hợp lệ là
số (ví dụ `123456789`) hoặc `@username` của *kênh/group public*.

## Chạy

Chạy bot chạy liên tục (polling + lịch tự động):

```bash
uv run ai-news-bot
```

Gửi bản tin ngay một lần rồi thoát (dùng cho test hoặc cron thay cho job nội bộ):

```bash
uv run ai-news-bot --once
```

Xem thử bản tin ra console không gửi Telegram:

```bash
uv run ai-news-bot --dry-run
```

Log chi tiết:

```bash
uv run ai-news-bot --verbose
```

## Lệnh trong bot

- `/start` — chào hỏi, mô tả bot
- `/digest` — gửi bản tin ngay lập tức
- `/help` — trợ giúp

## Tuỳ chỉnh nguồn tin

Sửa `sources.json` để thêm/bớt nguồn. Mỗi nguồn có thể khai báo `keywords`
riêng; để trống thì dùng bộ từ khoá AI mặc định trong code.

## Deploy lâu dài

- **Option A (khuyến nghị):** chạy `uv run ai-news-bot` trong `systemd`
  hoặc `tmux` để bot tự poll và tự gửi theo lịch.
- **Option B:** không chạy bot liên tục, dùng cron:
  ```
  0 12 * * * cd /home/tungbt/telebot && uv run ai-news-bot --once
  0 17 * * * cd /home/tungbt/telebot && uv run ai-news-bot --once
  ```
