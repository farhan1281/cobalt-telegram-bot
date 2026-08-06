import os
import requests
import threading
from flask import Flask
from telegram import Update
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
import yt_dlp

# Keep-Alive Flask Server
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is active!"

def run_web_server():
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)

TOKEN = os.environ.get("BOT_TOKEN")

def start(update: Update, context: CallbackContext):
    update.message.reply_text("👋 স্বাগতম! যেকোনো সোশ্যাল মিডিয়া (YouTube, Facebook, TikTok, Instagram, Pinterest) ভিডিও লিংক পাঠান!")

def download_video(update: Update, context: CallbackContext):
    url = update.message.text.strip()
    
    if not url.startswith(("http://", "https://")):
        return

    msg = update.message.reply_text("⏳ Processing video... Please wait!")
    output_filename = f"video_{update.message.message_id}.mp4"

    # --- Step 1: If YouTube link, try Public API to bypass IP/Bot Block ---
    if "youtube.com" in url or "youtu.be" in url:
        try:
            api_url = "https://api.cobalt.tools/api/json"
            headers = {"Accept": "application/json", "Content-Type": "application/json"}
            payload = {"url": url, "vQuality": "720"}
            
            res = requests.post(api_url, json=payload, headers=headers, timeout=12)
            data = res.json()

            if data.get("status") in ["stream", "redirect"]:
                update.message.reply_video(video=data.get("url"), caption="✅ Downloaded successfully!")
                msg.delete()
                return
        except Exception:
            pass # Fallback to yt-dlp if API fails

    # --- Step 2: For Pinterest, Facebook, TikTok, Insta & YT Fallback ---
    ydl_opts = {
        'format': 'best', # Fixes Pinterest "Requested format is not available"
        'outtmpl': output_filename,
        'max_filesize': 50 * 1024 * 1024,
        'quiet': True,
        'no_warnings': True,
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        }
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
            msg.edit_text("❌ ভিডিও প্রসেস করতে ব্যর্থ হয়েছে। ফাইল ৫০MB-এর বড় হতে পারে।")

    except Exception as e:
        err_str = str(e)
        if "Sign in to confirm" in err_str:
            msg.edit_text("❌ ইউটিউব এই সার্ভারের IP ব্লক করেছে। কিছুক্ষণ পর অন্য ভিডিও ট্রাই করুন।")
        else:
            msg.edit_text("❌ ডাউনলোডে সমস্যা হয়েছে। লিংকটি পাবলিক কি না যাচাই করুন।")
        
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
