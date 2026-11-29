import asyncio
import html

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    BotCommand
)

from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ContextTypes
)

from config import TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
from monitor import check_calendar, is_available


PAGE_SIZE = 4


# =========================
# ACCESS CONTROL
# =========================

def is_authorized(update: Update):
    chat = update.effective_chat

    if chat is None:
        return False

    return str(chat.id) == str(TELEGRAM_CHAT_ID)


async def deny_access(update: Update):
    if update.callback_query:
        await update.callback_query.answer(
            "Access denied",
            show_alert=True
        )
    elif update.effective_message:
        await update.effective_message.reply_text(
            "⛔ Access denied."
        )


# =========================
# UI
# =========================

def home_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📅 Расписание",
                callback_data="schedule:0"
            )
        ],
        [
            InlineKeyboardButton(
                "🔄 Проверить сейчас",
                callback_data="check"
            )
        ],
        [
            InlineKeyboardButton(
                "📊 Статистика",
                callback_data="stats"
            ),
            InlineKeyboardButton(
                "❓ Помощь",
                callback_data="help"
            )
        ]
    ])


def back_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🏠 Главное меню",
                callback_data="home"
            )
        ]
    ])


def schedule_keyboard(page, total_pages):
    buttons = []

    navigation = []

    if page > 0:
        navigation.append(
            InlineKeyboardButton(
                "⬅️",
                callback_data=f"schedule:{page - 1}"
            )
        )

    navigation.append(
        InlineKeyboardButton(
            f"{page + 1}/{total_pages}",
            callback_data="page_info"
        )
    )

    if page < total_pages - 1:
        navigation.append(
            InlineKeyboardButton(
                "➡️",
                callback_data=f"schedule:{page + 1}"
            )
        )

    buttons.append(navigation)

    buttons.append([
        InlineKeyboardButton(
            "🔄 Проверить сейчас",
            callback_data="check"
        )
    ])

    buttons.append([
        InlineKeyboardButton(
            "🏠 Главное меню",
            callback_data="home"
        )
    ])

    return InlineKeyboardMarkup(buttons)


# =========================
# SESSION FORMATTING
# =========================

def format_session(session, index=None):
    university = html.escape(
        session.get("UNIVERSITÀ", "Unknown")
    )

    city = html.escape(
        session.get("CITTÀ", "Unknown")
    )

    modality = html.escape(
        session.get("MODALITÀ", "Unknown")
    )

    exam_date = html.escape(
        session.get("DATA TEST", "Unknown")
    )

    deadline = html.escape(
        session.get("FINE ISCRIZIONI", "Unknown")
    )

    seats = html.escape(
        session.get("POSTI", "---")
    )

    status = html.escape(
        session.get("STATO", "Unknown")
    )

    available = is_available(session)

    indicator = "🟢" if available else "🔴"

    heading = f"<b>{index}. {university}</b>" if index else (
        f"<b>{university}</b>"
    )

    return (
        f"{indicator} {heading}\n"
        f"📍 {city}\n"
        f"🖥 {modality}\n"
        f"📅 Экзамен: {exam_date}\n"
        f"⏳ Регистрация до: {deadline}\n"
        f"🎟 Места: {seats}\n"
        f"📌 Статус: {status}"
    )


# =========================
# HOME
# =========================

async def show_home(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update):
        await deny_access(update)
        return

    text = (
        "╔══════════════════════╗\n"
        "   <b>CISIA MONITOR</b>\n"
        "   <i>CENT-S Examination Tracker</i>\n"
        "╚══════════════════════╝\n\n"
        "🟢 <b>Мониторинг активен</b>\n\n"
        "Отслеживаем календарь CISIA CENT-S.\n"
        "Форматы: CENT@UNI и CENT@CASA.\n"
        "Интервал автоматической проверки: 5 минут.\n\n"
        "Выбери действие:"
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=home_keyboard(),
            parse_mode="HTML"
        )
    else:
        await update.effective_message.reply_text(
            text=text,
            reply_markup=home_keyboard(),
            parse_mode="HTML"
        )


# =========================
# SCHEDULE
# =========================

async def show_schedule(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    page=0
):
    if not is_authorized(update):
        await deny_access(update)
        return

    message = update.effective_message

    if update.callback_query:
        message = update.callback_query.message

    try:
        result = await asyncio.to_thread(check_calendar)
        sessions = result["sessions"]

    except Exception as error:
        text = (
            "⚠️ <b>Ошибка загрузки расписания</b>\n\n"
            f"<code>{html.escape(str(error))}</code>"
        )

        if update.callback_query:
            await update.callback_query.edit_message_text(
                text=text,
                reply_markup=back_keyboard(),
                parse_mode="HTML"
            )
        else:
            await message.reply_text(
                text=text,
                reply_markup=back_keyboard(),
                parse_mode="HTML"
            )

        return

    total = len(sessions)

    if total == 0:
        text = "📅 Сессии не найдены."

        if update.callback_query:
            await update.callback_query.edit_message_text(
                text=text,
                reply_markup=back_keyboard()
            )
        else:
            await message.reply_text(
                text=text,
                reply_markup=back_keyboard()
            )

        return

    total_pages = max(
        1,
        (total + PAGE_SIZE - 1) // PAGE_SIZE
    )

    page = max(0, min(page, total_pages - 1))

    start = page * PAGE_SIZE
    end = start + PAGE_SIZE

    page_sessions = sessions[start:end]

    available_count = sum(
        1 for session in sessions
        if is_available(session)
    )

    text = (
        "📅 <b>CENT-S расписание</b>\n\n"
        f"Всего сессий: <b>{total}</b>\n"
        f"Доступно: <b>{available_count}</b>\n"
        f"Страница: <b>{page + 1}/{total_pages}</b>\n\n"
    )

    for i, session in enumerate(
        page_sessions,
        start=start + 1
    ):
        text += format_session(session, i)
        text += "\n\n━━━━━━━━━━━━━━━━━━\n\n"

    keyboard = schedule_keyboard(page, total_pages)

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )
    else:
        await message.reply_text(
            text=text,
            reply_markup=keyboard,
            parse_mode="HTML"
        )


# =========================
# MANUAL CHECK
# =========================

async def show_check(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not is_authorized(update):
        await deny_access(update)
        return

    message = update.effective_message

    if update.callback_query:
        message = update.callback_query.message

    if update.callback_query:
        await update.callback_query.edit_message_text(
            "🔄 Проверяю календарь CISIA..."
        )
    else:
        await message.reply_text(
            "🔄 Проверяю календарь CISIA..."
        )

    try:
        result = await asyncio.to_thread(check_calendar)

        sessions = result["sessions"]

        available = [
            session for session in sessions
            if is_available(session)
        ]

        unavailable = len(sessions) - len(available)

        text = (
            "🔍 <b>Результат проверки</b>\n\n"
            f"📋 Всего сессий: <b>{len(sessions)}</b>\n"
            f"🟢 Доступно: <b>{len(available)}</b>\n"
            f"🔴 Недоступно: <b>{unavailable}</b>\n\n"
        )

        if available:
            text += "<b>Доступные сессии:</b>\n\n"

            for session in available:
                text += format_session(session)
                text += "\n\n"

        else:
            text += (
                "Пока нет доступных мест.\n"
                "Мониторинг продолжает работать автоматически."
            )

        await message.reply_text(
            text=text,
            reply_markup=back_keyboard(),
            parse_mode="HTML"
        )

    except Exception as error:
        await message.reply_text(
            "⚠️ <b>Ошибка проверки</b>\n\n"
            f"<code>{html.escape(str(error))}</code>",
            reply_markup=back_keyboard(),
            parse_mode="HTML"
        )


# =========================
# STATISTICS
# =========================

async def show_statistics(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not is_authorized(update):
        await deny_access(update)
        return

    message = update.effective_message

    if update.callback_query:
        message = update.callback_query.message

    try:
        result = await asyncio.to_thread(check_calendar)

        sessions = result["sessions"]

        available = [
            session for session in sessions
            if is_available(session)
        ]

        uni_count = len(set(
            session.get("UNIVERSITÀ", "")
            for session in sessions
        ))

        uni_available = len(set(
            session.get("UNIVERSITÀ", "")
            for session in available
        ))

        uni_count_at_uni = sum(
            1 for session in sessions
            if "UNI" in session.get("MODALITÀ", "").upper()
        )

        uni_count_at_casa = sum(
            1 for session in sessions
            if "CASA" in session.get("MODALITÀ", "").upper()
        )

        text = (
            "📊 <b>CISIA MONITOR STATISTICS</b>\n\n"
            f"🏛 Университетов: <b>{uni_count}</b>\n"
            f"📋 Всего сессий: <b>{len(sessions)}</b>\n"
            f"🟢 Доступно: <b>{len(available)}</b>\n"
            f"🔴 Недоступно: <b>{len(sessions) - len(available)}</b>\n"
            f"🏫 CENT@UNI: <b>{uni_count_at_uni}</b>\n"
            f"🏠 CENT@CASA: <b>{uni_count_at_casa}</b>\n"
            f"🏛 Университетов с доступными сессиями: "
            f"<b>{uni_available}</b>\n\n"
            "⏱ Интервал автоматической проверки: 5 минут\n"
            "⚙️ Мониторинг: GitHub Actions"
        )

        await message.reply_text(
            text=text,
            reply_markup=back_keyboard(),
            parse_mode="HTML"
        )

    except Exception as error:
        await message.reply_text(
            "⚠️ Ошибка получения статистики:\n"
            f"<code>{html.escape(str(error))}</code>",
            reply_markup=back_keyboard(),
            parse_mode="HTML"
        )


# =========================
# HELP
# =========================

async def show_help(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    if not is_authorized(update):
        await deny_access(update)
        return

    text = (
        "❓ <b>Помощь</b>\n\n"
        "📅 <b>Расписание</b>\n"
        "Все найденные сессии CISIA CENT-S.\n\n"
        "🔄 <b>Проверить сейчас</b>\n"
        "Ручная проверка текущего календаря.\n"
        "Не отправляет уведомления о новых местах.\n\n"
        "📊 <b>Статистика</b>\n"
        "Общее количество университетов и сессий.\n\n"
        "🔔 <b>Автоматические уведомления</b>\n"
        "Бот проверяет календарь каждые 5 минут.\n"
        "Если сессия становится доступной, отправляет уведомление.\n\n"
        "🟢 CENT@UNI\n"
        "🟢 CENT@CASA\n\n"
        "Команды:\n"
        "/start - главное меню\n"
        "/schedule - расписание\n"
        "/check - ручная проверка\n"
        "/stats - статистика\n"
        "/help - помощь"
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text=text,
            reply_markup=back_keyboard(),
            parse_mode="HTML"
        )
    else:
        await update.effective_message.reply_text(
            text=text,
            reply_markup=back_keyboard(),
            parse_mode="HTML"
        )


# =========================
# COMMAND HANDLERS
# =========================

async def start_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await show_home(update, context)


async def schedule_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await show_schedule(update, context, page=0)


async def check_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await show_check(update, context)


async def stats_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await show_statistics(update, context)


async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    await show_help(update, context)


# =========================
# BUTTON HANDLER
# =========================

async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query

    if not is_authorized(update):
        await deny_access(update)
        return

    await query.answer()

    data = query.data

    if data == "home":
        await show_home(update, context)

    elif data == "check":
        await show_check(update, context)

    elif data == "stats":
        await show_statistics(update, context)

    elif data == "help":
        await show_help(update, context)

    elif data.startswith("schedule:"):
        page = int(data.split(":")[1])
        await show_schedule(update, context, page)

    elif data == "page_info":
        await query.answer(
            "Используй стрелки для переключения страниц."
        )


# =========================
# BOT INITIALIZATION
# =========================

async def post_init(application: Application):
    commands = [
        BotCommand("start", "Главное меню"),
        BotCommand("schedule", "Расписание экзаменов"),
        BotCommand("check", "Проверить доступность"),
        BotCommand("stats", "Статистика"),
        BotCommand("help", "Помощь")
    ]

    await application.bot.set_my_commands(commands)


def main():
    if not TELEGRAM_BOT_TOKEN:
        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is missing"
        )

    if not TELEGRAM_CHAT_ID:
        raise RuntimeError(
            "TELEGRAM_CHAT_ID is missing"
        )

    application = (
        Application.builder()
        .token(TELEGRAM_BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    application.add_handler(
        CommandHandler("start", start_command)
    )

    application.add_handler(
        CommandHandler("schedule", schedule_command)
    )

    application.add_handler(
        CommandHandler("check", check_command)
    )

    application.add_handler(
        CommandHandler("stats", stats_command)
    )

    application.add_handler(
        CommandHandler("help", help_command)
    )

    application.add_handler(
        CallbackQueryHandler(button_handler)
    )

    print("Telegram bot started.")

    application.run_polling()


if __name__ == "__main__":
    main()
