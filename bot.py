# filepath: tg-bot/bot.py

import asyncio
import json
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart, Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

API_TOKEN = "8119880691:AAFz0Yor_RWh4x0JiVRX8DBumKQBuDfjZnc"
ADMIN_ID = 8325418308  # 🔹 твой Telegram ID

bot = Bot(token=API_TOKEN)
dp = Dispatcher()

USERS_FILE = "users.json"

# user_id -> {"name": str, "username": str, "joined": datetime, "status": str, "blocked": bool}
users = {}
admin_current_chat = None
last_messages = {}  # для удаления последних сообщений


# ---------- Загрузка и сохранение данных ----------
def load_users():
    global users
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            # конвертируем дату обратно в datetime
            for uid, info in data.items():
                if "joined" in info:
                    info["joined"] = datetime.fromisoformat(info["joined"])
            users = {int(k): v for k, v in data.items()}


def save_users():
    data = {}
    for uid, info in users.items():
        data[uid] = info.copy()
        data[uid]["joined"] = info["joined"].isoformat()
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ---------- Основной код ----------
@dp.message(CommandStart())
async def start_handler(message: types.Message):
    user = message.from_user
    user_id = user.id

    if user_id in users and users[user_id].get("blocked"):
        await message.answer("🚫 Siz bloklangansiz. Ushbu botdan foydalanish taqiqlangan.")
        return

    if user_id not in users:
        users[user_id] = {
            "name": user.full_name,
            "username": user.username or "—",
            "joined": datetime.now(),
            "status": "idle",
            "blocked": False
        }
        save_users()

    text = (
        "Assalomu alaykum, hurmatli mijoz!\n\n"
        "Siz TBC Bankning rasmiy \"Foizsiz Kredit\" botidasiz.\n"
        "Ushbu bot orqali siz TBC Bank ilovasi orqali olingan kreditni foizsiz holatga o'tkazish uchun ariza topshirishingiz mumkin.\n\n"
        "Foizsiz kredit olish tartibi:\n\n"
        "1️⃣ Siz TBC Bank ilovasi orqali kredit olasiz\n"
        "2️⃣ Ushbu bot orqali kreditni foizsiz holatga o'tkazish uchun ariza topshirasiz\n"
        "3️⃣ Arizangiz qabul qilingach, operator siz bilan bog'lanadi\n"
        "4️⃣ Sizga operator tomonidan yangi hisob raqam ochilib beriladi\n"
        "5️⃣ Siz yangi hisob raqamga kredit summasini o'tkazasiz\n"
        "6️⃣ Kredit summasi bank tomonidan qabul qilinganidan so'ng foizsiz holatga o'tkaziladi\n\n"
        "Ariza topshirishni boshlash uchun quyidagi tugmani bosing 👇"
    )

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Ariza qoldirish", callback_data="apply")]]
    )

    await message.answer(text, reply_markup=keyboard)


@dp.callback_query(lambda c: c.data == "apply")
async def apply_handler(callback: types.CallbackQuery):
    user = callback.from_user
    user_id = user.id

    if user_id in users and users[user_id].get("blocked"):
        await callback.answer("🚫 Siz bloklangansiz.", show_alert=True)
        return

    if user_id in users and users[user_id]["status"] == "active":
        await callback.answer(
            "❗ Siz allaqachon ariza yuborgansiz. Operator tez orada siz bilan bog‘lanadi.",
            show_alert=True
        )
        return

    users[user_id]["status"] = "active"
    save_users()

    await callback.message.answer("✅ Arizangiz yuborildi. Operator tez orada siz bilan bog'lanadi.")

    text = (
        f"📩 Yangi ariza!\n\n"
        f"👤 Ism: {user.full_name}\n"
        f"🆔 ID: {user.id}\n"
        f"📱 Username: @{user.username if user.username else '—'}\n"
        f"🕓 Sana: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )
    await bot.send_message(ADMIN_ID, text)


@dp.message(Command("block"))
async def block_user(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return

    args = message.text.split()
    if len(args) < 2:
        await message.answer("🚫 Foydalanish: /block <user_id>")
        return

    try:
        user_id = int(args[1])
    except ValueError:
        await message.answer("❗ ID noto‘g‘ri formatda.")
        return

    if user_id not in users:
        await message.answer("❗ Foydalanuvchi topilmadi.")
        return

    users[user_id]["blocked"] = True
    users[user_id]["status"] = "inactive"
    save_users()

    await message.answer(f"🚫 {users[user_id]['name']} bloklandi.")
    await bot.send_message(user_id, "🚫 Siz bloklangansiz. Endi botdan foydalана olmaysiz.")


@dp.message(Command("del_last"))
async def delete_last_message(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return

    if not admin_current_chat:
        await message.answer("❗ Avval foydalanuvchini tanlang.")
        return

    user_id = admin_current_chat
    if user_id not in last_messages:
        await message.answer("❗ Oxirgi xabarlar topilmadi.")
        return

    msgs = last_messages[user_id]
    try:
        if "admin_msg" in msgs:
            await bot.delete_message(chat_id=ADMIN_ID, message_id=msgs["admin_msg"])
        if "user_msg" in msgs:
            await bot.delete_message(chat_id=user_id, message_id=msgs["user_msg"])
        await message.answer("🗑️ So‘nggi xabarlar o‘chirildi.")
    except Exception:
        await message.answer("⚠️ Xabarlarni o‘chirishda xatolik yuz berdi.")


@dp.message(Command("list"))
async def list_chats(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return

    if not users:
        await message.answer("❗ Hali foydalanuvchilar yo‘q.")
        return

    text = "📋 **Barcha foydalanuvchilar:**\n\n"
    keyboard = InlineKeyboardMarkup(inline_keyboard=[])

    for user_id, info in users.items():
        status_emoji = {
            "active": "🟢",
            "inactive": "⚪️",
            "idle": "⚫️",
        }.get(info["status"], "⚫️")

        if info.get("blocked"):
            status_emoji = "🚫"

        joined = info["joined"].strftime("%Y-%m-%d %H:%M")
        username = f"@{info['username']}" if info["username"] != "—" else "—"
        profile_link = f"[Profil](tg://user?id={user_id})"

        text += (
            f"{status_emoji} **{info['name']}**\n"
            f"🆔 `{user_id}` | {username}\n"
            f"📅 {joined}\n"
            f"{profile_link}\n\n"
        )

        if not info.get("blocked"):
            keyboard.inline_keyboard.append([
                InlineKeyboardButton(text=f"{info['name']} bilan yozishish", callback_data=f"chat_{user_id}")
            ])

    await message.answer(text, parse_mode="Markdown", reply_markup=keyboard)


@dp.callback_query(lambda c: c.data.startswith("chat_"))
async def select_chat(callback: types.CallbackQuery):
    global admin_current_chat

    if callback.from_user.id != ADMIN_ID:
        return

    user_id = int(callback.data.split("_")[1])
    user = users.get(user_id)
    if not user or user.get("blocked"):
        await callback.answer("🚫 Bu foydalanuvchi bloklangan yoki topilmadi.", show_alert=True)
        return

    if admin_current_chat:
        await callback.message.answer("⚠️ Avval joriy chatni yopish kerak (/stop_chat).")
        return

    admin_current_chat = user_id
    await callback.message.answer(f"✅ Siz endi {user['name']} bilan muloqotdasiz. /stop_chat — yakunlash uchun.")
    await bot.send_message(user_id, "👨‍💼 Operator siz bilan bog‘landi.")


@dp.message(Command("stop_chat"))
async def stop_chat(message: types.Message):
    global admin_current_chat

    if message.from_user.id != ADMIN_ID:
        return

    if not admin_current_chat:
        await message.answer("❗ Siz hech kim bilan muloqotda emassiz.")
        return

    user_id = admin_current_chat
    user = users.get(user_id)

    if user:
        user["status"] = "inactive"
        save_users()
        await bot.send_message(user_id, "❌ Operator bilan suhbat yakunlandi.")
        await message.answer(f"✅ Chat {user['name']} bilan yopildi.")
    admin_current_chat = None


@dp.message()
async def chat_router(message: types.Message):
    global admin_current_chat

    if message.from_user.id == ADMIN_ID:
        if not admin_current_chat:
            await message.answer("❗ Avval foydalanuvchini tanlang: /list")
            return
        sent = await message.copy_to(admin_current_chat)
        last_messages.setdefault(admin_current_chat, {})["admin_msg"] = sent.message_id
    else:
        user_id = message.from_user.id
        if user_id in users and not users[user_id].get("blocked"):
            sent = await message.copy_to(ADMIN_ID)
            last_messages.setdefault(user_id, {})["user_msg"] = sent.message_id


async def main():
    print("✅ Bot ishga tushdi...")
    load_users()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())