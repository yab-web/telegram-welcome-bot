import asyncio
import html
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatMemberStatus
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    ChatMemberHandler,
    CommandHandler,
    ContextTypes,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
AUTO_DELETE_SECONDS = int(os.environ.get("WELCOME_AUTO_DELETE_SECONDS", "60"))
DISMISS_CALLBACK_DATA = "dismiss_welcome"


class HealthCheckHandler(BaseHTTPRequestHandler):
    def _send_ok(self):
        self.send_response(200)
        self.send_header("Content-type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(b"OK")

    def do_GET(self):
        self._send_ok()

    def do_HEAD(self):
        self._send_ok()

    def log_message(self, format, *args):
        pass


def start_health_server():
    port = int(os.environ.get("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()


def _build_mention(user) -> str:
    if not user:
        return "ውድ አባል"
    display_name = html.escape(user.full_name or (f"@{user.username}" if user.username else "ውድ አባል"))
    if user.id:
        return f'<a href="tg://user?id={user.id}">{display_name}</a>'
    return display_name


async def _delete_message_by_ids(bot, chat_id: int, message_id: int):
    try:
        await bot.delete_message(chat_id=chat_id, message_id=message_id)
    except TelegramError as exc:
        logger.debug("መልእክቱን ማጥፋት አልተቻለም (ምናልባት ቀድሞ በበተን ጠፍቶ ሊሆን ይችላል): %s", exc)


async def _delete_message_after_delay(context: ContextTypes.DEFAULT_TYPE):
    data = context.job.data or {}
    chat_id = data.get("chat_id")
    message_id = data.get("message_id")
    if chat_id and message_id:
        await _delete_message_by_ids(context.bot, chat_id, message_id)


async def _delete_message_fallback_task(bot, chat_id: int, message_id: int, delay: int):
    await asyncio.sleep(delay)
    await _delete_message_by_ids(bot, chat_id, message_id)


async def greet_new_member(update: Update, context: ContextTypes.DEFAULT_TYPE):
    member_update = update.chat_member
    if not member_update:
        return

    old_status = member_update.old_chat_member.status
    new_status = member_update.new_chat_member.status
    new_user = member_update.new_chat_member.user

    if new_user.is_bot:
        return

    was_member = old_status in {
        ChatMemberStatus.MEMBER,
        ChatMemberStatus.ADMINISTRATOR,
        ChatMemberStatus.OWNER,
        ChatMemberStatus.RESTRICTED,
    }
    is_now_member = new_status in {
        ChatMemberStatus.MEMBER,
        ChatMemberStatus.ADMINISTRATOR,
        ChatMemberStatus.OWNER,
        ChatMemberStatus.RESTRICTED,
    }

    if was_member or not is_now_member:
        return

    mention = _build_mention(new_user)

    welcome_text = (
        f"ሰላም {mention}! 🙏❤️\n\n"
        "ይህ <b>እነሆኝ የጸሎት ሕብረት</b> ነው፤ ስለተቀላቀሉን እጅግ በጣም ደስተኞች ነን!\n\n"
        "ይህ ሕብረት (<b>ኢሳ 6/8</b>) መሪ ቃል ያደረገ ልዩ የጸሎት ሕብረት ነው። "
        "በዚህ ሕብረት ላይ የምናደርጋቸው ነገሮች እንዳለ ወጣቱን ያማከለ እና ህልውናውን ተኮር ያደረገ፣ "
        "ልክ እንደ ባሪያው <i>«እነሆኝ»</i> የሚል ትውልድን ማፍራት ነው። ስለሆነም አብራችሁን በጸሎት ለመትጋት "
        "ከጎናችን ስለሆናችሁ እና የዚህ ሕብረት አካል ስለሆናችሁ እጅግ በጣም ደስተኞች 🔥❤️ ነን!\n\n"
        "የምንገናኝባቸው እና አንድ ላይ በጌታ ፊት የምናሳልፍባቸው ጊዜ 🔥🔥 "
        "<b>ወር በገባ የመጀመሪያውን ቅዳሜ</b> ይሆናል! 🔥🔥\n"
        "ስለሆነም በእነዚህ በወር አንዴ እየተገናኘን በጌታ ፊት እናሳልፍ።\n\n"
        "📍 <b>ቦታ፦</b> በለኩ ኩሌ ቃለ ሕይወት ቤተ ክርስቲያን\n"
        "📞 <b>ለበለጠ መረጃ፦</b> 0944443319 ይደውሉ\n\n"
        "እንዲሁም ደግሞ የራሳችሁን ትክክለኛ መረጃ ከዚህ በታች ባለው ሊንክ ይላኩልን ከዚህ በፊት ከሞሉ ደግመው መሙላት አይጠበቅቦትም፦\n"
        "https://majestic-otter-eb8ae7.netlify.app\n\n"
        "ተባረኩልን! ጥያቄ ካሎት inbox: @yabuti10\n\n"
        "✅ @tiktok.com lekukule ብላችሁ የTikTok አካውንታችንን ፈልጉ።"
        "✅ Follow አድርጉ።"
        "✅ Like እና Comment በማድረግ ተሳተፉ።"
        "✅ Share እና Copy Link በማድረግ ለሌሎች አድርሱ።"
        "📌 <b>ማስታወሻ፦</b> መልእክቱን አንብበው ሲጨርሱ ከታች ያለውን <b>«✅ ተነቧል / አጥፋው»</b> "
        "የሚለውን በተን ይንኩ — ሲነኩት ወዲያውኑ ይጠፋል! (ባይነካም ከ 1 ደቂቃ በኋላ በራሱ ይጠፋል።)"
    )

    keyboard = InlineKeyboardMarkup(
        [[InlineKeyboardButton("✅ ተነቧል / አጥፋው", callback_data=DISMISS_CALLBACK_DATA)]]
    )

    try:
        sent_msg = await context.bot.send_message(
            chat_id=update.effective_chat.id,
            text=welcome_text,
            parse_mode="HTML",
            reply_markup=keyboard,
        )
    except TelegramError as exc:
        logger.warning("የእንኳን ደህና መጣችሁ መልእክት መላክ አልተቻለም: %s", exc)
        return

    if AUTO_DELETE_SECONDS > 0:
        if context.job_queue:
            context.job_queue.run_once(
                _delete_message_after_delay,
                when=AUTO_DELETE_SECONDS,
                data={"chat_id": sent_msg.chat_id, "message_id": sent_msg.message_id},
                name=f"del_welcome_{sent_msg.chat_id}_{sent_msg.message_id}",
            )
        else:
            asyncio.create_task(
                _delete_message_fallback_task(
                    context.bot,
                    sent_msg.chat_id,
                    sent_msg.message_id,
                    AUTO_DELETE_SECONDS,
                )
            )


async def handle_dismiss_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    if not query:
        return

    msg = query.message
    if not msg:
        await query.answer()
        return

    clicker_id = query.from_user.id if query.from_user else None
    is_admin = False
    if clicker_id:
        try:
            chat_member = await context.bot.get_chat_member(msg.chat_id, clicker_id)
            is_admin = chat_member.status in {
                ChatMemberStatus.ADMINISTRATOR,
                ChatMemberStatus.OWNER,
            }
        except TelegramError:
            is_admin = False

    mentioned_new_user = bool(
        msg.entities
        and any(ent.user and ent.user.id == clicker_id for ent in msg.entities)
    )

    if not (is_admin or mentioned_new_user):
        await query.answer("ይህን በተን አዲሱ አባል ወይም አስተዳዳሪ ብቻ ማጥፋት ይችላል።", show_alert=False)
        return

    try:
        await context.bot.delete_message(chat_id=msg.chat_id, message_id=msg.message_id)
        await query.answer("ተጠፍቷል")
    except TelegramError as exc:
        logger.warning("መልእክቱን በበተን ማጥፋት አልተቻለም: %s", exc)
        await query.answer("ማጥፋት አልተቻለም (የቦቱን Admin ፍቃድ ያረጋግጡ)።", show_alert=True)


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message:
        await update.message.reply_text("ቦቱ በንቃት እየሰራ ነው።")


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN environment variable አልተቀመጠም።")

    start_health_server()
    logger.info("ቦቱ በ Render ላይ መስራት ጀምሯል...")

    app = Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(ChatMemberHandler(greet_new_member, ChatMemberHandler.CHAT_MEMBER))
    app.add_handler(CallbackQueryHandler(handle_dismiss_callback, pattern=f"^{DISMISS_CALLBACK_DATA}$"))

    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
