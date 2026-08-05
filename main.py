import os
import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

BOT_TOKEN = os.environ.get("BOT_TOKEN")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("হ্যালো! যেকোনো সোশ্যাল মিডিয়া ভিডিওর লিংক পাঠান, আমি ওয়াটারমার্ক ছাড়া ডাউনলোড লিংক এনে দিচ্ছি।")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()
    
    if not url.startswith("http"):
        await update.message.reply_text("দয়া করে একটি সঠিক ভিডিও লিংক পাঠান।")
        return

    msg = await update.message.reply_text("ভিডিও প্রসেস করা হচ্ছে, কিছুক্ষণ অপেক্ষা করুন...")

    try:
        response = requests.post(
            "https://api.cobalt.tools/api/json",
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json"
            },
            json={"url": url},
            timeout=30
        )
        
        data = response.json()
        
        if "url" in data:
            download_url = data["url"]
            await msg.edit_text(f"আপনার ভিডিও তৈরি!\n\n[এখানে চাপ দিয়ে ডাউনলোড করুন]({download_url})", parse_mode="Markdown")
        else:
            await msg.edit_text("দুঃখিত, ভিডিওটি প্রসেস করা সম্ভব হয়নি। লিংকটি আবার চেক করুন।")
            
    except Exception as e:
        await msg.edit_text("কোথাও কোনো সমস্যা হয়েছে! কিছুক্ষণ পর আবার চেষ্টা করুন।")

if __name__ == "__main__":
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    print("Bot is running...")
    app.run_polling()
