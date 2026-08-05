import os
import logging
from telegram import Update
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
import yt_dlp

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

TOKEN = os.environ.get("BOT_TOKEN")

def start(update: Update, context: CallbackContext):
    update.message.reply_text("হ্যালো! যেকোনো সোশ্যাল মিডিয়া ভিডিওর লিংক পাঠান, আমি সরাসরি ভিডিও ডাউনলোড করে দিচ্ছি।")

def download_video(update: Update, context: CallbackContext):
    url = update.message.text.strip()
    if not url.startswith("http"):
        return

    msg = update.message.reply_text("⏳ ভিডিও প্রসেস করা হচ্ছে, কিছুক্ষণ অপেক্ষা করুন...")

    ydl_opts = {
        'format': 'best',
        'outtmpl': 'video.%(ext)s',
        'max_filesize': 50 * 1024 * 1024,  # ৫০ MB সীমা
        'quiet': True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)

        msg.edit_text("⬆️ ভিডিও আপলোড হচ্ছে...")
        with open(filename, 'rb') as video:
            update.message.reply_video(video=video, caption="এখানে আপনার ভিডিও! 🎉")
        
        msg.delete()
        if os.path.exists(filename):
            os.remove(filename)

    except Exception as e:
        msg.edit_text("❌ দুঃখিত, ভিডিওটি প্রসেস করা সম্ভব হয়নি। লিংকটি আবার চেক করুন অথবা ভিডিওটি খুব বড় বা প্রাইভেট হতে পারে।")
        if 'filename' in locals() and os.path.exists(filename):
            os.remove(filename)

def main():
    updater = Updater(TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, download_video))

    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()
