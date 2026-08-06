import os
import threading
from flask import Flask
from telegram import Update
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
import yt_dlp

# Flask Web Server setup for Render Keep-Alive
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is alive and running!"

def run_web_server():
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)

# Telegram Bot Token
TOKEN = os.environ.get("BOT_TOKEN")

def start(update: Update, context: CallbackContext):
    update.message.reply_text("👋 Hello! Send me any video link (YouTube, FB, Insta, TikTok) and I'll download it for you.")

def download_video(update: Update, context: CallbackContext):
    url = update.message.text.strip()
    
    if not url.startswith(("http://", "https://")):
        return

    msg = update.message.reply_text("⏳ Processing video... Please wait!")
    
    ydl_opts = {
        'format': 'best',
        'outtmpl': 'downloaded_video.%(ext)s',
        'max_filesize': 50 * 1024 * 1024, # 50MB Telegram limit
        'quiet': True
    }
    
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            
            with open(filename, 'rb') as video_file:
                update.message.reply_video(video=video_file, caption="✅ Downloaded successfully!")
            
            if os.path.exists(filename):
                os.remove(filename)
                
    except Exception as e:
        msg.edit_text(f"❌ Failed to download video. Reason: {str(e)[:100]}")

def main():
    if not TOKEN:
        print("Error: BOT_TOKEN not found!")
        return

    # Start Flask server in a separate thread
    threading.Thread(target=run_web_server, daemon=True).start()

    # Start Telegram Bot
    updater = Updater(TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(MessageHandler(Filters.text & ~Filters.command, download_video))

    updater.start_polling()
    updater.idle()

if __name__ == '__main__':
    main()
