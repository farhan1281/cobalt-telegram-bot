import os
import threading
from flask import Flask
from telegram import Update
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
import yt_dlp

# Keep-Alive Flask Server
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is alive and working!"

def run_web_server():
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)

TOKEN = os.environ.get("BOT_TOKEN")

def start(update: Update, context: CallbackContext):
    update.message.reply_text("👋 Welcome to OmniDownloader Bot!\n\nSend me any video link (YouTube, Facebook, TikTok, Instagram, Pinterest) to download!")

def download_video(update: Update, context: CallbackContext):
    url = update.message.text.strip()
    
    if not url.startswith(("http://", "https://")):
        return

    msg = update.message.reply_text("⏳ Processing video... Please wait!")
    
    # Unique output filename for each message
    output_filename = f"video_{update.message.message_id}.mp4"

    ydl_opts = {
        'format': 'best[ext=mp4]/best',
        'outtmpl': output_filename,
        'max_filesize': 50 * 1024 * 1024,  # 50MB Telegram Limit
        'quiet': True,
        'no_warnings': True,
        # Browser Headers to avoid bot detection
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
        },
        # YouTube Bot Detection Bypass (Using Android/TV client)
        'extractor_args': {
            'youtube': {
                'player_client': ['android', 'ios', 'mweb'],
            }
        },
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
            
        if os.path.exists(output_filename):
            with open(output_filename, 'rb') as video_file:
                update.message.reply_video(video=video_file, caption="✅ Downloaded successfully!")
            msg.delete()
            os.remove(output_filename)
        else:
            msg.edit_text("❌ Video process failed. File too large or unavailable.")

    except Exception as e:
        err_msg = str(e)
        if "File size" in err_msg or "max_filesize" in err_msg:
            msg.edit_text("❌ ভিডিওটি ৫০MB-এর চেয়ে বড়। টেলিগ্রাম বটের লিমিটের কারণে পাঠানো সম্ভব হচ্ছে না।")
        else:
            msg.edit_text("❌ Download Failed. Check if the link is public.")
        
        if os.path.exists(output_filename):
            os.remove(output_filename)

def main():
    if not TOKEN:
        print("BOT_TOKEN not found!")
        return

    threading.Thread(target=run_web_server, daemon=True).start()

    updater = Updater(TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, download_video))

    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()
