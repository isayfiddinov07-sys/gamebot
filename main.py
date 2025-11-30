import logging
import random
import json
from pathlib import Path
from typing import Dict

from aiogram import Bot, Dispatcher, types, executor
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


# ====== Sozlamalar ======
TOKEN = "8497469869:AAEu2A9fpmBWuNINvIXkKTi5WVM8AACHDeA"     # tokenni almashtir

PROXY_URL = "http://proxy.server:3128"  # agar kerak bo'lsa
SCORES_FILE = Path("scores.json")

logging.basicConfig(level=logging.INFO)

# ====== Score yuklash/saqlash ======
def load_scores():
    if SCORES_FILE.exists():
        try:
            return json.loads(SCORES_FILE.read_text(encoding="utf-8"))
        except:
            return {}
    return {}

def save_scores(scores: Dict[str, int]):
    SCORES_FILE.write_text(json.dumps(scores, ensure_ascii=False, indent=2), encoding="utf-8")

scores = load_scores()

# ====== O'yin holatlari ======
user_games: Dict[int, Dict] = {}

# ====== Bot ======
bot = Bot(token=TOKEN, proxy=PROXY_URL)
dp = Dispatcher(bot)


# ====== Klaviaturalar ======
def rps_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(
        InlineKeyboardButton("🪨 Tosh", callback_data="rps|rock"),
        InlineKeyboardButton("📄 Qog'oz", callback_data="rps|paper"),
        InlineKeyboardButton("✂️ Qaychi", callback_data="rps|scissors"),
    )
    return kb

def giveup_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("Beraman (give up)", callback_data="giveup"))
    return kb


# ====== Handlers ======
@dp.message_handler(commands=["start"])
async def cmd_start(message: types.Message):
    await message.answer(
        f"Assalomu alaykum, {message.from_user.first_name}!\n"
        "Men o'yin-botman.\n\n"
        "/newgame — son topish\n"
        "/rps — Tosh-Qog'oz-Qaychi\n"
        "/score — ballaringiz\n"
        "/help — yordam"
    )


@dp.message_handler(commands=["help"])
async def cmd_help(message: types.Message):
    await message.answer("/newgame, /rps, /score — sinab ko'ring!")


@dp.message_handler(commands=["score"])
async def cmd_score(message: types.Message):
    uid = str(message.from_user.id)
    await message.answer(f"Sizning g'alabalar: {scores.get(uid, 0)}")


@dp.message_handler(commands=["newgame"])
async def cmd_newgame(message: types.Message):
    uid = message.from_user.id
    secret = random.randint(1, 100)
    user_games[uid] = {"number": secret, "attempts": 0}

    await message.answer(
        "Yangi o'yin boshlandi! 1–100 gacha son o'yladim.\n"
        "Taxmin kiriting yoki pastdagi tugmani bosing.",
        reply_markup=giveup_keyboard()
    )
    logging.info(f"Game started for {uid}, secret={secret}")


# ====== Give up ======
@dp.callback_query_handler(lambda c: c.data == "giveup")
async def handle_giveup(call: types.CallbackQuery):
    uid = call.from_user.id
    game = user_games.pop(uid, None)

    if not game:
        await call.answer("O'yin topilmadi.", show_alert=True)
        return

    await call.message.answer(f"Berib qo'ydingiz. Son: {game['number']}. Yangi o‘yin: /newgame")
    await call.answer()


# ====== Raqam taxmin qilish ======
@dp.message_handler(lambda m: m.text and m.text.isdigit())
async def guess(message: types.Message):
    uid = message.from_user.id

    if uid not in user_games:
        await message.answer("O'yin boshlanmagan. /newgame yozing.")
        return

    guess = int(message.text)
    game = user_games[uid]
    game["attempts"] += 1

    secret = game["number"]

    if guess == secret:
        uid_s = str(uid)
        scores[uid_s] = scores.get(uid_s, 0) + 1
        save_scores(scores)

        await message.answer(f"🎉 Topdingiz! Son {secret}. Urinishlar: {game['attempts']}")
        user_games.pop(uid)
    elif guess < secret:
        await message.answer("🔼 Kattaroq son.")
    else:
        await message.answer("🔽 Kichikroq son.")


# ====== RPS logikasi ======
async def play_rps(msg, user_choice):
    choices = ["rock", "paper", "scissors"]
    bot_choice = random.choice(choices)

    if user_choice == bot_choice:
        result = "draw"
    elif (user_choice, bot_choice) in [("rock","scissors"),("paper","rock"),("scissors","paper")]:
        result = "win"
    else:
        result = "lose"

    if isinstance(msg, types.CallbackQuery):
        target = msg.message
        await msg.answer()
    else:
        target = msg

    uid = str(target.chat.id)

    if result == "win":
        scores[uid] = scores.get(uid, 0) + 1
        save_scores(scores)
        text = f"Siz: {user_choice}\nBot: {bot_choice}\n🎉 Siz yutdingiz!\nBall: {scores[uid]}"
    elif result == "lose":
        text = f"Siz: {user_choice}\nBot: {bot_choice}\n😢 Yutqazdingiz."
    else:
        text = f"Siz: {user_choice}\nBot: {bot_choice}\n🤝 Durrang."

    await target.answer(text)


# ====== RPS tugma callback ======
@dp.callback_query_handler(lambda c: c.data.startswith("rps|"))
async def rps_callback(call: types.CallbackQuery):
    _, choice = call.data.split("|", 1)
    await play_rps(call, choice)


# ====== /rps komandasi ======
@dp.message_handler(commands=["rps"])
async def cmd_rps(message: types.Message):
    await message.answer("Tanlang:", reply_markup=rps_keyboard())


# ====== Start polling ======
if __name__ == "__main__":
    print("Bot ishga tushmoqda...")
    executor.start_polling(dp, skip_updates=True)
