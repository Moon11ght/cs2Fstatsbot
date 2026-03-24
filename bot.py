import asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import LinkPreviewOptions
import aiohttp
import config
from api import calculate_recent_stats
import database as db

# Ініціалізація БД при старті
db.init_db()

bot = Bot(token=config.telegram_api_key)
dp = Dispatcher(storage=MemoryStorage())

class Form(StatesGroup):
    nick = State()

def get_lvl_icon(lvl):
    icons = {1: "⚪", 2: "🟢", 3: "🟢", 4: "🟡", 5: "🟡", 6: "🟠", 7: "🟠", 8: "🔴", 9: "🔴", 10: "🔥"}
    return icons.get(lvl, "⭐")

# --- КЛАВІАТУРИ ---

def start_kb():
    kb = InlineKeyboardBuilder()
    kb.row(types.InlineKeyboardButton(text="🔍 Знайти гравця", callback_data="start_search"))
    kb.row(types.InlineKeyboardButton(text="⭐ Мої обрані", callback_data="show_favorites"))
    return kb.as_markup()

def favorites_menu_kb(user_id):
    kb = InlineKeyboardBuilder()
    favs = db.get_favorites(user_id) # Правильний виклик функції
    
    if not favs:
        kb.row(types.InlineKeyboardButton(text="➕ Список порожній (Пошук)", callback_data="start_search"))
    else:
        for f in favs:
            # Рядок: Ім'я (кнопка пошуку) + Х (кнопка видалення)
            kb.row(
                types.InlineKeyboardButton(text=f"👤 {f}", callback_data=f"search_fav:{f}"),
                types.InlineKeyboardButton(text="❌", callback_data=f"fav_del:{f}")
            )
    kb.row(types.InlineKeyboardButton(text="🏠 Головне меню", callback_data="to_main"))
    return kb.as_markup()

def main_kb(n):
    kb = InlineKeyboardBuilder()
    kb.row(types.InlineKeyboardButton(text="📊 Stats", callback_data=f"mode:stats:{n}"),
           types.InlineKeyboardButton(text="📜 History", callback_data=f"mode:hist:{n}"))
    kb.row(types.InlineKeyboardButton(text="⭐ Додати в обране", callback_data=f"fav_add:{n}"))
    kb.row(types.InlineKeyboardButton(text="🏠 Меню", callback_data="to_main"))
    return kb.as_markup()

def count_kb(mode, n):
    kb = InlineKeyboardBuilder()
    for c in [10, 20, 30]:
        kb.button(text=str(c), callback_data=f"run:{mode}:{n}:{c}")
    kb.adjust(3)
    kb.row(types.InlineKeyboardButton(text="⬅️ Назад", callback_data=f"back_to_player:{n}"))
    return kb.as_markup()

# --- УНІВЕРСАЛЬНА ФУНКЦІЯ ВИВОДУ КАРТКИ ---

async def show_player_card(chat_id, nickname, state: FSMContext, edit_msg_id=None):
    headers = {"Authorization": f"Bearer {config.faceit_api_key}"}
    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(f"https://open.faceit.com/data/v4/players?nickname={nickname}") as resp:
            if resp.status != 200: 
                return await bot.send_message(chat_id, "❌ Гравця не знайдено.")
            data = await resp.json()

    cs2 = data.get("games", {}).get("cs2", {})
    lvl, elo = cs2.get("skill_level", 0), cs2.get("faceit_elo", 0)
    await state.update_data(lvl=lvl, elo=elo, nickname=nickname)
    
    txt = (f"👤 <b>Player:</b> <a href='https://www.faceit.com/en/players/{nickname}'>{nickname}</a>\n"
           f"{get_lvl_icon(lvl)} <b>Faceit Level:</b> {lvl}\n"
           f"📈 <b>Faceit ELO:</b> {elo}")
    
    if edit_msg_id:
        await bot.edit_message_text(txt, chat_id, edit_msg_id, reply_markup=main_kb(nickname), 
                                    parse_mode="HTML", link_preview_options=LinkPreviewOptions(is_disabled=True))
    else:
        await bot.send_message(chat_id, txt, reply_markup=main_kb(nickname), 
                               parse_mode="HTML", link_preview_options=LinkPreviewOptions(is_disabled=True))

# --- ОБРОБНИКИ КОМАНД ТА КНОПОК ---

@dp.message(Command("start"))
@dp.callback_query(F.data == "to_main")
async def cmd_start(event, state: FSMContext):
    await state.clear()
    txt = "🎮 <b>Faceit Stats Bot</b>\n\nОберіть дію:"
    if isinstance(event, types.Message):
        await event.answer(txt, reply_markup=start_kb(), parse_mode="HTML")
    else:
        await event.message.edit_text(txt, reply_markup=start_kb(), parse_mode="HTML")
        await event.answer()

@dp.callback_query(F.data == "start_search")
async def start_search(cb: types.CallbackQuery, state: FSMContext):
    await state.set_state(Form.nick)
    await cb.message.edit_text("🔍 Введіть <b>FACEIT Nickname</b> гравця:", parse_mode="HTML")
    await cb.answer()

@dp.callback_query(F.data == "show_favorites")
async def show_favs(cb: types.CallbackQuery):
    await cb.message.edit_text("⭐ <b>Ваші улюблені гравці (max 10):</b>", 
                               reply_markup=favorites_menu_kb(cb.from_user.id), parse_mode="HTML")
    await cb.answer()

@dp.callback_query(F.data.startswith("fav_del:"))
async def delete_fav(cb: types.CallbackQuery):
    nick = cb.data.split(":")[1]
    db.remove_favorite(cb.from_user.id, nick)
    # Оновлюємо кнопки відразу після видалення
    await cb.message.edit_reply_markup(reply_markup=favorites_menu_kb(cb.from_user.id))
    await cb.answer(f"🗑 {nick} видалено")

@dp.callback_query(F.data.startswith("search_fav:"))
async def search_favorite(cb: types.CallbackQuery, state: FSMContext):
    nick = cb.data.split(":")[1]
    await cb.answer(f"🔍 Завантаження {nick}...")
    await show_player_card(cb.message.chat.id, nick, state)

@dp.message(Form.nick)
async def player_card_handler(m: types.Message, state: FSMContext):
    await show_player_card(m.chat.id, m.text.strip(), state)

@dp.callback_query(F.data.startswith("fav_add:"))
async def add_to_fav(cb: types.CallbackQuery):
    n = cb.data.split(":")[1]
    success = db.add_favorite(cb.from_user.id, n)
    if success:
        await cb.answer(f"✅ {n} доданий в обране!", show_alert=True)
    else:
        await cb.answer(f"ℹ️ Вже в списку або досягнуто ліміт (10)", show_alert=True)

# --- СТАТИСТИКА ТА ІСТОРІЯ ---

@dp.callback_query(F.data.startswith("mode:"))
async def select_count(cb: types.CallbackQuery, state: FSMContext):
    _, mode, n = cb.data.split(":")
    await cb.message.edit_text(f"👤 <b>{n}</b>\nОберіть кількість матчів:", 
                               reply_markup=count_kb(mode, n), parse_mode="HTML")

@dp.callback_query(F.data.startswith("run:"))
async def run_logic(cb: types.CallbackQuery, state: FSMContext):
    _, mode, n, c = cb.data.split(":")
    await cb.message.edit_text(f"⏳ Завантаження {n}...")
    data = await calculate_recent_stats(n, config.faceit_api_key, int(c))
    if not data: return await cb.message.edit_text("❌ Помилка Faceit API.")
    await state.update_data(full_data=data)
    if mode == "stats": await render_stats(cb, data)
    else: await render_history(cb, n, 0, data)

async def render_stats(cb, d):
    n = d['nickname']
    txt = (f"👤 <a href='https://www.faceit.com/en/players/{n}'><b>{n}</b></a>\n"
           f"{get_lvl_icon(d['lvl'])} <b>Level:</b> {d['lvl']} | 📈 <b>ELO:</b> {d['elo']}\n"
           f"━━━━━━━━━━━━━━━━━━━━\n"
           f"📈 Win Rate: {d['win_rate']}%\n"
           f"💀 K/D: {d['KD']} | KDA: {d['KDA']}\n"
           f"🔫 HS: {d['HS%']}% | ADR: {d['ADR']}\n"
           f"━━━━━━━━━━━━━━━━━━━━\n"
           f"💣 Utility: {d['util']}\n"
           f"🎯 Sniper: {d['sniper']} | 👊 Entry: {d['entry']}\n"
           f"🔫 Pistol: {d['pistol']} | ⚡️ Zeus: {d['zeus']}")
    kb = InlineKeyboardBuilder()
    kb.row(types.InlineKeyboardButton(text="⬅️ Назад", callback_data=f"back_to_player:{n}"))
    await cb.message.edit_text(txt, reply_markup=kb.as_markup(), parse_mode="HTML", 
                               link_preview_options=LinkPreviewOptions(is_disabled=True))

async def render_history(cb, n, i, d):
    m = d['history'][i]
    res_e = "🟢" if m['result'] == "WIN" else "🔴"
    txt = (f"👤 <a href='https://www.faceit.com/en/players/{n}'><b>{n}</b></a>\n"
           f"━━━━━━━━━━━━━━━━━━━━\n"
           f"📜 Match {i+1}/{len(d['history'])}\n"
           f"🗺 Map: <code>{m['map']}</code>\n"
           f"🏆 Score: {res_e} <code>{m['score']}</code>\n"
           f"⚔️ Kills: <code>{m['k']}</code> | Deaths: <code>{m['d']}</code>\n"
           f"💀 KD: <code>{m['kd']}</code> | ADR: <code>{m['adr']}</code>\n"
           f"📈 KR: <code>{m['kr']}</code>")
    kb = InlineKeyboardBuilder()
    kb.row(types.InlineKeyboardButton(text="⬅️", callback_data=f"nav:{n}:{i-1}"),
           types.InlineKeyboardButton(text="➡️", callback_data=f"nav:{n}:{i+1}"))
    kb.row(types.InlineKeyboardButton(text="📊 AVG", callback_data=f"run:stats:{n}:{len(d['history'])}"))
    kb.row(types.InlineKeyboardButton(text="⬅️ Назад", callback_data=f"back_to_player:{n}"))
    await cb.message.edit_text(txt, reply_markup=kb.as_markup(), parse_mode="HTML",
                               link_preview_options=LinkPreviewOptions(is_disabled=True))

@dp.callback_query(F.data.startswith("back_to_player:"))
async def back_to_player(cb: types.CallbackQuery, state: FSMContext):
    n = cb.data.split(":")[1]
    await show_player_card(cb.message.chat.id, n, state, edit_msg_id=cb.message.message_id)

@dp.callback_query(F.data.startswith("nav:"))
async def nav_history(cb: types.CallbackQuery, state: FSMContext):
    _, n, i = cb.data.split(":")
    s = await state.get_data()
    d = s.get("full_data")
    if d and 0 <= int(i) < len(d['history']):
        await render_history(cb, n, int(i), d)
    await cb.answer()

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))