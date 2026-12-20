"""Telegram-бот замовлень для кав'ярні (демо-проєкт).

Гість обирає напої з меню, кладе в кошик, вказує час видачі.
Бариста отримує замовлення в робочий чат, кнопкою «Готово» сповіщає гостя.
Замовлення за бажанням дублюються в Google Sheets.

Запуск:
    pip install aiogram==3.* gspread
    export BOT_TOKEN=...            # токен від @BotFather
    export STAFF_CHAT_ID=...        # id робочого чату бариста
    export GSHEET_ID=...            # необов'язково: id Google-таблиці
    export GOOGLE_CREDS=creds.json  # необов'язково: ключ сервісного акаунта
    python bot.py
"""
import asyncio
import os
import sqlite3
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import CallbackQuery, InlineKeyboardButton as Btn, InlineKeyboardMarkup as Kb, Message

MENU = {
    "coffee": ("Кава", {"espresso": ("Еспресо", 45), "americano": ("Американо", 55),
                        "cappuccino": ("Капучино", 70), "flatwhite": ("Флет вайт", 80)}),
    "other": ("Не кава", {"cocoa": ("Какао", 65), "matcha": ("Матча лате", 90), "tea": ("Чай", 40)}),
    "dessert": ("Десерти", {"croissant": ("Круасан", 60), "cheesecake": ("Чізкейк", 95)}),
}
STAMPS_FOR_FREE = 6

db = sqlite3.connect("orders.db")
db.executescript("""
CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INT, items TEXT, total INT,
                                  pickup TEXT, status TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS stamps(user_id INT PRIMARY KEY, n INT);
""")
carts: dict[int, list[tuple[str, int]]] = {}

bot = Bot(os.environ["BOT_TOKEN"])
dp = Dispatcher()
STAFF = int(os.environ["STAFF_CHAT_ID"])


def sheet():
    """Повертає аркуш Google Sheets або None, якщо інтеграцію не налаштовано."""
    if not os.getenv("GSHEET_ID"):
        return None
    import gspread
    return gspread.service_account(os.environ["GOOGLE_CREDS"]).open_by_key(os.environ["GSHEET_ID"]).sheet1


def main_kb() -> Kb:
    return Kb(inline_keyboard=[[Btn(text="📋 Меню", callback_data="cats"), Btn(text="🛒 Кошик", callback_data="cart")],
                               [Btn(text="🎁 Мої бонуси", callback_data="bonus"), Btn(text="📍 Адреса", callback_data="addr")]])


def total(uid: int) -> int:
    return sum(p for _, p in carts.get(uid, []))


@dp.message(CommandStart())
async def start(m: Message):
    await m.answer("Привіт! Я бот кав'ярні «Зерно» ☕\nЗамовте напій заздалегідь — заберете без черги.",
                   reply_markup=main_kb())


@dp.callback_query(F.data == "cats")
async def cats(c: CallbackQuery):
    rows = [[Btn(text=title, callback_data=f"cat:{key}")] for key, (title, _) in MENU.items()]
    await c.message.edit_text("Оберіть категорію:", reply_markup=Kb(inline_keyboard=rows))


@dp.callback_query(F.data.startswith("cat:"))
async def items(c: CallbackQuery):
    key = c.data.split(":")[1]
    title, goods = MENU[key]
    rows = [[Btn(text=f"{name} · {price} грн", callback_data=f"add:{key}:{code}")] for code, (name, price) in goods.items()]
    rows.append([Btn(text="⬅️ Категорії", callback_data="cats")])
    await c.message.edit_text(title, reply_markup=Kb(inline_keyboard=rows))


@dp.callback_query(F.data.startswith("add:"))
async def add(c: CallbackQuery):
    _, key, code = c.data.split(":")
    name, price = MENU[key][1][code]
    carts.setdefault(c.from_user.id, []).append((name, price))
    await c.answer(f"✅ {name} у кошику")
    await c.message.edit_text(f"✅ {name} у кошику. Разом: {total(c.from_user.id)} грн",
                              reply_markup=Kb(inline_keyboard=[[Btn(text="➕ Ще щось", callback_data="cats"),
                                                                Btn(text="🛒 Оформити", callback_data="cart")]]))


@dp.callback_query(F.data == "cart")
async def cart(c: CallbackQuery):
    items_ = carts.get(c.from_user.id, [])
    if not items_:
        return await c.message.edit_text("Кошик порожній 🙂", reply_markup=main_kb())
    lines = "\n".join(f"• {n} — {p} грн" for n, p in items_)
    times = [[Btn(text=f"{m} хв", callback_data=f"time:{m}") for m in (5, 10, 15, 20)]]
    await c.message.edit_text(f"🛒 Ваше замовлення:\n{lines}\n\nРазом: {total(c.from_user.id)} грн\n\nКоли заберете?",
                              reply_markup=Kb(inline_keyboard=times))


@dp.callback_query(F.data.startswith("time:"))
async def confirm(c: CallbackQuery):
    uid, minutes = c.from_user.id, int(c.data.split(":")[1])
    pickup = (datetime.now() + timedelta(minutes=minutes)).strftime("%H:%M")
    items_ = carts.pop(uid, [])
    text_items = ", ".join(n for n, _ in items_)
    cur = db.execute("INSERT INTO orders(user_id, items, total, pickup, status, created) VALUES (?,?,?,?,?,?)",
                     (uid, text_items, sum(p for _, p in items_), pickup, "new", datetime.now().isoformat()))
    db.commit()
    order_id = cur.lastrowid
    await c.message.edit_text(f"Замовлення №{order_id} прийнято 👍\nГотуємо до {pickup}.")
    await bot.send_message(STAFF, f"🆕 №{order_id} до {pickup}\n{text_items}\nГість: {c.from_user.full_name}",
                           reply_markup=Kb(inline_keyboard=[[Btn(text="☕ Готово", callback_data=f"ready:{order_id}")]]))
    if (ws := sheet()) is not None:
        ws.append_row([order_id, datetime.now().strftime("%Y-%m-%d %H:%M"), c.from_user.full_name, text_items,
                       sum(p for _, p in items_), pickup])


@dp.callback_query(F.data.startswith("ready:"))
async def ready(c: CallbackQuery):
    order_id = int(c.data.split(":")[1])
    uid, = db.execute("SELECT user_id FROM orders WHERE id=?", (order_id,)).fetchone()
    db.execute("UPDATE orders SET status='ready' WHERE id=?", (order_id,))
    n = (db.execute("SELECT n FROM stamps WHERE user_id=?", (uid,)).fetchone() or (0,))[0] + 1
    db.execute("INSERT INTO stamps(user_id, n) VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET n=excluded.n",
               (uid, n % STAMPS_FOR_FREE))
    db.commit()
    gift = "Наступна кава — безкоштовно 🎁" if n % STAMPS_FOR_FREE == 0 else f"Штампів: {n % STAMPS_FOR_FREE} з {STAMPS_FOR_FREE}"
    await bot.send_message(uid, f"☕ Замовлення №{order_id} готове! Чекаємо вас.\n{gift}")
    await c.message.edit_text(c.message.text + "\n✅ Видано")


@dp.callback_query(F.data == "bonus")
async def bonus(c: CallbackQuery):
    n = (db.execute("SELECT n FROM stamps WHERE user_id=?", (c.from_user.id,)).fetchone() or (0,))[0]
    await c.message.edit_text(f"🎁 У вас {n} з {STAMPS_FOR_FREE} штампів.", reply_markup=main_kb())


@dp.callback_query(F.data == "addr")
async def addr(c: CallbackQuery):
    await c.message.edit_text("📍 Одеса, Дерибасівська, 12\nПн–Нд 7:30–21:00", reply_markup=main_kb())


if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
