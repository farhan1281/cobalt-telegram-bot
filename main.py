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
    return "Bot is alive and running!"

def run_web_server():
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)

TOKEN = os.environ.get("BOT_TOKEN")

def start(update: Update, context: CallbackContext):
    update.message.reply_text("👋 অল-ইন-ওয়ান ডাউনলোডার বটে স্বাগতম!\n\nযেকোনো সোশ্যাল মিডিয়া (YouTube, FB, Insta, TikTok, Pinterest) ভিডিও লিংক পাঠান!")

def download_video(update: Update, context: CallbackContext):
    url = update.message.text.strip()
    
    if not url.startswith(("http://", "https://")):
        return

    msg = update.message.reply_text("⏳ Processing video... Please wait!")
    output_filename = f"video_{update.message.message_id}.mp4"

    # --- Step 1: Cobalt New v10 API (Fastest & Supports All Platforms) ---
    try:
        cobalt_headers = {
            "Accept": "application/json",
            "Content-Type": "application/json"
        }
        cobalt_payload = {
            "url": url,
            "videoQuality": "720"
        }
        
        # New Cobalt API Endpoint
        res = requests.post("https://api.cobalt.tools/", json=cobalt_payload, headers=cobalt_headers, timeout=12)
        data = res.json()

        if data.get("status") in ["stream", "redirect"]:
            update.message.reply_video(video=data.get("url"), caption="✅ Downloaded successfully!")
            msg.delete()
            return
        elif data.get("status") == "picker":
            picker_items = data.get("picker", [])
            if picker_items and picker_items[0].get("url"):
                update.message.reply_video(video=picker_items[0].get("url"), caption="✅ Downloaded successfully!")
                msg.delete()
                return
    except Exception:
        pass # Cobalt কাজ না করলে yt-dlp ট্রাই করবে

    # --- Step 2: Native yt-dlp Engine (Fallback) ---
    ydl_opts = {
        'format': 'best',
        'outtmpl': output_filename,
        'max_filesize': 50 * 1024 * 1024, # 50MB Telegram Limit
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
            return
        else:
            msg.edit_text("❌ ভিডিও প্রসেস করা যায়নি। ফাইল ৫০MB-এর বড় হতে পারে।")

    except Exception as e:
        err_msg = str(e)
        if "File size" in err_msg or "max_filesize" in err_msg:
            msg.edit_text("❌ ভিডিওটি ৫০MB-এর চেয়ে বড়। টেলিগ্রাম বটের সীমাবদ্ধতার কারণে পাঠানো যাচ্ছে না।")
        else:
            msg.edit_text("❌ ডাউনলোডে সমস্যা হয়েছে। লিংকটি সঠিক ও পাবলিক কি না যাচাই করুন।")
        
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
