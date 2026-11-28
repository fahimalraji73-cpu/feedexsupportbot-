import os
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import Update
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    filters, ContextTypes
)

# ==========================================
# এখানে আপনার তথ্য দিন
# ==========================================
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"   # BotFather থেকে পাওয়া টোকেন
ADMIN_ID = 123456789                # আপনার Telegram ID (userinfobot থেকে)
# ==========================================

# Render এর পোর্ট লাইভ রাখার জন্য ফেক সার্ভার
class DummyServer(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running!")

def run_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(('0.0.0.0', port), DummyServer)
    server.serve_forever()

# ---------- USER SIDE ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user.id == ADMIN_ID:
        await update.message.reply_text(
            "👋 Admin panel\n\n"
            "User থেকে মেসেজ আসলে আপনি সরাসরি reply দিতে পারবেন।\n"
            "Reply দিতে user এর মেসেজে **Reply** করুন অথবা /reply <user_id> <message>"
        )
        return

    await update.message.reply_text(
        f"👋 হ্যালো {user.first_name}!\n\n"
        "আপনি এখন admin এর সাথে live chat করতে পারবেন।\n"
        "আপনার মেসেজ লিখুন, admin দেখতে পাবেন।"
    )
    # Admin কে জানানো
    try:
        await context.bot.send_message(
            ADMIN_ID,
            f"🟢 নতুন user এসেছে:\n"
            f"Name: {user.full_name}\n"
            f"ID: `{user.id}`\n"
            f"Username: @{user.username if user.username else 'N/A'}",
            parse_mode="Markdown"
        )
    except:
        pass

# ---------- MESSAGE HANDLER ----------
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message
    user = update.effective_user

    # ---- ADMIN থেকে আসছে ----
    if user.id == ADMIN_ID:
        # Case 1: Reply করা হয়েছে কোন user এর মেসেজে
        if msg.reply_to_message and msg.reply_to_message.text:
            text = msg.reply_to_message.text
            match = re.search(r"ID:\s*(\d+)", text)
            if match:
                target_id = int(match.group(1))
                await context.bot.send_message(
                    target_id,
                    f"💬 Admin: {msg.text}"
                )
                await msg.reply_text("✅ পাঠানো হয়েছে")
                return
            await msg.reply_text("❌ User ID পাওয়া যায়নি। /reply <user_id> <msg> ব্যবহার করুন")
            return

        # Case 2: /reply command
        if msg.text and msg.text.startswith("/reply"):
            parts = msg.text.split(maxsplit=2)
            if len(parts) < 3:
                await msg.reply_text("ব্যবহার: /reply <user_id> <message>")
                return
            try:
                target_id = int(parts[1])
                text_to_send = parts[2]
                await context.bot.send_message(target_id, f"💬 Admin: {text_to_send}")
                await msg.reply_text("✅ পাঠানো হয়েছে")
            except Exception as e:
                await msg.reply_text(f"❌ Error: {e}")
            return

        await msg.reply_text(
            "ℹ️ User কে reply দিতে:\n"
            "1) User এর মেসেজে Reply করুন, অথবা\n"
            "2) /reply <user_id> <message>"
        )
        return

    # ---- USER থেকে আসছে ----
    try:
        await context.bot.forward_message(
            chat_id=ADMIN_ID,
            from_chat_id=msg.chat_id,
            message_id=msg.message_id
        )
        await context.bot.send_message(
            ADMIN_ID,
            f"⬆️ উপরের মেসেজটি এই user থেকে:\nID: `{user.id}`\nName: {user.full_name}",
            parse_mode="Markdown"
        )
        await msg.reply_text("✅ আপনার মেসেজ admin এর কাছে পাঠানো হয়েছে")
    except Exception as e:
        await msg.reply_text("❌ মেসেজ পাঠাতে সমস্যা হয়েছে")
        print(e)

# ---------- MAIN ----------
def main():
    # Render এর জন্য ফেক সার্ভার চালু
    threading.Thread(target=run_server, daemon=True).start()
    
    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, handle_message))
    app.add_handler(MessageHandler(filters.COMMAND, handle_message))
    print("Bot চালু হয়েছে...")
    app.run_polling()

if __name__ == "__main__":
    main()
