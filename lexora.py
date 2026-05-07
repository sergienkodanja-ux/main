import os
import asyncio
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# --- логирование ---
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- настройки ---
TOKEN = os.getenv("8732887439:AAHX7yBA4nlaHn_14abR5ryyQevMYpgEGKw", "8732887439:AAHX7yBA4nlaHn_14abR5ryyQevMYpgEGKw")
ADMIN_IDS = [8350956257, 8108645611, 7297564960]  # id трёх администраторов
CHANNEL_1 = "https://t.me/LexoraVisuals"
CHANNEL_2 = "https://t.me/lexora_dev"

# --- ключевые слова для скачивания ---
DOWNLOAD_KEYWORDS = (
    "скачать", "где скачать", "скачать мод", "загрузить",
    "download", "скачивать", "качнуть", "дай ссылку на скачивание",
)

# --- множество всех чатов для рассылки /s ---
ALL_CHATS = set()

# --- вспомогательная функция: имя отправителя ---
def get_sender_display(update: Update) -> str:
    user = update.effective_user
    return f"@{user.username}" if user.username else user.full_name

# --- /start ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ALL_CHATS.add(update.effective_chat.id)
    keyboard = [
        [InlineKeyboardButton(text="🔴 Наш канал", url=CHANNEL_1)],
        [InlineKeyboardButton(text="Nezexx | DevBlog", url=CHANNEL_2)],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)

    welcome_text = (
        "привет я помощник Lexora Visuals и я помогу вычислить нарушителей! "
        "Пропиши команду /rep @юзернейм/айди пользователя и причину "
        "после заявка о нарушении отправиться администрации бота "
        "Спасибо за понимание!"
    )
    await update.message.reply_text(welcome_text, reply_markup=reply_markup)

# --- общая функция для /rep и /реп (текстовые) ---
async def rep(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ALL_CHATS.add(update.effective_chat.id)
    sender_display = get_sender_display(update)

    if not context.args:
        await update.message.reply_text(
            "Пожалуйста, укажите пользователя и причину.\n\n"
            "Пример:\n/rep @nezexy неадекватное поведение!\n"
            "или\n/rep 123456789 оскорбления в чате"
        )
        return

    complaint_text = " ".join(context.args)
    admin_text = f"Новая жалоба от - {sender_display}\n\n{complaint_text}"

    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(chat_id=admin_id, text=admin_text)
        except Exception as e:
            logger.error(f"Не удалось отправить админу {admin_id}: {e}")

    await update.message.reply_text("✅ Ваша жалоба отправлена администрации. Спасибо!")

# --- обработчик русской команды /реп (текст) ---
async def handle_ru_rep(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ALL_CHATS.add(update.effective_chat.id)
    text = update.message.text
    # Убираем команду /реп (4 символа) и оставшиеся пробелы
    args_text = text[4:].strip()
    context.args = args_text.split() if args_text else []
    await rep(update, context)

# --- обработчик жалобы с фото (начинается с /rep или /реп) ---
async def rep_photo(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ALL_CHATS.add(update.effective_chat.id)
    sender_display = get_sender_display(update)
    caption = update.message.caption.strip()
    
    # Определяем команду (первые 4 символа - /rep или /реп)
    if caption.startswith("/rep"):
        command_end = 4
    elif caption.startswith("/реп"):
        command_end = 4
    else:
        await update.message.reply_text("Неизвестная команда с фото.")
        return
    
    args_text = caption[command_end:].strip()
    if not args_text:
        await update.message.reply_text(
            "Пожалуйста, укажите пользователя и причину.\n"
            "Пример: /rep @nezexy неадекватное поведение!"
        )
        return
    
    # Получаем файл фото
    photo = update.message.photo[-1]  # самое большое разрешение
    file = await context.bot.get_file(photo.file_id)
    
    complaint_text = args_text
    admin_caption = f"Новая жалоба от - {sender_display}\n\n{complaint_text}"
    
    # Отправляем фото с подписью каждому администратору
    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_photo(
                chat_id=admin_id,
                photo=file.file_id,
                caption=admin_caption
            )
        except Exception as e:
            logger.error(f"Не удалось отправить фото админу {admin_id}: {e}")
    
    await update.message.reply_text("✅ Жалоба с фото отправлена администрации. Спасибо!")

# --- команда /s (только для администраторов) ---
async def spam_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ALL_CHATS.add(update.effective_chat.id)
    user = update.effective_user
    if user.id not in ADMIN_IDS:
        await update.message.reply_text("⛔ У вас нет прав для выполнения этой команды.")
        return
    
    if not context.args:
        await update.message.reply_text("Укажите сообщение для рассылки.\nПример: /s Всем привет!")
        return
    
    message_text = " ".join(context.args)
    
    await update.message.reply_text(f"🚀 Начинаю рассылку: {message_text}")
    
    for chat_id in ALL_CHATS:
        for _ in range(6):
            try:
                await context.bot.send_message(chat_id=chat_id, text=message_text)
                await asyncio.sleep(0.5)  # задержка, чтобы не сработал антиспам
            except Exception as e:
                logger.warning(f"Не смог отправить в чат {chat_id}: {e}")
    
    await update.message.reply_text("✅ Рассылка завершена.")

# --- обработчик групповых сообщений (паста + скачать) ---
async def group_message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ALL_CHATS.add(update.effective_chat.id)
    text = update.message.text.lower()
    user = update.effective_user
    chat = update.effective_chat
    
    # 1. Проверка на "паста" или "как с этим играть"
    if ("паста" in text or 
    "как с этим играть" in text or 
    "паста рока" in text or 
    "хуйня визуалы" in text or 
    "админ пидор" in text or 
    "маму ебал" in text or 
    "кaк с этим играть?" in text or 
    "как с этим играть?" in text):
        # Выгоняем пользователя
        try:
            # Кик (бан + немедленный разбан)
            await context.bot.ban_chat_member(chat_id=chat.id, user_id=user.id)
            await context.bot.unban_chat_member(chat_id=chat.id, user_id=user.id)
            logger.info(f"Пользователь {user.id} исключён из {chat.id} за слово '{text}'.")
        except Exception as e:
            logger.error(f"Не удалось исключить пользователя {user.id}: {e}")
            await update.message.reply_text("Не смог исключить нарушителя. Проверьте права бота.")
            return
        
        # Отправляем личное сообщение выгнанному
        try:
            await context.bot.send_message(
                chat_id=user.id,
                text="сорянчик браток но ты писал дичь)))"
            )
        except Exception as e:
            logger.warning(f"Не смог отправить ЛС пользователю {user.id}: {e}")
        
        # Не реагируем дальше (не проверяем скачивание)
        return
    
    # 2. Проверка на скачивание
    if any(word in text for word in DOWNLOAD_KEYWORDS):
        sender_display = get_sender_display(update)
        caption = f"{sender_display} скачать наш визуальный мод можно прямо сейчас на сайте — (soon)"
        try:
            with open("download.png", "rb") as photo:
                await update.message.reply_photo(photo=photo, caption=caption)
        except FileNotFoundError:
            await update.message.reply_text("Файл download.png не найден на сервере. 😢")

# --- обработчик личных сообщений (только скачивание) ---
async def private_download(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    ALL_CHATS.add(update.effective_chat.id)
    text = update.message.text.lower()
    if any(word in text for word in DOWNLOAD_KEYWORDS):
        sender_display = get_sender_display(update)
        caption = f"{sender_display} скачать наш визуальный мод можно прямо сейчас на сайте — (soon)"
        try:
            with open("download.png", "rb") as photo:
                await update.message.reply_photo(photo=photo, caption=caption)
        except FileNotFoundError:
            await update.message.reply_text("Файл download.png не найден на сервере. 😢")

# --- запуск ---
def main() -> None:
    application = Application.builder().token(TOKEN).build()

    # Английские команды
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("rep", rep))
    application.add_handler(CommandHandler("s", spam_command))

    # Русская команда /реп (текст)
    application.add_handler(
        MessageHandler(filters.TEXT & filters.Regex(r'^/реп(\s|$)'), handle_ru_rep)
    )

    # Жалоба с фото (начинается с /rep или /реп)
    application.add_handler(
        MessageHandler(
            filters.PHOTO & filters.CAPTION & filters.Regex(r'^/(rep|реп)'),
            rep_photo
        )
    )

    # Групповые сообщения (не команды)
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.ChatType.GROUPS,
            group_message_handler
        )
    )

    # Личные сообщения (не команды)
    application.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND & filters.ChatType.PRIVATE,
            private_download
        )
    )

    logger.info("Бот запущен...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()