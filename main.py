import asyncio
import logging
import json
import os
import random
import time
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher, types
from aiogram.types import ChatPermissions, InlineKeyboardMarkup, InlineKeyboardButton
from country_data import DEFAULT_STATS

# ================= НАСТРОЙКИ =================
BOT_TOKEN = os.getenv("BOT_TOKEN")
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
CLAIM_BONUS_FILE = "claim_bonus.json"
SANCTIONS_FILE = "sanctions.json"
NUKES_FILE = "nukes.json"
INTEL_FILE = "intel.json"

BAD_WORDS = ["рашк", "пиндос", "хохл", "америкос", "чурк", "хач", "жид", "нигг", "фашист", "нацист"]
ABBREVIATIONS = {"днр": "Донецкая Народная Республика", "лнр": "Луганская Народная Республика", "рф": "Россия", "сша": "Соединенные Штаты Америки", "кнр": "Китай"}

def load_json(file):
    if os.path.exists(file):
        with open(file, "r", encoding="utf-8") as f: return json.load(f)
    return {}

def save_json(file, data):
    tmp = file + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, indent=4)
    os.replace(tmp, file)

countries_db = load_json(DB_FILE)
admins_list = load_json(ADMIN_FILE)
custom_stats_db = load_json(STATS_FILE) 
allowed_countries_db = load_json(ALLOWED_COUNTRIES_FILE)
banned_users = load_json(BANNED_FILE)
debts_db = load_json(DEBTS_FILE)
alliances_db = load_json(ALLIANCES_FILE)
officials_db = load_json(OFFICIALS_FILE) 
cooldowns_db = load_json(COOLDOWN_FILE) 
claim_bonus_db = load_json(CLAIM_BONUS_FILE)
sanctions_db = load_json(SANCTIONS_FILE)
nukes_db = load_json(NUKES_FILE)
intel_db = load_json(INTEL_FILE)

active_challenges = {} 

if not allowed_countries_db:
    allowed_countries_db = {"list": list(DEFAULT_STATS.keys())}
    save_json(ALLOWED_COUNTRIES_FILE, allowed_countries_db)

# Автоматически добавляем все страны из базы в разрешенные
for c in DEFAULT_STATS.keys():
    if c not in allowed_countries_db["list"]:
        allowed_countries_db["list"].append(c)
save_json(ALLOWED_COUNTRIES_FILE, allowed_countries_db)

authorized_users = set()
if str(MAIN_ADMIN_ID) not in admins_list:
    admins_list[str(MAIN_ADMIN_ID)] = "Главный ООН"
    save_json(ADMIN_FILE, admins_list)

def parse_amount(s: str):
    clean = s.lower().replace("млрд", "").replace("трлн", "").replace("тыс", "").replace("$", "").replace(" ", "").strip()
    try:
        val = int(clean)
        return val if val > 0 else None
    except: return None

def resolve_country(name_str):
    name_str = name_str.strip()
    abbr = ABBREVIATIONS.get(name_str.lower())
    if abbr: return abbr
    for c in allowed_countries_db["list"]:
        if c.lower() == name_str.lower(): return c
    return name_str

def get_country_stats(country):
    if country in custom_stats_db: return custom_stats_db[country].copy()
    if country in DEFAULT_STATS: return DEFAULT_STATS[country].copy()
    new_stats = {"население": f"{random.randint(5, 100)} млн", "экономика": random.randint(20, 800), "армия": random.randint(10, 600), "территория": f"{random.randint(50, 5000)} тыс. км²"}
    custom_stats_db[country] = new_stats; save_json(STATS_FILE, custom_stats_db)
    return new_stats.copy()

def format_num(n):
    if n >= 1000000: return f"{n/1000000:.1f} трлн"
    if n >= 1000: return f"{n/1000:.1f} кк"
    return str(n)

def get_help_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="📖 Пояснение", callback_data="help_info")],[InlineKeyboardButton(text="👑 Связаться с ООН", callback_data="help_contact")]])

def get_president_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👔 Вице-президент", callback_data="appoint_vice")],
        [InlineKeyboardButton(text="🛡️ Мин. Обороны", callback_data="appoint_def")],
        [InlineKeyboardButton(text="📢 Пресс-секретарь", callback_data="appoint_press")],
        [InlineKeyboardButton(text="👀 Состав", callback_data="view_officials")]
    ])

@dp.message()
async def global_handler(message: types.Message):
    if not message.from_user: return
    text = message.text or ""
    
    # ================= АДМИН-ПАНЕЛЬ =================
    if message.chat.type == "private":
        if text == SECRET_PASSWORD:
            if str(message.from_user.id) in admins_list:
                authorized_users.add(message.from_user.id)
                await message.answer(f"🔓 Доступ разрешен!\nДобро пожаловать, {admins_list[str(message.from_user.id)]}.\n\n/admin_help — команды")
            else: await message.answer("⛔ Отказано в доступе.")
            return

        if message.from_user.id in authorized_users:
            if text == "/admin_help":
                await message.answer(
                    "🕵️ КОМАНДЫ ООН:\n/hide\n/appoint\n/addcountry\n/setstat\n/nuke_country\n/nuke_all\n"
                    "/give_money\n/give_army\n/forgive\n/collect\n\n"
                    "🌍 СОБЫТИЯ:\n/event [Текст]\n\n🚫 САНКЦИИ:\n/sanction [Страна]\n/unsanction [Страна]"
                )
                return
            elif text == "/hide":
                authorized_users.discard(message.from_user.id); await message.answer("🔒 Панель скрыта."); return
            
            elif text.startswith("/give_money") and message.from_user.id == MAIN_ADMIN_ID:
                args = text[len("/give_money"):].strip().split(maxsplit=1)
                if len(args) >= 2:
                    country, amount = resolve_country(args[0]), parse_amount(args[1])
                    if amount and country in countries_db:
                        stats = get_country_stats(country); stats['экономика'] += amount
                        custom_stats_db[country] = stats; save_json(STATS_FILE, custom_stats_db)
                        await message.answer(f"💸 Выдано {amount} млрд $ стране {country}.")
                    else: await message.answer("⚠️ Ошибка.")
                return
                
            elif text.startswith("/give_army") and message.from_user.id == MAIN_ADMIN_ID:
                args = text[len("/give_army"):].strip().split(maxsplit=1)
                if len(args) >= 2:
                    country, amount = resolve_country(args[0]), parse_amount(args[1])
                    if amount and country in countries_db:
                        stats = get_country_stats(country); stats['армия'] += amount
                        custom_stats_db[country] = stats; save_json(STATS_FILE, custom_stats_db)
                        await message.answer(f"🪖 Выдано {amount} тыс. армии стране {country}.")
                    else: await message.answer("⚠️ Ошибка.")
                return

            elif text.startswith("/give") and message.from_user.id == MAIN_ADMIN_ID:
                args = text[len("/give"):].strip().split(maxsplit=1)
                if len(args) >= 2:
                    target_id, country = args[0].strip(), resolve_country(args[1])
                    for c, o in list(countries_db.items()):
                        if o == target_id: del countries_db[c]
                    countries_db[country] = target_id; save_json(DB_FILE, countries_db)
                    await message.answer(f"✅ Игроку {target_id} выдана {country}!")
                return
                
            elif text.startswith("/setstat") and message.from_user.id == MAIN_ADMIN_ID:
                args = text[len("/setstat"):].strip().split(maxsplit=2)
                if len(args) >= 3:
                    country, param, val_str = resolve_country(args[0]), args[1].lower(), args[2]
                    if param not in ["население", "экономика", "армия", "территория"]:
                        return await message.answer("⚠️ Неверный параметр.")
                    val = parse_amount(val_str) if param in ["экономика", "армия"] else val_str
                    if not val: return await message.answer("⚠️ Нужно число.")
                    if country not in custom_stats_db: custom_stats_db[country] = get_country_stats(country)
                    custom_stats_db[country][param] = val; save_json(STATS_FILE, custom_stats_db)
                    await message.answer(f"✅ {country}: {param} = {val}")
                return
            elif text.startswith("/addcountry") and message.from_user.id == MAIN_ADMIN_ID:
                args = text[len("/addcountry"):].strip()
                if not args: return await message.answer("⚠️ Формат: /addcountry [Страна]")
                new_country = args
                if new_country not in allowed_countries_db["list"]:
                allowed_countries_db["list"].append(new_country)
            save_json(ALLOWED_COUNTRIES_FILE, allowed_countries_db)
            await message.answer(f"✅ Страна {new_country} добавлена в белый список!")
                else:
                await message.answer("Эта страна уже есть в списке.")
                    return
elif text.startswith("/collect") and message.from_user.id == MAIN_ADMIN_ID:
                args = text[len("/collect"):].strip().split()
                if len(args) >= 2:
                    amount = parse_amount(args[-1]); country = resolve_country(" ".join(args[:-1]))
                    if amount and country in debts_db:
                        stats = get_country_stats(country); actual = min(amount, stats['экономика'], debts_db[country])
                        stats['экономика'] -= actual; custom_stats_db[country] = stats; save_json(STATS_FILE, custom_stats_db)
                        debts_db[country] -= actual
                        if debts_db[country] <= 0: del debts_db[country]
                        save_json(DEBTS_FILE, debts_db)
                        await message.answer(f"⚖️ Взыскано {actual} млрд $ с {country}.")
                return

            elif text.startswith("/event") and message.from_user.id == MAIN_ADMIN_ID:
                args = text[len("/event"):].strip()
                if not args: return await message.answer("⚠️ /event [Текст]")
                if "кризис" in args.lower():
                    for c in countries_db:
                        st = get_country_stats(c); st['экономика'] = int(st['экономика'] * 0.9)
                        custom_stats_db[c] = st
                    save_json(STATS_FILE, custom_stats_db)
                    await message.answer(f"🌍 СОБЫТИЕ: {args}\n(Все страны потеряли 10% экономики!)")
                else:
                    await message.answer(f"🌍 СОБЫТИЕ ООН: {args}\n(Скопируй в чат!)")
                return

            elif text.startswith("/sanction") and message.from_user.id == MAIN_ADMIN_ID:
                country = resolve_country(text[len("/sanction"):].strip())
                if country in countries_db:
                    sanctions_db[country] = True; save_json(SANCTIONS_FILE, sanctions_db)
                    await message.answer(f"🚫 На {country} наложены санкции!")
                return
            elif text.startswith("/unsanction") and message.from_user.id == MAIN_ADMIN_ID:
                country = resolve_country(text[len("/unsanction"):].strip())
                if country in sanctions_db:
                    del sanctions_db[country]; save_json(SANCTIONS_FILE, sanctions_db)
                    await message.answer(f"✅ Санкции с {country} сняты.")
                return

    # ================= ИГРОВЫЕ КОМАНДЫ =================
    if str(message.from_user.id) in banned_users: return
    user = message.from_user.username or message.from_user.first_name
    my_country = next((c for c, o in countries_db.items() if o == user), None)

    if message.chat.type != "private" and text and not text.startswith('/'):
        for w in text.lower().split():
            if w in BAD_WORDS:
                try: await message.delete()
                except: pass
                await message.answer(f"⚠️ {message.from_user.first_name}, оскорбления запрещены!")
                return

    if text in ["/start", "/help"]:
        await message.reply(
            "🏛️ Добро пожаловать в ООН!\n\n"
            "🌍 /claim [Страна]\n📊 /registry\n⚔️ /war [Страна] [Причина]\n"
            "🛡️ /battle [Страна] (вызов)\n🏗️ /develop [эк/арм]\n"
            "🏦 /loan [Сумма]\n💸 /pay [Сумма]\n🤝 /ally [Страна]\n"
            "🕵️ /spy [Страна] — шпионаж\n💣 /build_nuke — ядерка\n"
            "☢️ /nuke [Страна] — удар\n⚡ /sabotage [Страна] — диверсия\n"
            "💰 /tax — налоги (раз в час)\n🚨 /un_scandal [Страна] — созвать ООН\n👔 /cabinet",
            reply_markup=get_help_keyboard()); return

    elif text.startswith("/claim"):
        args = text[len("/claim"):].strip()
        if not args: return await message.reply("⚠️ /claim [Страна]")
        country = resolve_country(args)
        if not any(c.lower() == country.lower() for c in allowed_countries_db["list"]): 
            return await message.reply("❌ Страны не существует.")
        if country in countries_db: return await message.reply(f"❌ {country} уже занята!")
        if my_country: return await message.reply(f"❌ Вы уже управляете {my_country}!")
        
        countries_db[country] = user; save_json(DB_FILE, countries_db)
        stats = get_country_stats(country)
        
        bonus_text = ""
        if str(message.from_user.id) not in claim_bonus_db:
            stats['экономика'] += 100; stats['армия'] += 50
            custom_stats_db[country] = stats; save_json(STATS_FILE, custom_stats_db)
            claim_bonus_db[str(message.from_user.id)] = True; save_json(CLAIM_BONUS_FILE, claim_bonus_db)
            bonus_text = "🎁 Бонус новичка: +100 эк, +50 арм!"
            
        await message.reply(f"✅ Вы президент {country}!\n{bonus_text}\n\n👥 {stats.get('население')}\n💰 {stats.get('экономика')} млрд $\n🪖 {stats.get('армия')} тыс.\n🗺️ {stats.get('территория')}"); return

    elif text == "/tax":
        if not my_country: return await message.reply("❌ Нет страны.")
        now = time.time()
        if now - cooldowns_db.get(f"tax_{my_country}", 0) < 3600: return await message.reply("⏳ Налоги уже собраны.")
        stats = get_country_stats(my_country)
        tax = int(stats['экономика'] * 0.05)
        stats['экономика'] += tax; custom_stats_db[my_country] = stats; save_json(STATS_FILE, custom_stats_db)
        cooldowns_db[f"tax_{my_country}"] = now; save_json(COOLDOWN_FILE, cooldowns_db)
        await message.reply(f"💰 Собрано налогов: +{tax} млрд $."); return

    elif text.startswith("/spy"):
        if not my_country: return await message.reply("❌ Нет страны.")
        target = resolve_country(text[len("/spy"):].strip())
        if target not in countries_db: return await message.reply("❌ Нет такой страны.")
        stats = get_country_stats(my_country)
        if stats['экономика'] < 50: return await message.reply("❌ Нужно 50 эк.")
        stats['экономика'] -= 50; custom_stats_db[my_country] = stats; save_json(STATS_FILE, custom_stats_db)
        
        t_st = get_country_stats(target)
        nuke_info = ""
        if nukes_db.get(target):
            if random.random() < 0.7:
                nuke_info = "\n☢️ ВНИМАНИЕ! РАЗВЕДКА ДОНОСИТ: У ПРОТИВНИКА ЕСТЬ ЯДЕРНОЕ ОРУЖИЕ!"
                if my_country not in intel_db: intel_db[my_country] = []
                if target not in intel_db[my_country]:
                    intel_db[my_country].append(target)
                    save_json(INTEL_FILE, intel_db)
            else:
                nuke_info = "\n🔍 Разведка не обнаружила ядерного арсенала."
        
        await message.reply(f"🕵️ РАЗВЕДКА: {target}\n💰 Эк: {format_num(t_st['экономика'])}\n🪖 Арм: {format_num(t_st['армия'])}\n👥 {t_st['население']}\n🗺️ {t_st['территория']}{nuke_info}"); return

    elif text.startswith("/un_scandal"):
        if not my_country: return await message.reply("❌ Нет страны.")
        target = resolve_country(text[len("/un_scandal"):].strip())
        if target not in countries_db: return await message.reply("❌ Нет такой страны.")
        if my_country not in intel_db or target not in intel_db[my_country]:
            return await message.reply("❌ У вас нет доказательств! Сначала проведите разведку (/spy).")
        if not nukes_db.get(target):
            return await message.reply("❌ Разведка ошиблась (ядерки нет).")
            
        await message.reply(
            f"🚨🚨 СРОЧНОЕ ЗАСЕДАНИЕ ООН! 🚨🚨\n\n"
            f"Страна {my_country} (@{user}) выступила с обвинением!\n"
            f"По данным разведки, страна {target} тайно создала ЯДЕРНОЕ ОРУЖИЕ!\n\n"
            f"🌍 Мир в опасности! ООН призывает все страны дать ответ."
        ); return

    elif text == "/build_nuke":
        if not my_country: return await message.reply("❌ Нет страны.")
        if nukes_db.get(my_country): return await message.reply("☢️ Уже есть.")
        stats = get_country_stats(my_country)
        if stats['экономика'] < 1000: return await message.reply("❌ Нужно 1000 эк.")
        stats['экономика'] -= 1000; custom_stats_db[my_country] = stats; save_json(STATS_FILE, custom_stats_db)
        nukes_db[my_country] = True; save_json(NUKES_FILE, nukes_db)
        await message.reply("☢️ ЯДЕРКА ПОСТРОЕНА!\nНо это тайна. Враги могут узнать через /spy."); return

    elif text.startswith("/nuke"):
        if not my_country or not nukes_db.get(my_country): return await message.reply("❌ Нет ядерки.")
        target = resolve_country(text[len("/nuke"):].strip())
        if target not in countries_db: return await message.reply("❌ Нет такой страны.")
        
        t_st = get_country_stats(target)
        t_st['экономика'] = int(t_st['экономика'] * 0.5); t_st['армия'] = int(t_st['армия'] * 0.5)
        custom_stats_db[target] = t_st; save_json(STATS_FILE, custom_stats_db)
        
        del nukes_db[my_country]; save_json(NUKES_FILE, nukes_db)
        sanctions_db[my_country] = True; save_json(SANCTIONS_FILE, sanctions_db)
        
        await message.reply(f"☢️ ЯДЕРНЫЙ УДАР ПО {target}!\nУрон: -50% эк и армии.\n⚠️ ООН наложил санкции на {my_country}! Ядерка уничтожена."); return

    elif text.startswith("/sabotage"):
        if not my_country: return await message.reply("❌ Нет страны.")
        target = resolve_country(text[len("/sabotage"):].strip())
        if target not in countries_db: return await message.reply("❌ Нет такой страны.")
        stats = get_country_stats(my_country)
        if stats['экономика'] < 100: return await message.reply("❌ Нужно 100 эк.")
        stats['экономика'] -= 100; custom_stats_db[my_country] = stats; save_json(STATS_FILE, custom_stats_db)
        
        if random.random() < 0.5:
            t_st = get_country_stats(target); stolen = int(t_st['армия'] * 0.1)
            t_st['армия'] = max(0, t_st['армия'] - stolen)
            custom_stats_db[target] = t_st; save_json(STATS_FILE, custom_stats_db)
            await message.reply(f"⚡ ДИВЕРСИЯ УСПЕШНА! Ты украл {stolen} тыс. армии у {target}.")
        else:
            await message.reply("❌ Диверсия провалилась!"); return

    elif text.startswith("/develop"):
        if not my_country: return await message.reply("❌ Нет страны.")
        stats = get_country_stats(my_country); args = text[len("/develop"):].strip().lower()
        if not args: return await message.reply(f"🏗️ Казна: {stats['экономика']} млрд.")
        if stats['экономика'] < 50: return await message.reply("❌ Мало денег.")
        if args == "экономика": stats['экономика'] = stats['экономика'] - 50 + 20; await message.reply(f"🏗️ Экономика: {stats['экономика']} млрд.")
        elif args == "армия": stats['экономика'] -= 50; stats['армия'] += 20; await message.reply(f"🪖 Армия: {stats['армия']} тыс.")
        else: return await message.reply("⚠️ Только 'экономика' или 'армия'.")
        custom_stats_db[my_country] = stats; save_json(STATS_FILE, custom_stats_db); return

    elif text.startswith("/loan"):
        if not my_country: return await message.reply("❌ Нет страны.")
        if sanctions_db.get(my_country): return await message.reply("🚫 Ваша страна под санкциями ООН.")
        amount = parse_amount(text[len("/loan"):].strip())
        if not amount: return await message.reply("⚠️ Введите положительное число!")
        current_debt = debts_db.get(my_country, 0); MAX_DEBT = 1000 
        if current_debt + amount > MAX_DEBT: return await message.reply(f"❌ Лимит долга {MAX_DEBT}.")
        now = time.time()
        if now - cooldowns_db.get(str(message.from_user.id), 0) < 86400: return await message.reply("⏳ Кредит через 24 часа.")
        stats = get_country_stats(my_country); stats['экономика'] += amount
        custom_stats_db[my_country] = stats; save_json(STATS_FILE, custom_stats_db)
        debts_db[my_country] = current_debt + amount; save_json(DEBTS_FILE, debts_db)
        cooldowns_db[str(message.from_user.id)] = now; save_json(COOLDOWN_FILE, cooldowns_db)
        await message.reply(f"🏦 Взято {amount} млрд. Долг: {debts_db[my_country]}."); return

    elif text.startswith("/pay"):
        if not my_country or my_country not in debts_db: return await message.reply("✅ Нет долгов.")
        amount = parse_amount(text[len("/pay"):].strip())
        if not amount: return await message.reply("⚠️ Введите положительное число!")
        stats = get_country_stats(my_country)
        if amount > stats['экономика']: return await message.reply("❌ Мало денег.")
        if amount > debts_db[my_country]: amount = debts_db[my_country]
        stats['экономика'] -= amount; debts_db[my_country] -= amount
        custom_stats_db[my_country] = stats; save_json(STATS_FILE, custom_stats_db)
        if debts_db[my_country] <= 0: del debts_db[my_country]; save_json(DEBTS_FILE, debts_db); await message.reply("🎉 Долг погашен!")
        else: save_json(DEBTS_FILE, debts_db); await message.reply(f"💸 Оплачено {amount}. Остаток: {debts_db[my_country]}."); return

    elif text == "/registry":
        if not countries_db: return await message.reply("📊 Пусто.")
        await message.reply("📊 Реестр:\n" + "\n".join([f"🌍 {c} — @{u}" for c, u in countries_db.items()])); return

    elif text.startswith("/battle"):
        args = text[len("/battle"):].strip()
        if not my_country: return await message.reply("❌ Нет страны.")
        if not args: return await message.reply("⚠️ /battle [Страна]")
        target = resolve_country(args)
        if target == my_country: return await message.reply("🤦‍♂️ Нельзя напасть на себя.")
        if target not in countries_db: return await message.reply("❌ Нет такой страны.")
        active_challenges[target] = my_country
        await message.reply(f"⚔️ ВЫЗОВ!\n{my_country} вызывает {target}!\n/accept или /decline."); return

    elif text == "/accept":
        if not my_country: return await message.reply("❌ Нет страны.")
        attacker = next((atk for atk, dfd in active_challenges.items() if dfd == my_country), None)
        if not attacker: return await message.reply("❌ Вас никто не вызывал.")
        del active_challenges[my_country]
        my_st = get_country_stats(my_country); t_st = get_country_stats(attacker)
        mr = random.randint(1, 20); tr = random.randint(1, 20)
        mp = my_st['армия'] + mr; tp = t_st['армия'] + tr
        if mp > tp: win, lose, w_st, l_st, wr, lr = my_country, attacker, my_st, t_st, mr, tr
        elif tp > mp: win, lose, w_st, l_st, wr, lr = attacker, my_country, t_st, my_st, tr, mr
        else: return await message.reply("🤝 Ничья!")
        es = int(l_st['экономика'] * 0.2); as_ = int(l_st['армия'] * 0.1)
        w_st['экономика'] += es; w_st['армия'] += as_; l_st['экономика'] = max(0, l_st['экономика'] - es); l_st['армия'] = max(0, l_st['армия'] - as_)
        custom_stats_db[win] = w_st; custom_stats_db[lose] = l_st; save_json(STATS_FILE, custom_stats_db)
        await message.reply(f"⚔️ БИТВА!\n{attacker} ({t_st['армия']}+{tr}) = {tp}\n{my_country} ({my_st['армия']}+{mr}) = {mp}\n🏆 ПОБЕДА: {win}!\n💰 Забрано {es} эк и {as_} арм."); return

    elif text == "/decline":
        if not my_country: return await message.reply("❌ Нет страны.")
        attacker = next((atk for atk, dfd in active_challenges.items() if dfd == my_country), None)
        if not attacker: return await message.reply("❌ Вас никто не вызывал.")
        del active_challenges[my_country]
        await message.reply(f"🏳️ {my_country} отказалась от боя."); return

    elif text.startswith("/war"):
        args = text[len("/war"):].strip().split(maxsplit=1)
        if not my_country: return await message.reply("❌ Нет страны.")
        if len(args) < 2: return await message.reply("⚠️ /war [Страна] [Причина]")
        target, reason = resolve_country(args[0]), args[1]
        if target == my_country: return await message.reply("🤦‍♂️ Нельзя на себя!")
        if target not in countries_db: return await message.reply("❌ Нет такой страны.")
        ally_warn = "⚠️ ВНИМАНИЕ: Это ваш союзник!" if alliances_db.get(target) == my_country else ""
        await message.reply(f"⚔️ ВОЙНА!\n{my_country} напала на {target}!\n📜 {reason}\n{ally_warn}\n\n/battle {target}"); return

    elif text.startswith("/ally"):
        args = text[len("/ally"):].strip()
        if not my_country: return await message.reply("❌ Нет страны.")
        if not args: return await message.reply("⚠️ /ally [Страна]")
        target = resolve_country(args)
        if target == my_country: return await message.reply("🤦‍♂️ Нельзя с собой.")
        if target not in countries_db: return await message.reply("❌ Нет такой.")
        alliances_db[my_country] = target; save_json(ALLIANCES_FILE, alliances_db)
        await message.reply(f"🤝 Альянс: {my_country} и {target}."); return

    elif text == "/alliances":
        if not alliances_db: return await message.reply("📊 Нет альянсов.")
        await message.reply("🤝 Альянсы:\n" + "\n".join([f"• {c} 🤝 {a}" for c, a in alliances_db.items()])); return

    elif text == "/cabinet":
        if not my_country: return await message.reply("❌ Вы не управляете страной.")
        await message.reply(f"👑 Кабинет Министров страны {my_country}:", reply_markup=get_president_keyboard()); return

    elif text == "/capitulate":
        if not my_country: return await message.reply("❌ Нет страны.")
        del countries_db[my_country]; save_json(DB_FILE, countries_db)
        await message.reply(f"🏳️ Капитуляция! {my_country} свободна."); return

    elif text == "/revolution":
        res = random.randint(1, 20)
        if res >= 15: await message.reply(f"🔥 РЕВОЛЮЦИЯ УСПЕШНА! ({res}/20)")
        else: await message.reply(f"🛡️ ПРОВАЛ! ({res}/20)"); return

@dp.callback_query()
async def handle_callbacks(callback: types.CallbackQuery):
    if callback.data == "help_info": await callback.message.answer("📖 Как играть: /claim -> /develop -> /war -> /battle. Новичкам: /spy, /tax.")
    elif callback.data == "help_contact": await callback.message.answer(f"👑 Связь с ООН:\n{CONTACT_MAIN}\n{CONTACT_ADMIN1}\n{CONTACT_ADMIN2}")
    elif callback.data in ["appoint_vice", "appoint_def", "appoint_press"]: await callback.message.answer("⚠️ Эта функция в разработке.")
    elif callback.data == "view_officials": await callback.message.answer("👑 Министров пока нет.")
    await callback.answer()

async def main():
    logging.basicConfig(level=logging.INFO)
    print("Бот запущен! Идем в Telegram...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
