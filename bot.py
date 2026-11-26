import asyncio
import logging
import os
import time  # Добавлено для работы с временем (задержки)
from maxapi import Bot, Dispatcher, F
from maxapi.types import MessageCreated

logging.basicConfig(level=logging.INFO)

TOKEN = os.getenv("MAX_BOT_TOKEN")
if not TOKEN:
    raise ValueError("Не задана переменная окружения MAX_BOT_TOKEN!")

ADMIN_ID = 227453727  # Ваш реальный ID

bot = Bot(TOKEN)
dp = Dispatcher()

# Активные сессии прохождения опроса
sessions = {}

# 🛡️ База данных (в памяти) для защиты от спама
# Хранит ID пользователей, которые уже оставили заявку
applied_users = set()
# Хранит время последней попытки отправить заявку (ID: timestamp)
last_application_time = {}

# ⏱️ Настройка задержки (в секундах). 
# 600 секунд = 10 минут между заявками.
COOLDOWN_SECONDS = 600 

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

    # 🚫 Проверка 1: Пользователь уже оставлял заявку
    if user_id in applied_users and text in ("/start", "/zapis"):
        await event.message.answer(
            "Вы уже отправляли заявку ранее. Наш администратор свяжется с вами в ближайшее время."
        )
        return

    # 🚫 Проверка 2: Слишком часто отправляет
    if user_id in last_application_time:
        time_passed = time.time() - last_application_time[user_id]
        if time_passed < COOLDOWN_SECONDS:
            remaining = int(COOLDOWN_SECONDS - time_passed)
            await event.message.answer(
                f"Пожалуйста, подождите {remaining} сек. перед отправкой новой заявки."
            )
            return

    # Запуск или продолжение опроса
    if text in ("/start", "/zapis") or user_id not in sessions:
        sessions[user_id] = {"step": 0, "data": {}}
        await event.message.answer(
            "Здравствуйте! Запись в школу тайквондо 🥋\n" + QUESTIONS[0][1]
        )
        return

    s = sessions[user_id]
    key, _ = QUESTIONS[s["step"]]
    s["data"][key] = text
    s["step"] += 1

    if s["step"] < len(QUESTIONS):
        await event.message.answer(QUESTIONS[s["step"]][1])
        return

    # --- ЗАЯВКА ЗАПОЛНЕНА ---
    d = s["data"]
    
    # Отправляем админу
    await bot.send_message(
        user_id=ADMIN_ID,
        text=(
            "🆕 Новая заявка в школу тайквондо\n\n"
            f"Родитель: {d['parent']}\n"
            f"Ребёнок: {d['child']}\n"
            f"Телефон: {d['phone']}\n"
            f"ID клиента: {user_id}"
        ),
    )
    await event.message.answer(
        "Спасибо! Заявка отправлена, администратор скоро свяжется с вами."
    )
    
    # 🛡️ Записываем пользователя в "черный список" спамеров и ставим метку времени
    applied_users.add(user_id)
    last_application_time[user_id] = time.time()
    
    # Удаляем сессию
    del sessions[user_id]

async def main():
    logging.info("Бот запускается...")
    try:
        await dp.start_polling(bot)
    finally:
        await bot.close()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Бот остановлен.")
