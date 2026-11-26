import asyncio
import logging
import os  # Добавлен импорт для работы с переменными окружения
from maxapi import Bot, Dispatcher, F
from maxapi.types import MessageCreated

logging.basicConfig(level=logging.INFO)

# Берем токен из переменной окружения Render (MAX_BOT_TOKEN)
TOKEN = os.getenv("MAX_BOT_TOKEN")
if not TOKEN:
    raise ValueError("Не задана переменная окружения MAX_BOT_TOKEN!")

ADMIN_ID = 227453727  # Замените на ваш реальный ID администратора

bot = Bot(TOKEN)
dp = Dispatcher()

sessions = {}

QUESTIONS = [
    ("parent", "Введите ФИО родителя:"),
    ("child", "Введите ФИО ребёнка:"),
    ("phone", "Введите номер телефона для связи:"),
]

@dp.message_created(F.message.body.text)
async def handle(event: MessageCreated):
    user_id = event.message.sender.user_id
    text = event.message.body.text.strip()

    if text == "/myid":
        await event.message.answer(f"Ваш ID: {user_id}")
        return

    if text in ("/start", "/zapis") or user_id not in sessions:
        sessions[user_id] = {"step": 0, "data": {}}
        await event.message.answer(
            "Здравствуйте! Запись в школу тхэквондо 🥋\n" + QUESTIONS[0][1]
        )
        return

    s = sessions[user_id]
    key, _ = QUESTIONS[s["step"]]
    s["data"][key] = text
    s["step"] += 1

    if s["step"] < len(QUESTIONS):
        await event.message.answer(QUESTIONS[s["step"]][1])
        return

    d = s["data"]
    await bot.send_message(
        user_id=ADMIN_ID,
        text=(
            "🆕 Новая заявка в школу тхэквондо\n\n"
            f"Родитель: {d['parent']}\n"
            f"Ребёнок: {d['child']}\n"
            f"Телефон: {d['phone']}"
        ),
    )
    await event.message.answer(
        "Спасибо! Заявка отправлена, администратор скоро свяжется с вами."
    )
    del sessions[user_id]

async def main():
    logging.info("Бот запускается...")
    try:
        await dp.start_polling(bot)
    finally:
        # Корректно закрываем сессию при остановке бота
        await bot.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен.")
