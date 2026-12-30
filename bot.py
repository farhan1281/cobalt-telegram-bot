import asyncio
import os
import threading
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from bot_hooks import (
    handle_addcoupon_text,
    handle_admin_text,
    handle_help_text,
    handle_plan_text,
    handle_redeem_text,
    handle_start_text,
)
from downloader import Downloader, extract_url
from image_tools import ImageTools
from media_tools import MediaTools
from storage import Storage

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_IDS = {
    int(x.strip())
    for x in os.getenv("ADMIN_IDS", "").split(",")
    if x.strip().isdigit()
}
DB_PATH = os.getenv("DB_PATH", "/tmp/bot_data.db")
TEMP_DIR = os.getenv("TEMP_DIR", "/tmp/bot_work")
LOCAL_BOT_API_URL = os.getenv("LOCAL_BOT_API_URL", "").strip()
MAX_TELEGRAM_MB = float(os.getenv("MAX_TELEGRAM_MB", "50" if not LOCAL_BOT_API_URL else "2000"))
PORT = int(os.getenv("PORT", "10000"))

storage = Storage(db_path=DB_PATH)
downloader = Downloader(temp_dir=TEMP_DIR)
media_tools = MediaTools(temp_dir=TEMP_DIR)
image_tools = ImageTools(temp_dir=TEMP_DIR)

USER_PENDING_URL = {}
USER_PENDING_PHOTO = {}


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format: str, *args) -> None:
        return


def start_health_server() -> None:
    server = ThreadingHTTPServer(("0.0.0.0", PORT), HealthHandler)
    threading.Thread(target=server.serve_forever, daemon=True).start()


def is_admin(user_id: int) -> bool:
    return user_id in ADMIN_IDS


async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    storage.upsert_user(user.id, user.username, user.first_name)
    storage.log_activity(user.id, "start", "bot", "ok")

    hook_text = handle_start_text(user.id, context.args)
    text = (
        "🚀 *Pro Media & Utility Suite*\n\n"
        f"{hook_text}\n\n"
        "• যেকোনো সোশ্যাল লিংক পাঠান (TikTok, FB, Insta, Pinterest, YT)\n"
        "• ছবি পাঠিয়ে Safe Edit, EXIF Clean, Compress বা Watermark করুন\n"
        "• `/stats` — বটের পরিসংখ্যান\n\n"
        "⚠️ _Note: Safe-edit/transform টুলগুলো শুধু ফরম্যাট/লেআউট বদলায়; আইনি কপিরাইট ছাড়পত্র নয়._"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    storage.upsert_user(user.id, user.username, user.first_name)
    storage.log_activity(user.id, "help", "bot", "ok")
    await update.message.reply_text(handle_help_text(), parse_mode="Markdown")


async def plan_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    storage.upsert_user(user.id, user.username, user.first_name)
    storage.log_activity(user.id, "plan", "bot", "ok")
    await update.message.reply_text(handle_plan_text(user.id), parse_mode="Markdown")


async def redeem_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    storage.upsert_user(user.id, user.username, user.first_name)
    msg = handle_redeem_text(user.id, context.args)
    storage.log_activity(user.id, "redeem", "bot", "ok")
    await update.message.reply_text(msg, parse_mode="Markdown")


async def admin_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    storage.upsert_user(user.id, user.username, user.first_name)
    msg = handle_admin_text(user.id)
    storage.log_activity(user.id, "admin", "bot", "ok")
    await update.message.reply_text(msg, parse_mode="Markdown")


async def addcoupon_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    storage.upsert_user(user.id, user.username, user.first_name)
    msg = handle_addcoupon_text(user.id, context.args)
    storage.log_activity(user.id, "addcoupon", "bot", "ok")
    await update.message.reply_text(msg, parse_mode="Markdown")


async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    storage.upsert_user(user.id, user.username, user.first_name)
    stats = storage.get_stats()
    top_lines = "\n".join(
        f"  - {row['platform']}: {row['count']}" for row in stats["top_platforms"]
    ) or "  - এখনো কোনো লগ নেই"

    msg = (
        "📊 *Bot Statistics*\n"
        f"• Total Users: *{stats['total_users']}*\n"
        f"• Total Actions: *{stats['total_actions']}*\n"
        f"• Top Platforms:\n{top_lines}"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")


async def broadcast_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    if not is_admin(user.id):
        await update.message.reply_text("❌ এই কমান্ড শুধু অ্যাডমিনের জন্য।")
        return

    if not context.args:
        await update.message.reply_text("ব্যবহার: `/broadcast আপনার মেসেজ`", parse_mode="Markdown")
        return

    message_text = " ".join(context.args)
    user_ids = storage.get_all_user_ids()
    sent, failed = 0, 0

    for uid in user_ids:
        try:
            await context.bot.send_message(
                chat_id=uid,
                text=f"📢 *Announcement*\n\n{message_text}",
                parse_mode="Markdown",
            )
            sent += 1
        except Exception:
            failed += 1

    await update.message.reply_text(f"✅ Sent: {sent} | ❌ Failed: {failed}")


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    text = update.message.text or ""
    storage.upsert_user(user.id, user.username, user.first_name)

    url = extract_url(text)
    if not url:
        await update.message.reply_text("একটি ভ্যালিড ভিডিও/মিডিয়া লিংক বা ছবি পাঠান।")
        return

    USER_PENDING_URL[user.id] = url
    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🎬 Best MP4", callback_data="dl:video:best"),
                InlineKeyboardButton("📺 720p", callback_data="dl:video:720p"),
            ],
            [
                InlineKeyboardButton("🎵 MP3 Audio", callback_data="dl:audio:mp3"),
                InlineKeyboardButton("🛡️ Safe Reformat", callback_data="dl:safe:best"),
            ],
        ]
    )
    await update.message.reply_text("অপশন বেছে নিন:", reply_markup=keyboard)


async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    storage.upsert_user(user.id, user.username, user.first_name)

    photo = update.message.photo[-1]
    job_id = uuid.uuid4().hex[:8]
    input_path = os.path.join(TEMP_DIR, f"{job_id}_in.jpg")
    os.makedirs(TEMP_DIR, exist_ok=True)

    tg_file = await photo.get_file()
    await tg_file.download_to_drive(input_path)
    USER_PENDING_PHOTO[user.id] = (input_path, job_id)

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🛡️ Safe Edit", callback_data="img:safe"),
                InlineKeyboardButton("🧹 Strip EXIF", callback_data="img:exif"),
            ],
            [
                InlineKeyboardButton("📦 Compress", callback_data="img:comp"),
                InlineKeyboardButton("™️ Watermark", callback_data="img:wm"),
            ],
        ]
    )
    await update.message.reply_text("ছবির জন্য টুল বেছে নিন:", reply_markup=keyboard)


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data or ""

    if data.startswith("dl:"):
        _, mode, quality = data.split(":", 2)
        url = USER_PENDING_URL.get(user_id)
        if not url:
            await query.edit_message_text("⚠️ লিংক পাওয়া যায়নি, আবার পাঠান।")
            return

        job_id = uuid.uuid4().hex[:8]
        downloaded_path = None
        processed_path = None
        await query.edit_message_text("⏳ ডাউনলোড ও প্রসেস হচ্ছে...")

        try:
            res = downloader.download_media(
                url=url,
                mode="audio" if mode == "audio" else "video",
                quality=quality,
                job_id=job_id,
            )
            downloaded_path = res["file_path"]
            final_path = downloaded_path

            if mode == "safe":
                processed_path = media_tools.safe_reformat(downloaded_path, job_id=job_id)
                final_path = processed_path

            size_mb = os.path.getsize(final_path) / (1024 * 1024)
            if size_mb > MAX_TELEGRAM_MB:
                await query.edit_message_text(
                    f"⚠️ ফাইল সাইজ {size_mb:.1f}MB, যা বর্তমান সীমা ({MAX_TELEGRAM_MB:.0f}MB)-এর বেশি।\n"
                    "Local Bot API সার্ভার যুক্ত করুন বা Compress ব্যবহার করুন।"
                )
                storage.log_activity(user_id, mode, res["platform"], "too_large")
                return

            with open(final_path, "rb") as f:
                if mode == "audio":
                    await context.bot.send_audio(chat_id=user_id, audio=f, title=res["title"][:60])
                else:
                    await context.bot.send_video(chat_id=user_id, video=f, supports_streaming=True)

            storage.log_activity(user_id, mode, res["platform"], "ok")
            await query.edit_message_text(f"✅ সম্পন্ন ({size_mb:.1f} MB)")
        except Exception as exc:
            storage.log_activity(user_id, mode, "unknown", "error")
            await query.edit_message_text(f"❌ এরর: {str(exc)[:200]}")
        finally:
            media_tools.cleanup(downloaded_path)
            media_tools.cleanup(processed_path)

    elif data.startswith("img:"):
        action = data.split(":", 1)[1]
        pending = USER_PENDING_PHOTO.get(user_id)
        if not pending:
            await query.edit_message_text("⚠️ ছবি পাওয়া যায়নি, আবার পাঠান।")
            return

        input_path, job_id = pending
        out_path = None
        await query.edit_message_text("⏳ ইমেজ প্রসেস হচ্ছে...")

        try:
            if action == "safe":
                out_path = image_tools.safe_image_edit(input_path, job_id=job_id)
            elif action == "exif":
                out_path = image_tools.strip_exif(input_path, job_id=job_id)
            elif action == "comp":
                out_path = image_tools.compress_image(input_path, quality=65, job_id=job_id)
            elif action == "wm":
                out_path = image_tools.add_watermark(input_path, "Pro Media Suite", job_id=job_id)

            with open(out_path, "rb") as f:
                await context.bot.send_document(chat_id=user_id, document=f)

            storage.log_activity(user_id, f"img_{action}", "image", "ok")
            await query.edit_message_text("✅ ইমেজ রেডি!")
        except Exception as exc:
            storage.log_activity(user_id, f"img_{action}", "image", "error")
            await query.edit_message_text(f"❌ এরর: {str(exc)[:200]}")
        finally:
            image_tools.cleanup(out_path)
            image_tools.cleanup(input_path)
            USER_PENDING_PHOTO.pop(user_id, None)


def main() -> None:
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable is required.")

    start_health_server()

    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    builder = ApplicationBuilder().token(BOT_TOKEN)
    if LOCAL_BOT_API_URL:
        builder = builder.base_url(f"{LOCAL_BOT_API_URL.rstrip('/')}/bot").local_mode(True)

    app = builder.build()
    app.add_handler(CommandHandler("start", start_cmd))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CommandHandler("plan", plan_cmd))
    app.add_handler(CommandHandler("redeem", redeem_cmd))
    app.add_handler(CommandHandler("admin", admin_cmd))
    app.add_handler(CommandHandler("addcoupon", addcoupon_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("broadcast", broadcast_cmd))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(CallbackQueryHandler(handle_callback))

    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
