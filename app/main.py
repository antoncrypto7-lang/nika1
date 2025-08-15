import os, asyncio, re
from datetime import time
from zoneinfo import ZoneInfo
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

from .config import BOT_TOKEN, MODEL, TZ, CHECKIN_HOUR
from .db import init_db, upsert_user, get_user, add_note, last_notes
from .llm import chat
from .prompts import SYSTEM_CORE, ONBOARDING_SCRIPT, REPLY_GUIDE
from .safety import CRISIS_HINT
from .utils import hour_to_time

WELCOME = "Привет! Я твоя ИИ‑подруга. Помогаю бережно, без осуждения. Давай настроимся? Напиши /start ещё раз, если нужно заново."

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    name = (update.effective_user.first_name or "").strip()
    upsert_user(uid, name=name, tz=TZ, checkin_hour=CHECKIN_HOUR)
    await update.message.reply_text(WELCOME + "\n\n" + ONBOARDING_SCRIPT)

async def cmd_profile(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    user = get_user(uid)
    if not user:
        await update.message.reply_text("Профиль не найден. Отправь /start.")
        return
    msg = (f"Имя: {user.get('name')}\nТон: {user.get('tone')}\nТемы: {user.get('topics')}\n"
           f"Границы: {user.get('boundaries')}\nЧас чек‑ина: {user.get('checkin_hour')}\nЧас.пояс: {user.get('tz')}")
    await update.message.reply_text(msg)

async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Команды: /start /profile /help /erase /reset /checkin_now /sethour <0-23>\n"
                                    "Я пишу тебе каждое утро с тёплым вопросом. Командой /checkin_now можно запустить проверку сразу.")
    await update.message.reply_text("Команды: /start /profile /help /erase /reset\nЯ пишу тебе каждое утро с тёплым вопросом.")

async def cmd_erase(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # Простейшее удаление файла БД (MVP). В проде — per‑user wipe.
    from .db import DB_PATH
    try:
        os.remove(DB_PATH)
        await update.message.reply_text("Все данные удалены. Начнём сначала: /start")
        init_db()
    except FileNotFoundError:
        await update.message.reply_text("Данных не было. Нажми /start.")
    except Exception:
        await update.message.reply_text("Не получилось удалить. Попробуй позже.")

async def cmd_reset(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    upsert_user(uid, tone="тёплый поддерживающий", boundaries="избегать медицины/эротики/оскорблений", topics="самочувствие,учёба/работа,отношения,привычки")
    await update.message.reply_text("Настройки тона/границ сброшены к безопасным по умолчанию.")

async def cmd_checkin_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    user = get_user(uid)
    prompt = "Доброе утро 🌿 Как настроение по шкале 1–5? Что важного сегодня хочешь сделать? (Я напомню вечером.)"
    await update.message.reply_text(prompt)

async def cmd_sethour(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if not context.args:
        await update.message.reply_text("Укажи час 0–23, например: /sethour 9")
        return
    try:
        h = int(context.args[0]); h = max(0, min(23, h))
    except Exception:
        await update.message.reply_text("Не удалось распознать число. Пример: /sethour 8")
        return
    from .db import upsert_user as up_u
    up_u(uid, checkin_hour=h)
    user = get_user(uid)
    await schedule_checkin(context.application, update.effective_chat.id, user)
    await update.message.reply_text(f"Записала час ежедневного сообщения: {h}:00")

async def daily_checkin(context: ContextTypes.DEFAULT_TYPE):
    chat_id = context.job.chat_id
    uid = int(context.job.name.split("_")[-1])
    user = get_user(uid)
    hour = user.get("checkin_hour", 9) if user else 9
    prompt = f"Доброе утро 🌿 Как настроение по шкале 1–5? Что важного сегодня хочешь сделать? (Я напомню вечером.)"
    await context.bot.send_message(chat_id, prompt)

async def schedule_checkin(application: Application, chat_id:int, user:dict):
    tz = user.get("tz") or TZ
    h = int(user.get("checkin_hour") or CHECKIN_HOUR)
    t = hour_to_time(h, tz)
    name = f"checkin_{chat_id}"
    for job in application.job_queue.get_jobs_by_name(name):
        job.schedule_removal()
    application.job_queue.run_daily(daily_checkin, t, chat_id=chat_id, name=name)

def parse_onboarding(uid:int, text:str):
    # Наивный парсер ответов на онбординг одним сообщением
    tone = None; topics = None; boundaries = None; hour = None; name = None
    m = re.search(r"меня зовут[:\s]+(.+)", text, re.I)
    if m: name = m.group(1).strip()
    if "тон" in text.lower():
        tone = text.split("тон")[-1][:120]
    m = re.search(r"(темы|интересны)[:\s]+(.+)", text, re.I)
    if m: topics = m.group(2).strip()
    m = re.search(r"(избегать|границ)[^\d]*[:\s]+(.+)", text, re.I)
    if m: boundaries = m.group(2).strip()
    m = re.search(r"(час|time|hour)[^\d]*(\d{{1,2}})", text, re.I)
    if m: hour = max(0, min(23, int(m.group(2))))
    return dict(name=name, tone=tone, topics=topics, boundaries=boundaries, checkin_hour=hour)

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()
    user = get_user(uid)
    if user is None:
        upsert_user(uid, tz=TZ, checkin_hour=CHECKIN_HOUR)
        user = get_user(uid)

    # Кризисные ключи (MVP)
    crisis_kw = ["не хочу жить", "убить себя", "суицид", "самоповреж"]
    if any(k in text.lower() for k in crisis_kw):
        await update.message.reply_text(CRISIS_HINT)
        add_note(uid, text, mood=None)
        return

    # Если это ответы на онбординг (1 сообщение)
    if "тон" in text.lower() or "темы" in text.lower() or "избег" in text.lower() or "час" in text.lower():
        prefs = parse_onboarding(uid, text)
        clean = {k:v for k,v in prefs.items() if v}
        if clean:
            from .db import upsert_user as up_u
            up_u(uid, **clean)
            user = get_user(uid)
            await schedule_checkin(context.application, update.effective_chat.id, user)
            await update.message.reply_text("Записала твои настройки. Спасибо!")

    # Сохраним заметку и получим ответ ИИ
    add_note(uid, text, mood=None)
    notes = last_notes(uid, limit=8)
    context_blob = f"Профиль: имя={user.get('name')}, тон={user.get('tone')}, темы={user.get('topics')}, границы={user.get('boundaries')}."
    history_blob = "\n".join([f"- [{n['ts']}] ({n['mood']}) {n['text']}" for n in notes[::-1]])

    system = SYSTEM_CORE + "\n\n" + f"Учти пожелания: ТОН={user.get('tone')}; ГРАНИЦЫ={user.get('boundaries')}; ДОПУСТИМЫЕ ТЕМЫ={user.get('topics')}." + "\n" + REPLY_GUIDE
    user_msg = f"{context_blob}\nПоследние заметки:\n{history_blob}\n\nСообщение: {text}"
    try:
        resp = chat(MODEL, system, [{"role":"user","content": user_msg}], max_tokens=350)
    except Exception as e:
        resp = "Сегодня я слегка перегружена, но рядом с тобой. Давай попробуем ещё раз позже."
    await update.message.reply_text(resp)

async def on_post_init(app: Application):
    # Ничего, но можем прогревать модель или проверять ключи
    pass

def main():
    init_db()
    application = Application.builder().token(BOT_TOKEN).post_init(on_post_init).build()
    application.add_handler(CommandHandler("start", cmd_start))
    application.add_handler(CommandHandler("profile", cmd_profile))
    application.add_handler(CommandHandler("help", cmd_help))
    application.add_handler(CommandHandler("erase", cmd_erase))
    application.add_handler(CommandHandler("reset", cmd_reset))
    application.add_handler(CommandHandler("checkin_now", cmd_checkin_now))
    application.add_handler(CommandHandler("sethour", cmd_sethour))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    # Плановый ежедневный чек‑ин для каждого чата будет устанавливаться после онбординга.
    application.run_polling()

if __name__ == "__main__":
    main()
