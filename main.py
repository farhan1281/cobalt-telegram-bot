import os
import requests
import threading
from flask import Flask
from telegram import Update
from telegram.ext import Updater, CommandHandler, MessageHandler, Filters, CallbackContext

# Flask Server for Render Keep-Alive
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is active!"

def run_web_server():
    port = int(os.environ.get('PORT', 10000))
    app.run(host='0.0.0.0', port=port)

# Telegram Bot Token
TOKEN = os.environ.get("BOT_TOKEN")

def start(update: Update, context: CallbackContext):
    update.message.reply_text("👋 স্বাগতম! যেকোনো সোশ্যাল মিডিয়া (YouTube, Facebook, Insta, TikTok) ভিডিওর লিংক পাঠান, আমি নামিয়ে দিচ্ছি!")

def download_video(update: Update, context: CallbackContext):
    url = update.message.text.strip()
    
    if not url.startswith(("http://", "https://")):
        return

    msg = update.message.reply_text("⏳ Processing video... Please wait!")
    
    # Using Cobalt API to bypass Bot/Cookie protections
    api_url = "https://api.cobalt.tools/api/json"
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json"
    }
    payload = {
        "url": url,
        "videoQuality": "720"
    }

    try:
        response = requests.post(api_url, json=payload, headers=headers)
        data = response.json()

        if data.get("status") in ["stream", "redirect"]:
            video_link = data.get("url")
            update.message.reply_video(video=video_link, caption="✅ Downloaded successfully!")
            msg.delete()
        elif data.get("status") == "picker":
            # If multiple qualities/photos available, send the first video
            picker_items = data.get("picker", [])
            video_link = picker_items[0].get("url")
            update.message.reply_video(video=video_link, caption="✅ Downloaded successfully!")
            msg.delete()
        else:
            msg.edit_text("❌ ভিডিও ডাউনলোডে সমস্যা হয়েছে। অনুগ্রহ করে লিংকটি সঠিক কি না পরীক্ষা করুন।")

    except Exception as e:
        msg.edit_text(f"❌ Error occurred: {str(e)[:100]}")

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
