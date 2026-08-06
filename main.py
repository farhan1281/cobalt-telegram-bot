import os
import requests
import threading
from flask import Flask
from telegram import Update
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext
import yt_dlp

# Keep-Alive Flask Server for Render
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is active and running!"

def run_web_server():
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)

TOKEN = os.environ.get("BOT_TOKEN")

def start(update: Update, context: CallbackContext):
    update.message.reply_text("👋 স্বাগতম! যেকোনো সোশ্যাল মিডিয়া (YouTube, Pinterest, FB, Insta, TikTok) ভিডিওর লিংক পাঠান!")

def download_video(update: Update, context: CallbackContext):
    url = update.message.text.strip()
    
    if not url.startswith(("http://", "https://")):
        return

    msg = update.message.reply_text("⏳ Processing video... Please wait!")
    output_filename = f"video_{update.message.message_id}.mp4"

    # --- Strategy 1: Try External API (Bypasses Cloud IP Block for YT & Pinterest) ---
    try:
        api_endpoints = [
            "https://api.cobalt.tools/api/json",
            "https://co.wuk.sh/api/json"
        ]
        headers = {
            "Accept": "application/json", 
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
        }
        payload = {"url": url, "vQuality": "720"}

        for api in api_endpoints:
            res = requests.post(api, json=payload, headers=headers, timeout=10)
            data = res.json()

            if data.get("status") in ["stream", "redirect"]:
                update.message.reply_video(video=data.get("url"), caption="✅ Downloaded successfully!")
                msg.delete()
                return
            elif data.get("status") == "picker":
                picker_items = data.get("picker", [])
                if picker_items:
                    update.message.reply_video(video=picker_items[0].get("url"), caption="✅ Downloaded successfully!")
                    msg.delete()
                    return
    except Exception:
        pass # API fail করলে স্থানীয় yt-dlp চেষ্টা করবে

    # --- Strategy 2: Native yt-dlp with Mobile Bypass Headers ---
    ydl_opts = {
        'format': 'bestvideo+bestaudio/best',
        'outtmpl': output_filename,
        'max_filesize': 50 * 1024 * 1024,
        'quiet': True,
        'no_warnings': True,
        'check_certificate': False,
        'http_headers': {
            'User-Agent': 'Mozilla/5.0 (iPhone; CPU iPhone OS 16_6 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/16.6 Mobile/15E148 Safari/604.1',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-us',
        },
        'extractor_args': {
            'youtube': {
                'player_client': ['ios', 'android', 'mweb'],
            }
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
            return
        else:
            msg.edit_text("❌ ভিডিও প্রসেস করতে ব্যর্থ হয়েছে। ফাইল ৫০MB-এর বড় হতে পারে।")

    except Exception as e:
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
