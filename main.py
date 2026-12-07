import asyncio
import logging
import json
import os
import random
import time
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import ChatPermissions, InlineKeyboardMarkup, InlineKeyboardButton

# ================= НАСТРОЙКИ =================
BOT_TOKEN = "9210311891:AAFsRk3sPxlqbui_nXncyTBs0tysWfTxtVE" 
MAIN_ADMIN_ID = 5241820292
SECRET_PASSWORD = "Vympel" 
CONTACT_MAIN = "@zaraza_20020"
CONTACT_ADMIN1 = "@smorvich"
CONTACT_ADMIN2 = "@Bobik_101"
# =============================================

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

DB_FILE = "countries.json"
ADMIN_FILE = "admins.json"
STATS_FILE = "stats.json" 
ALLOWED_COUNTRIES_FILE = "allowed_countries.json"
BANNED_FILE = "banned.json"
DEBTS_FILE = "debts.json" 
ALLIANCES_FILE = "alliances.json" 
OFFICIALS_FILE = "officials.json" 
COOLDOWN_FILE = "cooldowns.json" 

BAD_WORDS = ["рашк", "пиндос", "хохл", "америкос", "чурк", "хач", "жид", "нигг", "фашист", "нацист"]
ABBREVIATIONS = {"днр": "Донецкая Народная Республика", "лнр": "Луганская Народная Республика", "рф": "Россия", "сша": "Соединенные Штаты Америки", "кнр": "Китай"}

DEFAULT_STATS = {
    "Россия": {"население": "146 млн", "экономика": 1800, "армия": 1100, "территория": "17.1 млн км²"},
    "Соединенные Штаты Америки": {"население": "334 млн", "экономика": 2500, "армия": 1300, "территория": "9.8 млн км²"},
    "Китай": {"население": "1.4 млрд", "экономика": 1800, "армия": 2000, "территория": "9.5 млн км²"},
}

def load_json(file):
    if os.path.exists(file):
        with open(file, "r", encoding="utf-8") as f: return json.load(f)
    return {}

def save_json(file, data):
    with open(file, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=4)

countries_db = load_json(DB_FILE)
admins_list = load_json(ADMIN_FILE)
custom_stats_db = load_json(STATS_FILE) 
allowed_countries_db = load_json(ALLOWED_COUNTRIES_FILE)
banned_users = load_json(BANNED_FILE)
debts_db = load_json(DEBTS_FILE)
alliances_db = load_json(ALLIANCES_FILE)
officials_db = load_json(OFFICIALS_FILE) 
cooldowns_db = load_json(COOLDOWN_FILE) 

if not allowed_countries_db:
    allowed_countries_db = {"list": list(DEFAULT_STATS.keys())}
    save_json(ALLOWED_COUNTRIES_FILE, allowed_countries_db)

authorized_users = set()
if str(MAIN_ADMIN_ID) not in admins_list:
    admins_list[str(MAIN_ADMIN_ID)] = "Главный ООН"
    save_json(ADMIN_FILE, admins_list)

def generate_random_stats():
    return {"население": f"{random.randint(5, 100)} млн", "экономика": random.randint(20, 800), "армия": random.randint(10, 600), "территория": f"{random.randint(50, 5000)} тыс. км²"}

def get_country_stats(country):
    if country in custom_stats_db: return custom_stats_db[country]
    if country in DEFAULT_STATS: return DEFAULT_STATS[country]
    new_stats = generate_random_stats()
    custom_stats_db[country] = new_stats
    save_json(STATS_FILE, custom_stats_db)
    return new_stats

def get_help_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📖 Пояснение", callback_data="help_info")],[InlineKeyboardButton(text="👑 Связаться с ООН", callback_data="help_contact")]])

def get_president_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👔 Назначить Вице-президента", callback_data="appoint_vice")],
        [InlineKeyboardButton(text="🛡️ Назначить Мин. Обороны", callback_data="appoint_def")],
        [InlineKeyboardButton(text="📢 Назначить Пресс-секретаря", callback_data="appoint_press")],
        [InlineKeyboardButton(text="👀 Посмотреть состав", callback_data="view_officials")]
    ])

def format_num(n):
    if n >= 1000000: return f"{n/1000000:.1f} трлн"
    if n >= 1000: return f"{n/1000:.1f} кк"
    return str(n)

@dp.message()
async def global_handler(message: types.Message):
    
    # ================= АДМИН-ПАНЕЛЬ (ЛС) =================
    if message.chat.type == "private":
        if message.text == SECRET_PASSWORD:
            if str(message.from_user.id) in admins_list:
                authorized_users.add(message.from_user.id)
                await message.answer(f"🔓 Доступ разрешен!\nДобро пожаловать, {admins_list[str(message.from_user.id)]}.\n\n/admin_help — команды")
            else: await message.answer("⛔ Отказано в доступе.")
            return

        if message.from_user.id in authorized_users:
            if message.text == "/admin_help":
                await message.answer("🕵️ СУПЕР-КОМАНДЫ:\n/hide\n/appoint [ID] [Имя]\n/remove [ID]\n/list_admins\n/addcountry [Страна]\n/setstat [Страна] [пар] [зн]\n\n☢️ СИЛОВЫЕ:\n/give [ID] [Страна]\n/nuke_country [Страна]\n/nuke_all\n/ban [ID]\n/unban [ID]\n/info [Страна]\n/war_force [С1] [С2]\n\n💸 ЭКОНОМИКА:\n/give_money [Страна] [Сумма]\n/give_army [Страна] [Сумма]\n/forgive [Страна]\n/collect [Страна] [Сумма] — взыскать долг")
                return
            elif message.text == "/hide":
                authorized_users.discard(message.from_user.id); await message.answer("🔒 Панель скрыта."); return
            elif message.text.startswith("/appoint") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=2)
                if len(args) >= 3:
                    admins_list[args[1]] = args[2]; save_json(ADMIN_FILE, admins_list); await message.answer(f"✅ {args[2]} добавлен.")
                return
            elif message.text == "/list_admins":
                await message.answer("📋 Доверенные лица:\n" + "\n".join([f"• {n} (ID: {i})" for i, n in admins_list.items()])); return
            elif message.text.startswith("/remove") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=1)
                if len(args) > 1 and args[1] in admins_list:
                    del admins_list[args[1]]; save_json(ADMIN_FILE, admins_list); await message.answer("🗑 Доступ отозван.")
                return
            elif message.text.startswith("/addcountry") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=1)
                if len(args) >= 2 and args[1].strip() not in allowed_countries_db["list"]:
                    allowed_countries_db["list"].append(args[1].strip()); save_json(ALLOWED_COUNTRIES_FILE, allowed_countries_db); await message.answer(f"✅ {args[1].strip()} добавлена!")
                return
            elif message.text.startswith("/setstat") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=3)
                if len(args) >= 4:
                    country, param, value = args[1].strip(), args[2].strip().lower(), args[3].strip()
                    if country not in custom_stats_db: custom_stats_db[country] = generate_random_stats()
                    if param in ["экономика", "армия"]:
                        try: value = int(value)
                        except: return await message.answer("⚠️ Введите число!")
                    custom_stats_db[country][param] = value; save_json(STATS_FILE, custom_stats_db); await message.answer(f"✅ {country}: {param} = {value}")
                return
            elif message.text.startswith("/nuke_country") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=1)
                if len(args) >= 2 and args[1] in countries_db:
                    del countries_db[args[1]]; save_json(DB_FILE, countries_db); await message.answer(f"☢️ Страна {args[1]} стерта!")
                return
            elif message.text == "/nuke_all" and message.from_user.id == MAIN_ADMIN_ID:
                countries_db.clear(); save_json(DB_FILE, countries_db); await message.answer("☢️☢️☢️ ЯДЕРНЫЙ АПОКАЛИПСИС!"); return
            elif message.text.startswith("/give") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=2)
                if len(args) >= 3:
                    target_id, country = args[1].strip(), args[2].strip()
                    for c, o in list(countries_db.items()):
                        if o == target_id: del countries_db[c]
                    countries_db[country] = target_id; save_json(DB_FILE, countries_db); await message.answer(f"✅ Игроку {target_id} выдана {country}!")
                return
            elif message.text.startswith("/ban") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=1)
                if len(args) >= 2: banned_users[args[1]] = True; save_json(BANNED_FILE, banned_users); await message.answer(f"⛔ Игрок {args[1]} забанен.")
                return
            elif message.text.startswith("/unban") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=1)
                if len(args) >= 2 and args[1] in banned_users: del banned_users[args[1]]; save_json(BANNED_FILE, banned_users); await message.answer(f"✅ Игрок {args[1]} разбанен.")
                return
            elif message.text.startswith("/info") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=1)
                if len(args) >= 2:
                    country = args[1].strip()
                    if country in countries_db:
                        stats = get_country_stats(country); debt = debts_db.get(country, 0)
                        await message.answer(f"ℹ️ Инфо о {country}:\nПравитель: {countries_db[country]}\nДолг: {format_num(debt)} $\nНаселение: {stats.get('население', 'Неизвестно')}\nЭкономика: {format_num(stats['экономика'])} $\nАрмия: {format_num(stats['армия'])} тыс.\nТерритория: {stats.get('территория', 'Неизвестно')}")
                    else: await message.answer("Страна свободна.")
                return
            elif message.text.startswith("/war_force") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=2)
                if len(args) >= 3: await message.answer(f"⚔️ ООН ПРИНУДИТЕЛЬНО ОБЪЯВИЛ ВОЙНУ!\nСтрана {args[1]} напала на {args[2]}!")
                return
            elif message.text.startswith("/give_money") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=2)
                if len(args) >= 3:
                    country = args[1].strip()
                    clean_amount = args[2].lower().replace("млрд", "").replace(" ", "").replace("$", "").strip()
                    try: amount = int(clean_amount)
                    except: return await message.answer("⚠️ Сумма должна быть числом!")
                    if country in countries_db:
                        stats = get_country_stats(country)
                        stats['экономика'] += amount
                        custom_stats_db[country] = stats
                        save_json(STATS_FILE, custom_stats_db)
                        await message.answer(f"💸 ООН выделил {amount} млрд $ стране {country}.")
                    else: await message.answer("❌ Страна не занята.")
                return
            elif message.text.startswith("/give_army") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=2)
                if len(args) >= 3:
                    country = args[1].strip()
                    clean_amount = args[2].lower().replace("тыс", "").replace(" ", "").strip()
                    try: amount = int(clean_amount)
                    except: return await message.answer("⚠️ Сумма должна быть числом!")
                    if country in countries_db:
                        stats = get_country_stats(country)
                        stats['армия'] += amount
                        custom_stats_db[country] = stats
                        save_json(STATS_FILE, custom_stats_db)
                        await message.answer(f"🪖 ООН передал {amount} тыс. военных стране {country}.")
                    else: await message.answer("❌ Страна не занята.")
                return
            elif message.text.startswith("/forgive") and message.from_user.id == MAIN_ADMIN_ID:
                args = message.text.split(maxsplit=1)
                if len(args) >= 2 and args[1].strip() in debts_db: 
                    del debts_db[args[1].strip()]; save_json(DEBTS_FILE, debts_db); await message.answer(f"🕊️ Долги {args[1].strip()} прощены.")
                return
            
            # --- УМНАЯ КОМАНДА ВЗЫСКАНИЯ ---
            elif message.text.startswith("/collect") and message.from_user.id == MAIN_ADMIN_ID:
                # Отрезаем саму команду /collect
                args_text = message.text[8:].strip()
                
                # Разделяем по пробелам, чтобы найти сумму в конце
                parts = args_text.split()
                if len(parts) < 2:
                    return await message.answer("⚠️ Формат: /collect [Страна] [Сумма]\nПример: /collect Южная Осетия 2000")
                
                # Последнее слово - это сумма
                clean_amount = parts[-1].lower().replace("млрд", "").replace("$", "").strip()
                try: 
                    amount = int(clean_amount)
                except: 
                    return await message.answer("⚠️ Сумма должна быть числом в конце! Пример: /collect Южная Осетия 2000")
                
                # Всё, что до последнего слова - это название страны
                country = " ".join(parts[:-1]).strip()
                
                if country not in countries_db: 
                    return await message.answer(f"❌ Страны '{country}' нет в игре (или она не занята).")
                if country not in debts_db or debts_db[country] <= 0: 
                    return await message.answer(f"✅ У страны {country} нет долгов.")
                
                stats = get_country_stats(country)
                current_debt = debts_db[country]
                
                if stats['экономика'] < amount:
                    actual_collected = stats['экономика']
                    await message.answer(f"⚠️ В казне {country} недостаточно денег. Изъято всё: {actual_collected} млрд $.")
                else: 
                    actual_collected = amount
                
                stats['экономика'] -= actual_collected
                custom_stats_db[country] = stats
                save_json(STATS_FILE, custom_stats_db)
                
                debts_db[country] -= actual_collected
                if debts_db[country] <= 0: 
                    del debts_db[country]
                    debt_status = "Долг полностью погашен!"
                else: 
                    debt_status = f"Остаток долга: {debts_db[country]} млрд $."
                save_json(DEBTS_FILE, debts_db)
                
                await message.answer(f"⚖️ ООН взыскал {actual_collected} млрд $ со страны {country}!\n{debt_status}")
                return

    # ================= ОБЫЧНЫЕ КОМАНДЫ =================
    if str(message.from_user.id) in banned_users: return
    
    text = message.text if message.text else ""
    user = message.from_user.username or message.from_user.first_name
    my_country = next((c for c, o in countries_db.items() if o == user), None)

    # Реакции
    if message.chat.type != "private" and text:
        t_low = text.lower().strip()
        if t_low == "мир": await message.reply("🕊️ ООН приветствует мирные инициативы!")
        elif t_low == "война": await message.reply("⚔️ ООН напоминает: войны объявляются через /war!")
        elif "морковка" in t_low: await message.reply("🥕 Морковка — не страна! Захват отменен.")
        for word in BAD_WORDS:
            if word in t_low:
                try: await message.delete()
                except: pass
                await message.answer(f"⚠️ {message.from_user.first_name}, оскорбления запрещены!"); break

    if text in ["/start", "/help"]:
        await message.reply("🏛️ Добро пожаловать в ООН!\n\n🌍 /claim [Страна]\n📊 /registry\n⚔️ /war [Страна] [Причина]\n🛡️ /battle [Страна]\n🏗️ /develop [экономика/армия]\n🏦 /loan [Сумма] (раз в сутки)\n💸 /pay [Сумма]\n🤝 /ally [Страна]\n📜 /alliances\n👔 /cabinet", reply_markup=get_help_keyboard()); return

    elif text == "/rules":
        await message.reply("📜 Правила:\n1. ООН всегда прав.\n2. Маты можно, оскорбления стран - нет!\n3. Войны через /war."); return

    elif text == "/cabinet":
        if not my_country: return await message.reply("❌ Вы не управляете страной.")
        await message.reply(f"👑 Кабинет Министров страны {my_country}:", reply_markup=get_president_keyboard()); return

    elif text.startswith("/claim"):
        args = text.split(maxsplit=1)
        if len(args) < 2: return await message.reply("⚠️ /claim [Страна]")
        country = ABBREVIATIONS.get(args[1].strip().lower(), args[1].strip())
        if not any(c.lower() == country.lower() for c in allowed_countries_db["list"]): return await message.reply("❌ Страны не существует.")
        for c in allowed_countries_db["list"]:
            if c.lower() == country.lower(): country = c; break
        if country in countries_db: return await message.reply(f"❌ Страна {country} уже занята!")
        if my_country: return await message.reply(f"❌ Вы уже управляете страной {my_country}!")
        
        countries_db[country] = user; save_json(DB_FILE, countries_db)
        stats = get_country_stats(country)
        
        stats['экономика'] += 100
        stats['армия'] += 50
        custom_stats_db[country] = stats
        save_json(STATS_FILE, custom_stats_db)
        
        await message.reply(f"✅ Вы стали президентом {country}!\n\n🎁 Вам выдан приветственный бонус: +100 экономики и +50 армии!\n\n👥 {stats.get('население')}\n💰 {stats.get('экономика')} млрд $\n🪖 {stats.get('армия')} тыс.\n🗺️ {stats.get('территория')}"); return

    elif text == "/registry":
        if not countries_db: return await message.reply("📊 Пусто.")
        await message.reply("📊 Реестр:\n" + "\n".join([f"🌍 {c} — @{u}" for c, u in countries_db.items()])); return

    elif text == "/roll": await message.reply(f"🎲 Выпало: {random.randint(1, 20)}"); return

    elif text.startswith("/develop"):
        if not my_country: return await message.reply("❌ Вы не управляете страной.")
        stats = get_country_stats(my_country); args = text.split(maxsplit=1)
        if len(args) < 2: return await message.reply(f"🏗️ Казна: {stats['экономика']} млрд. /develop экономика или армия.")
        param = args[1].strip().lower()
        if stats['экономика'] < 50: return await message.reply("❌ Мало денег.")
        if param == "экономика": stats['экономика'] = stats['экономика'] - 50 + 20; await message.reply(f"🏗️ Экономика: {stats['экономика']} млрд.")
        elif param == "армия": stats['экономика'] -= 50; stats['армия'] += 20; await message.reply(f"🪖 Армия: {stats['армия']} тыс.")
        else: return await message.reply("⚠️ Только 'экономика' или 'армия'.")
        custom_stats_db[my_country] = stats; save_json(STATS_FILE, custom_stats_db); return

    elif text.startswith("/loan"):
        if not my_country: return await message.reply("❌ Нет страны.")
        args = text.split(maxsplit=1)
        if len(args) < 2: return await message.reply("⚠️ /loan [Сумма]")
        clean_amount = args[1].lower().replace("млрд", "").replace(" ", "").replace("$", "").strip()
        try: amount = int(clean_amount)
        except: return await message.reply("⚠️ Число!")
        if amount <= 0: return await message.reply("⚠️ Больше нуля.")
        current_debt = debts_db.get(my_country, 0)
        MAX_DEBT = 1000 
        if current_debt + amount > MAX_DEBT:
            return await message.reply(f"❌ ООН отказал в кредите!\nВаш текущий долг: {current_debt} млрд $. Максимальный лимит: {MAX_DEBT} млрд $.\nВы не можете взять больше {MAX_DEBT - current_debt} млрд.")
        now = time.time()
        user_loan_time = cooldowns_db.get(str(message.from_user.id), 0)
        if now - user_loan_time < 86400: 
            time_left = int((86400 - (now - user_loan_time)) / 3600) 
            return await message.reply(f"⏳ Вы недавно брали кредит! Следующий можно взять через {time_left} часов.")
        stats = get_country_stats(my_country); stats['экономика'] += amount; custom_stats_db[my_country] = stats; save_json(STATS_FILE, custom_stats_db)
        debts_db[my_country] = current_debt + amount; save_json(DEBTS_FILE, debts_db)
        cooldowns_db[str(message.from_user.id)] = now; save_json(COOLDOWN_FILE, cooldowns_db)
        await message.reply(f"🏦 Взято {amount} млрд. Общий долг: {debts_db[my_country]}.\n(Следующий кредит доступен через 24 часа)"); return

    elif text.startswith("/pay"):
        if not my_country or my_country not in debts_db: return await message.reply("✅ Нет долгов.")
        args = text.split(maxsplit=1)
        if len(args) < 2: return await message.reply(f"⚠️ /pay [Сумма]. Долг: {debts_db[my_country]}.")
        clean_amount = args[1].lower().replace("млрд", "").replace(" ", "").replace("$", "").strip()
        try: amount = int(clean_amount)
        except: return await message.reply("⚠️ Число!")
        stats = get_country_stats(my_country)
        if amount > stats['экономика']: return await message.reply("❌ Мало денег.")
        if amount > debts_db[my_country]: amount = debts_db[my_country]
        stats['экономика'] -= amount; debts_db[my_country] -= amount; custom_stats_db[my_country] = stats
        save_json(STATS_FILE, custom_stats_db); save_json(DEBTS_FILE, debts_db)
        if debts_db[my_country] == 0: del debts_db[my_country]; save_json(DEBTS_FILE, debts_db); await message.reply("🎉 Долг погашен!")
        else: await message.reply(f"💸 Оплачено {amount}. Остаток: {debts_db[my_country]}."); return

    elif text == "/debts":
        if not debts_db: return await message.reply("📊 Долгов нет.")
        await message.reply("🏦 Долги:\n" + "\n".join([f"• {c}: {d} млрд $" for c, d in debts_db.items()])); return

    elif text.startswith("/ally"):
        if not my_country: return await message.reply("❌ Нет страны.")
        args = text.split(maxsplit=1)
        if len(args) < 2: return await message.reply("⚠️ /ally [Страна]")
        target = ABBREVIATIONS.get(args[1].strip().lower(), args[1].strip())
        if target == my_country: return await message.reply("🤦‍♂️ Нельзя с собой.")
        if target not in countries_db: return await message.reply("❌ Нет такой.")
        alliances_db[my_country] = target; save_json(ALLIANCES_FILE, alliances_db)
        await message.reply(f"🤝 Альянс: {my_country} и {target}."); return

    elif text == "/alliances":
        if not alliances_db: return await message.reply("📊 Нет альянсов.")
        await message.reply("🤝 Альянсы:\n" + "\n".join([f"• {c} 🤝 {a}" for c, a in alliances_db.items()])); return

    elif text.startswith("/war"):
        if not my_country: return await message.reply("❌ Нет страны.")
        args = text.split(maxsplit=2)
        if len(args) < 3: return await message.reply("⚠️ /war [Страна] [Причина]")
        target = ABBREVIATIONS.get(args[1].strip().lower(), args[1].strip()); reason = args[2].strip()
        if target == my_country: return await message.reply("🤦‍♂️ Нельзя на себя!")
        if target not in countries_db: return await message.reply("❌ Нет такой.")
        ally_warn = "⚠️ ВНИМАНИЕ: Это ваш союзник!" if alliances_db.get(target) == my_country else ""
        await message.reply(f"⚔️ ВОЙНА!\n{my_country} напала на {target}!\n📜 {reason}\n{ally_warn}\n\n/battle {target}"); return

    elif text.startswith("/battle"):
        if not my_country: return await message.reply("❌ Нет страны.")
        args = text.split(maxsplit=1)
        if len(args) < 2: return await message.reply("⚠️ /battle [Страна]")
        target = ABBREVIATIONS.get(args[1].strip().lower(), args[1].strip())
        if target == my_country: return await message.reply("🤦‍♂️ Нельзя на себя.")
        if target not in countries_db: return await message.reply("❌ Нет такой.")
        my_st = get_country_stats(my_country); t_st = get_country_stats(target)
        mr = random.randint(1, 20); tr = random.randint(1, 20)
        mp = my_st['армия'] + mr; tp = t_st['армия'] + tr
        if mp > tp: win, lose, w_st, l_st, wr, lr = my_country, target, my_st, t_st, mr, tr
        elif tp > mp: win, lose, w_st, l_st, wr, lr = target, my_country, t_st, my_st, tr, mr
        else: return await message.reply("🤝 Ничья!")
        es = int(l_st['экономика'] * 0.2); as_ = int(l_st['армия'] * 0.1)
        w_st['экономика'] += es; w_st['армия'] += as_; l_st['экономика'] = max(0, l_st['экономика'] - es); l_st['армия'] = max(0, l_st['армия'] - as_)
        custom_stats_db[win] = w_st; custom_stats_db[lose] = l_st; save_json(STATS_FILE, custom_stats_db)
        await message.reply(f"⚔️ БИТВА!\n{my_country} ({my_st['армия']}+{mr}) = {mp}\n{target} ({t_st['армия']}+{tr}) = {tp}\n\n🏆 ПОБЕДА: {win}!\n💰 Забрано {es} экономики и {as_} армии."); return

    elif text == "/capitulate":
        if not my_country: return await message.reply("❌ Нет страны.")
        del countries_db[my_country]; save_json(DB_FILE, countries_db)
        await message.reply(f"🏳️ Капитуляция! {my_country} свободна."); return

    elif text == "/revolution":
        res = random.randint(1, 20)
        if res >= 15: await message.reply(f"🔥 РЕВОЛЮЦИЯ УСПЕШНА! ({res}/20)")
        else: await message.reply(f"🛡️ ПРОВАЛ! ({res}/20)")
        return

@dp.callback_query()
async def handle_callbacks(callback: types.CallbackQuery):
    if callback.data == "help_info": await callback.message.answer("📖 Как играть: /claim -> /develop -> /war -> /battle.")
    elif callback.data == "help_contact": await callback.message.answer(f"👑 Связь с ООН:\n{CONTACT_MAIN}\n{CONTACT_ADMIN1}\n{CONTACT_ADMIN2}")
    elif callback.data == "appoint_vice": await callback.message.answer("Напишите: /appoint_vice @username")
    elif callback.data == "appoint_def": await callback.message.answer("Напишите: /appoint_def @username")
    elif callback.data == "appoint_press": await callback.message.answer("Напишите: /appoint_press @username")
    elif callback.data == "view_officials":
        user = callback.from_user.username or callback.from_user.first_name
        my_c = next((c for c, o in countries_db.items() if o == user), None)
        if not my_c: await callback.message.answer("❌ Вы не управляете страной.")
        else:
            offs = officials_db.get(my_c, {})
            if not offs: await callback.message.answer("Министров нет.")
            else:
                t = f"👑 Кабинет {my_c}:\n"
                if "vice" in offs: t += f"👔 Вице: {offs['vice']}\n"
                if "def" in offs: t += f"🛡️ Мин. Обороны: {offs['def']}\n"
                if "press" in offs: t += f"📢 Пресс-секретарь: {offs['press']}\n"
                await callback.message.answer(t)
    await callback.answer()

async def main():
    logging.basicConfig(level=logging.INFO)
    print("Бот запущен! Идем в Telegram...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
