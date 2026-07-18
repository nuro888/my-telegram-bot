import logging
import sys
import os
import asyncio
from aiohttp import web
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.enums import ChatMemberStatus
from aiogram.exceptions import TelegramAPIError, TelegramForbiddenError
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

# ---------- НАСТРОЙКИ (ЗАМЕНИТЬ НА СВОИ) ----------
TOKEN = "8883983073:AAEmWILWpxIec6Ot693MCmdaITXVBaxqS14"           # Твой токен
SPONSOR_CHANNEL = "@Iinsider_crypto"     # @username канала спонсора
YOUR_LINK = "https://t.me/niz_rinka_by"  # Ссылка на твой канал
# ---------------------------------------------------

# Render выдаст свой URL, пока заглушка — заменим позже через переменную окружения
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL", "")
WEBHOOK_PATH = "/webhook"
WEBHOOK_URL = f"{RENDER_EXTERNAL_URL}{WEBHOOK_PATH}"

logging.basicConfig(level=logging.INFO, stream=sys.stdout)
logger = logging.getLogger(__name__)

bot = Bot(token=TOKEN)
dp = Dispatcher()

async def check_subscription(bot: Bot, user_id: int) -> bool:
    for attempt in range(1, 4):
        try:
            member = await bot.get_chat_member(chat_id=SPONSOR_CHANNEL, user_id=user_id)
            return member.status in (ChatMemberStatus.MEMBER, ChatMemberStatus.ADMINISTRATOR, ChatMemberStatus.CREATOR)
        except TelegramAPIError as e:
            logger.warning(f"Попытка {attempt}: {e}")
            if attempt < 3:
                await asyncio.sleep(1)
    return False

@dp.message(Command("start"))
async def start_handler(message: types.Message):
    sponsor_url = f"https://t.me/{SPONSOR_CHANNEL.lstrip('@')}"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Подписаться на спонсора", url=sponsor_url)],
        [InlineKeyboardButton(text="✅ Проверить подписку", callback_data="check_sub")]
    ])
    await message.answer(
        "Для получения доступа к самым лучшим авто-предложениям, вам надо подписаться на спонсора.",
        reply_markup=keyboard
    )

@dp.callback_query(lambda c: c.data == "check_sub")
async def check_sub_callback(callback: types.CallbackQuery):
    user_id = callback.from_user.id
    if await check_subscription(bot, user_id):
        success_keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎯 Перейти в канал", url=YOUR_LINK)]
        ])
        await callback.message.edit_text(
            "🎉 Вы успешно подписаны! Нажмите кнопку ниже, чтобы перейти в канал.",
            reply_markup=success_keyboard
        )
    else:
        await callback.answer("❌ Вы ещё не подписались на канал спонсора!", show_alert=True)
    await callback.answer()

@dp.message()
async def ignore_messages(message: types.Message):
    pass

@dp.errors()
async def errors_handler(exception: Exception, **data):
    logger.error(f"Ошибка: {exception}", exc_info=True)
    return True

# Веб-приложение
async def on_startup(app: web.Application):
    # Устанавливаем вебхук при старте сервера
    if RENDER_EXTERNAL_URL:
        await bot.set_webhook(WEBHOOK_URL)
        logger.info(f"Webhook установлен: {WEBHOOK_URL}")
    else:
        logger.warning("RENDER_EXTERNAL_URL не задан – вебхук не установлен")

async def on_shutdown(app: web.Application):
    await bot.delete_webhook()
    await bot.session.close()

app = web.Application()
SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path=WEBHOOK_PATH)
setup_application(app, dp, bot=bot)
app.on_startup.append(on_startup)
app.on_shutdown.append(on_shutdown)

# Точка входа для Render: запускаем aiohttp на порту из окружения
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    web.run_app(app, host="0.0.0.0", port=port)