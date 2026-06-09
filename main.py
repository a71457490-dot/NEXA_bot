import sqlite3
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters

# ⚠️ اینجا توکن رو بذار (بعد از تغییر تو BotFather)
TOKEN = "8598801549:AAH_twGiEVR9LuqEOvLNwAY0WUmo7R4pJek"

OWNER_ID = 8508899850
BOT_NAME = "NEXA"

# ================= DATABASE =================
conn = sqlite3.connect("nexa.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("CREATE TABLE IF NOT EXISTS admins (user_id INTEGER)")
cur.execute("CREATE TABLE IF NOT EXISTS banned (user_id INTEGER)")
cur.execute("CREATE TABLE IF NOT EXISTS groups (chat_id INTEGER, enabled INTEGER)")
conn.commit()

cur.execute("INSERT OR IGNORE INTO admins VALUES (?)", (OWNER_ID,))
conn.commit()

# ================= MEMORY =================
group_locked = {}

# ================= HELPERS =================
def is_admin(uid):
    cur.execute("SELECT 1 FROM admins WHERE user_id=?", (uid,))
    return cur.fetchone() is not None

def is_banned(uid):
    cur.execute("SELECT 1 FROM banned WHERE user_id=?", (uid,))
    return cur.fetchone() is not None

def group_enabled(chat_id):
    cur.execute("SELECT enabled FROM groups WHERE chat_id=?", (chat_id,))
    row = cur.fetchone()
    return row and row[0] == 1

def set_group(chat_id, state):
    cur.execute("DELETE FROM groups WHERE chat_id=?", (chat_id,))
    cur.execute("INSERT INTO groups VALUES (?,?)", (chat_id, state))
    conn.commit()

def role(uid):
    if uid == OWNER_ID:
        return "👑 OWNER"
    elif is_admin(uid):
        return "🛡 ADMIN"
    return "👤 USER"

# ================= MENU =================
def page1(uid):
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("💬 چت", callback_data="chat")],
        [InlineKeyboardButton("🎮 سرگرمی", callback_data="fun")],
        [InlineKeyboardButton("📖 راهنما", callback_data="help")],
        [InlineKeyboardButton("➡️ بعدی", callback_data="page2")]
    ])

def page2(uid):
    buttons = [
        [InlineKeyboardButton("👑 ادمین", callback_data="admin")],
        [InlineKeyboardButton("📊 وضعیت", callback_data="status")],
        [InlineKeyboardButton("⬅️ قبلی", callback_data="page1")]
    ]
    if uid == OWNER_ID:
        buttons.append([InlineKeyboardButton("🔒 قفل گروه", callback_data="lock_menu")])
    return InlineKeyboardMarkup(buttons)

# ================= START =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    uid = update.effective_user.id

    keyboard = [
        [InlineKeyboardButton("🚀 ورود به منو", callback_data="page1")]
    ]

    await update.message.reply_text(
        f"👋 سلام من {BOT_NAME} هستم 🤖",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ================= CALLBACK =================
async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):

    q = update.callback_query
    await q.answer()

    uid = q.from_user.id
    chat_id = q.message.chat.id

    if q.data == "page1":
        await q.message.edit_text("📱 صفحه 1", reply_markup=page1(uid))
        return

    if q.data == "page2":
        await q.message.edit_text("📱 صفحه 2", reply_markup=page2(uid))
        return

    if q.data == "fun":
        await q.message.edit_text(
            random.choice(["🎲 تاس: 6", "🔮 فال خوب", "😂 جوک", "📖 داستان"]),
            reply_markup=page1(uid)
        )

    if q.data == "help":
        await q.message.edit_text("📖 راهنما ربات", reply_markup=page1(uid))

    if q.data == "chat":
        await q.message.edit_text("💬 چت فعال شد", reply_markup=page1(uid))

    if q.data == "status":
        await q.message.edit_text(f"📊 نقش: {role(uid)}", reply_markup=page2(uid))

    if q.data == "lock_menu":
        if uid != OWNER_ID:
            await q.message.edit_text("❌ فقط OWNER")
            return

        keyboard = [
            [InlineKeyboardButton("🔒 قفل", callback_data="lock")],
            [InlineKeyboardButton("🔓 باز", callback_data="unlock")],
            [InlineKeyboardButton("⬅️ برگشت", callback_data="page2")]
        ]

        await q.message.edit_text("🔐 کنترل گروه", reply_markup=InlineKeyboardMarkup(keyboard))
        return

    if q.data == "lock":
        group_locked[chat_id] = True
        await q.message.edit_text("🔒 گروه قفل شد", reply_markup=page2(uid))

    if q.data == "unlock":
        group_locked[chat_id] = False
        await q.message.edit_text("🔓 گروه باز شد", reply_markup=page2(uid))

# ================= GROUP =================
async def group_control(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not update.message:
        return

    chat_id = update.effective_chat.id
    uid = update.effective_user.id

    text = update.message.text.lower()

    if text == "فعال":
        set_group(chat_id, 1)

        keyboard = [
            [InlineKeyboardButton("📱 منو", callback_data="page1")],
            [InlineKeyboardButton("📢 کانال", url="https://t.me/YourChannel")]
        ]

        await update.message.reply_text("🟢 ربات فعال شد", reply_markup=InlineKeyboardMarkup(keyboard))

    if text == "غیرفعال":
        set_group(chat_id, 0)
        await update.message.reply_text("🔴 ربات خاموش شد")

# ================= RUN =================
app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CallbackQueryHandler(buttons))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, group_control))

print("🚀 BOT RUNNING")
app.run_polling()
