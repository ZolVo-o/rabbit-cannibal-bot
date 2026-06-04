"""
Бот «Заяц-людоед» для Telegram
Зависимости: pip install aiogram asyncio
Для запуска: python main.py
Установите BOT_TOKEN в переменную окружения или в коде ниже
"""

import asyncio
import json
import random
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional, List
import os

from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Токен бота (установите свой)
BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")

# Инициализация бота
bot = Bot(token=BOT_TOKEN)
storage = MemoryStorage()
dp = Dispatcher(storage=storage)

# Файлы данных
WHITELIST_FILE = "whitelist.json"
RABBIT_FILE = "rabbit.json"
USERS_FILE = "users.json"
DUELS_FILE = "duels.json"

# ============= СТРУКТУРЫ ДАННЫХ =============

class DuelState(StatesGroup):
    """Состояния для дуэлей"""
    waiting = State()
    in_progress = State()

# Глобальные данные (загружаются из JSON)
whitelist: List[int] = []
rabbit_data: Dict = {}
users_data: Dict[str, Dict] = {}
active_duels: Dict[str, Dict] = {}
boss_fight: Optional[Dict] = None

# ============= ФУНКЦИИ РАБОТЫ С JSON =============

def load_whitelist():
    """Загрузка белого списка"""
    global whitelist
    try:
        with open(WHITELIST_FILE, 'r', encoding='utf-8') as f:
            whitelist = json.load(f)
        logger.info(f"Загружен whitelist: {len(whitelist)} пользователей")
    except FileNotFoundError:
        # Создаём пустой белый список (заполните ID вручную)
        whitelist = []
        save_whitelist()
        logger.warning("Создан пустой whitelist.json. Добавьте ID пользователей!")

def save_whitelist():
    """Сохранение белого списка"""
    with open(WHITELIST_FILE, 'w', encoding='utf-8') as f:
        json.dump(whitelist, f, ensure_ascii=False, indent=2)

def load_rabbit():
    """Загрузка данных зайца"""
    global rabbit_data
    try:
        with open(RABBIT_FILE, 'r', encoding='utf-8') as f:
            rabbit_data = json.load(f)
        logger.info(f"Загружен заяц: {rabbit_data.get('name', 'не создан')}")
    except FileNotFoundError:
        rabbit_data = {
            "name": None,
            "weight": 50,
            "size": 2.0,
            "victims": 0,
            "hunger": 0,
            "last_hunger_update": datetime.now().isoformat(),
            "wins": 0
        }
        save_rabbit()

def save_rabbit():
    """Сохранение данных зайца"""
    with open(RABBIT_FILE, 'w', encoding='utf-8') as f:
        json.dump(rabbit_data, f, ensure_ascii=False, indent=2)

def load_users():
    """Загрузка данных пользователей"""
    global users_data
    try:
        with open(USERS_FILE, 'r', encoding='utf-8') as f:
            users_data = json.load(f)
        logger.info(f"Загружено {len(users_data)} профилей")
    except FileNotFoundError:
        users_data = {}
        save_users()

def save_users():
    """Сохранение данных пользователей"""
    with open(USERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(users_data, f, ensure_ascii=False, indent=2)

def get_user_profile(user_id: int) -> Dict:
    """Получение или создание профиля пользователя"""
    uid = str(user_id)
    if uid not in users_data:
        users_data[uid] = {
            "weight": 70,
            "eaten_count": 0,
            "wins": 0,
            "losses": 0,
            "immunity_until": None
        }
        save_users()
    return users_data[uid]

# ============= ПРОВЕРКА ДОСТУПА =============

def is_whitelisted(user_id: int) -> bool:
    """Проверка, находится ли пользователь в белом списке"""
    return user_id in whitelist

def is_creator(user_id: int) -> bool:
    """Проверка, является ли пользователь создателем (первый в whitelist)"""
    return len(whitelist) > 0 and user_id == whitelist[0]

async def check_access(message: Message) -> bool:
    """Проверка доступа с отправкой сообщения при отказе"""
    if not is_whitelisted(message.from_user.id):
        await message.answer("❌ У вас нет доступа к этому боту.")
        return False
    return True

# ============= ЭВОЛЮЦИЯ ЗАЙЦА =============

def get_evolution_stage(victims: int) -> tuple:
    """Получение стадии эволюции по количеству жертв"""
    if victims < 10:
        return ("Зайчонок", 0)
    elif victims < 20:
        return ("Людоед", 0.1)
    elif victims < 30:
        return ("Гигантский", 0.1)
    elif victims < 40:
        return ("Дракон", 0.1)
    else:
        return ("Катаклизм", 0.1)

def can_eat_multiple(victims: int) -> int:
    """Сколько целей может съесть за раз"""
    if victims >= 40:  # Катаклизм - всех
        return 99
    elif victims >= 20:  # Гигантский - двоих
        return 2
    return 1

def ignores_immunity(victims: int) -> bool:
    """Игнорирует ли заяц иммунитет"""
    return victims >= 30  # Дракон и выше

# ============= СИСТЕМА ГОЛОДА =============

async def hunger_timer():
    """Таймер голода - каждые 30 минут +10 голода"""
    while True:
        await asyncio.sleep(1800)  # 30 минут
        
        if rabbit_data.get("name"):
            rabbit_data["hunger"] = min(100, rabbit_data["hunger"] + 10)
            rabbit_data["last_hunger_update"] = datetime.now().isoformat()
            save_rabbit()
            
            # Если голод > 70, пугаем случайного пользователя
            if rabbit_data["hunger"] > 70:
                await scare_random_user()

async def scare_random_user():
    """Заяц пугает случайного пользователя из-за голода"""
    if not whitelist:
        return
    
    victim_id = random.choice(whitelist)
    try:
        stage, _ = get_evolution_stage(rabbit_data["victims"])
        await bot.send_message(
            victim_id,
            f"🐰💀 {rabbit_data['name']} ({stage}) голоден (голод: {rabbit_data['hunger']})!\n"
            f"Он зловеще смотрит на вас... Покормите его командой /покормить_зайца!"
        )
    except Exception as e:
        logger.error(f"Не удалось напугать пользователя {victim_id}: {e}")

# ============= ЕЖЕДНЕВНАЯ СТАТИСТИКА =============

async def daily_stats_timer():
    """Таймер ежедневной статистики в 20:00 МСК"""
    while True:
        now = datetime.now()
        # Рассчитываем время до 20:00 МСК (UTC+3)
        target = now.replace(hour=17, minute=0, second=0, microsecond=0)  # 20:00 МСК = 17:00 UTC
        if now >= target:
            target += timedelta(days=1)
        
        wait_seconds = (target - now).total_seconds()
        await asyncio.sleep(wait_seconds)
        
        await send_daily_stats()

async def send_daily_stats():
    """Отправка ежедневной статистики всем из whitelist"""
    if not rabbit_data.get("name"):
        return
    
    stage, _ = get_evolution_stage(rabbit_data["victims"])
    stats_text = (
        f"📊 ЕЖЕДНЕВНАЯ СТАТИСТИКА\n\n"
        f"🐰 {rabbit_data['name']} ({stage})\n"
        f"⚖️ Вес: {rabbit_data['weight']:.1f} кг\n"
        f"📏 Размер: {rabbit_data['size']:.1f} м\n"
        f"💀 Жертв: {rabbit_data['victims']}\n"
        f"🍖 Голод: {rabbit_data['hunger']}/100\n"
        f"🏆 Побед в босс-файтах: {rabbit_data['wins']}\n\n"
        f"Топ-3 воина и жертв смотрите в /топ_воинов и /топ_жертв"
    )
    
    for user_id in whitelist:
        try:
            await bot.send_message(user_id, stats_text)
        except Exception as e:
            logger.error(f"Не удалось отправить статистику {user_id}: {e}")

# ============= КОМАНДЫ БОТА =============

@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Команда /start"""
    if not await check_access(message):
        return
    
    await message.answer(
        "🐰 Добро пожаловать в бота «Заяц-людоед»!\n\n"
        "Доступные команды:\n"
        "/создать_зайца <имя> - создать зайца (только создатель)\n"
        "/сожрать @user - съесть пользователя\n"
        "/бросить_вызов @user - вызвать на дуэль\n"
        "/спровоцировать_зайца - начать босс-файт\n"
        "/покормить_зайца - покормить зайца\n"
        "/статус - статус зайца\n"
        "/мой_профиль - ваша статистика\n"
        "/топ_воинов - топ по победам\n"
        "/топ_жертв - топ по съедениям\n"
        "/режим_голода - текущий уровень голода"
    )

@dp.message(Command("создать_зайца"))
async def cmd_create_rabbit(message: Message):
    """Команда /создать_зайца - только для первого из whitelist"""
    if not await check_access(message):
        return
    
    if not is_creator(message.from_user.id):
        await message.answer("❌ Только создатель может создать зайца!")
        return
    
    if rabbit_data.get("name"):
        await message.answer(f"❌ Заяц уже существует: {rabbit_data['name']}")
        return
    
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        await message.answer("❌ Использование: /создать_зайца <имя>")
        return
    
    name = args[1]
    rabbit_data["name"] = name
    rabbit_data["weight"] = 50
    rabbit_data["size"] = 2.0
    rabbit_data["victims"] = 0
    rabbit_data["hunger"] = 0
    rabbit_data["wins"] = 0
    rabbit_data["last_hunger_update"] = datetime.now().isoformat()
    save_rabbit()
    
    await message.answer(
        f"🐰 Заяц-людоед '{name}' создан!\n"
        f"⚖️ Вес: 50 кг\n"
        f"📏 Размер: 2.0 м\n"
        f"💀 Жертв: 0"
    )

@dp.message(Command("сожрать"))
async def cmd_eat(message: Message):
    """Команда /сожрать @user"""
    if not await check_access(message):
        return
    
    if not rabbit_data.get("name"):
        await message.answer("❌ Заяц ещё не создан!")
        return
    
    # Проверяем, есть ли упоминание пользователя
    if not message.reply_to_message and not message.entities:
        await message.answer("❌ Укажите пользователя: /сожрать @username или ответьте на сообщение")
        return
    
    # Получаем ID жертвы
    victim_id = None
    if message.reply_to_message:
        victim_id = message.reply_to_message.from_user.id
    else:
        for entity in message.entities or []:
            if entity.type == "mention" or entity.type == "text_mention":
                if entity.user:
                    victim_id = entity.user.id
                break
    
    if not victim_id:
        await message.answer("❌ Не удалось определить жертву")
        return
    
    # Проверяем, что жертва в whitelist
    if not is_whitelisted(victim_id):
        await message.answer("❌ Можно съедать только пользователей из белого списка!")
        return
    
    # Проверяем иммунитет
    victim_profile = get_user_profile(victim_id)
    if victim_profile.get("immunity_until"):
        immunity_end = datetime.fromisoformat(victim_profile["immunity_until"])
        if datetime.now() < immunity_end and not ignores_immunity(rabbit_data["victims"]):
            await message.answer(f"🛡️ У жертвы активен иммунитет до {immunity_end.strftime('%H:%M %d.%m.%Y')}!")
            return
    
    # Откусываем кусок
    damage = random.randint(3, 15)
    stage, bonus = get_evolution_stage(rabbit_data["victims"])
    damage_with_bonus = int(damage * (1 + bonus))
    
    rabbit_data["weight"] += damage_with_bonus
    rabbit_data["size"] += damage_with_bonus / 10
    rabbit_data["victims"] += 1
    rabbit_data["hunger"] = max(0, rabbit_data["hunger"] - 20)
    
    victim_profile["weight"] -= damage
    victim_profile["eaten_count"] += 1
    
    save_rabbit()
    save_users()
    
    await message.answer(
        f"🐰💀 {rabbit_data['name']} ({stage}) откусил {damage_with_bonus} кг!\n"
        f"⚖️ Новый вес зайца: {rabbit_data['weight']:.1f} кг\n"
        f"📏 Размер: {rabbit_data['size']:.1f} м\n"
        f"💀 Жертв: {rabbit_data['victims']}\n"
        f"🍖 Голод снизился до {rabbit_data['hunger']}"
    )

@dp.message(Command("статус"))
async def cmd_status(message: Message):
    """Команда /статус - показать параметры зайца"""
    if not await check_access(message):
        return
    
    if not rabbit_data.get("name"):
        await message.answer("❌ Заяц ещё не создан!")
        return
    
    stage, bonus = get_evolution_stage(rabbit_data["victims"])
    
    await message.answer(
        f"🐰 {rabbit_data['name']}\n"
        f"🔥 Стадия: {stage} (+{int(bonus*100)}% урона)\n"
        f"⚖️ Вес: {rabbit_data['weight']:.1f} кг\n"
        f"📏 Размер: {rabbit_data['size']:.1f} м\n"
        f"💀 Жертв: {rabbit_data['victims']}\n"
        f"🍖 Голод: {rabbit_data['hunger']}/100\n"
        f"🏆 Побед в босс-файтах: {rabbit_data['wins']}\n"
        f"🎯 Может съесть за раз: {can_eat_multiple(rabbit_data['victims'])} цел(ей)\n"
        f"🛡️ Игнорит иммунитет: {'Да' if ignores_immunity(rabbit_data['victims']) else 'Нет'}"
    )

@dp.message(Command("мой_профиль"))
async def cmd_my_profile(message: Message):
    """Команда /мой_профиль"""
    if not await check_access(message):
        return
    
    profile = get_user_profile(message.from_user.id)
    
    immunity_text = "Нет"
    if profile.get("immunity_until"):
        immunity_end = datetime.fromisoformat(profile["immunity_until"])
        if datetime.now() < immunity_end:
            immunity_text = f"До {immunity_end.strftime('%H:%M %d.%m.%Y')}"
    
    await message.answer(
        f"👤 Ваш профиль\n\n"
        f"⚖️ Вес: {profile['weight']:.1f} кг\n"
        f"💀 Раз съеден: {profile['eaten_count']}\n"
        f"🏆 Побед в дуэлях: {profile['wins']}\n"
        f"💔 Поражений: {profile['losses']}\n"
        f"🛡️ Иммунитет: {immunity_text}"
    )

@dp.message(Command("топ_воинов"))
async def cmd_top_warriors(message: Message):
    """Команда /топ_воинов"""
    if not await check_access(message):
        return
    
    # Сортируем по победам
    sorted_users = sorted(
        users_data.items(),
        key=lambda x: x[1].get("wins", 0),
        reverse=True
    )[:10]
    
    if not sorted_users:
        await message.answer("📊 Пока нет статистики по воинам")
        return
    
    text = "🏆 ТОП-10 ВОИНОВ\n\n"
    for i, (uid, data) in enumerate(sorted_users, 1):
        text += f"{i}. User {uid}: {data['wins']} побед\n"
    
    await message.answer(text)

@dp.message(Command("топ_жертв"))
async def cmd_top_victims(message: Message):
    """Команда /топ_жертв"""
    if not await check_access(message):
        return
    
    # Сортируем по количеству съедений
    sorted_users = sorted(
        users_data.items(),
        key=lambda x: x[1].get("eaten_count", 0),
        reverse=True
    )[:10]
    
    if not sorted_users:
        await message.answer("📊 Пока нет статистики по жертвам")
        return
    
    text = "💀 ТОП-10 ЖЕРТВ\n\n"
    for i, (uid, data) in enumerate(sorted_users, 1):
        text += f"{i}. User {uid}: {data['eaten_count']} раз съеден\n"
    
    await message.answer(text)

@dp.message(Command("режим_голода"))
async def cmd_hunger_mode(message: Message):
    """Команда /режим_голода"""
    if not await check_access(message):
        return
    
    if not rabbit_data.get("name"):
        await message.answer("❌ Заяц ещё не создан!")
        return
    
    hunger = rabbit_data["hunger"]
    if hunger < 30:
        status = "🟢 Сытый"
    elif hunger < 70:
        status = "🟡 Голодный"
    else:
        status = "🔴 ОЧЕНЬ ГОЛОДНЫЙ!"
    
    await message.answer(
        f"🍖 Режим голода зайца {rabbit_data['name']}\n\n"
        f"{status}\n"
        f"Голод: {hunger}/100\n\n"
        f"Используйте /покормить_зайца чтобы снизить голод"
    )

@dp.message(Command("покормить_зайца"))
async def cmd_feed_rabbit(message: Message):
    """Команда /покормить_зайца"""
    if not await check_access(message):
        return
    
    if not rabbit_data.get("name"):
        await message.answer("❌ Заяц ещё не создан!")
        return
    
    rabbit_data["hunger"] = max(0, rabbit_data["hunger"] - 10)
    save_rabbit()
    
    await message.answer(
        f"🍖 Вы покормили {rabbit_data['name']}!\n"
        f"Голод снизился до {rabbit_data['hunger']}/100"
    )

@dp.message(Command("бросить_вызов"))
async def cmd_challenge(message: Message):
    """Команда /бросить_вызов @user"""
    if not await check_access(message):
        return
    
    await message.answer(
        "⚔️ Система дуэлей в разработке.\n"
        "Базовая механика: /атака, /защита, /спецудар, /лечиться\n"
        "50 HP у каждого, победитель получает +1 победу и половину кг проигравшего"
    )

@dp.message(Command("спровоцировать_зайца"))
async def cmd_boss_fight(message: Message):
    """Команда /спровоцировать_зайца - босс-файт"""
    if not await check_access(message):
        return
    
    if not rabbit_data.get("name"):
        await message.answer("❌ Заяц ещё не создан!")
        return
    
    global boss_fight
    if boss_fight and boss_fight.get("active"):
        await message.answer("⚔️ Босс-файт уже идёт!")
        return
    
    # Создаём босс-файт
    rabbit_hp = 200 + 10 * rabbit_data["victims"]
    hunter_hp = 100
    
    boss_fight = {
        "active": True,
        "rabbit_hp": rabbit_hp,
        "hunter_hp": hunter_hp,
        "hunter_id": message.from_user.id,
        "turn": "hunter"
    }
    
    await message.answer(
        f"⚔️ БОСС-ФАЙТ НАЧАЛСЯ!\n\n"
        f"🐰 {rabbit_data['name']}: {rabbit_hp} HP\n"
        f"🗡️ Охотник: {hunter_hp} HP\n\n"
        f"Используйте команды:\n"
        f"/атака - атаковать\n"
        f"/защита - защититься\n"
        f"/спецудар - мощный удар (1 раз за бой)\n"
        f"/лечиться - восстановить HP"
    )

@dp.message(Command("атака"))
async def cmd_attack(message: Message):
    """Команда /атака в босс-файте"""
    global boss_fight
    
    if not boss_fight or not boss_fight.get("active"):
        await message.answer("❌ Сейчас нет активного боя")
        return
    
    if boss_fight["hunter_id"] != message.from_user.id:
        await message.answer("❌ Вы не участвуете в этом бою")
        return
    
    # Атака охотника
    damage = random.randint(15, 25)
    boss_fight["rabbit_hp"] -= damage
    
    result_text = f"⚔️ Вы нанесли {damage} урона!\n"
    
    if boss_fight["rabbit_hp"] <= 0:
        # Победа охотника
        rabbit_data["weight"] = max(30, rabbit_data["weight"] - 20)
        save_rabbit()
        
        # Даём иммунитет всем на 24 часа
        immunity_end = (datetime.now() + timedelta(hours=24)).isoformat()
        for uid in users_data:
            users_data[uid]["immunity_until"] = immunity_end
        save_users()
        
        boss_fight = None
        
        await message.answer(
            f"{result_text}\n"
            f"🏆 ПОБЕДА! {rabbit_data['name']} повержен!\n"
            f"Заяц потерял 20 кг. Все получили иммунитет на 24 часа!"
        )
        return
    
    # Контратака зайца
    rabbit_damage = random.randint(10, 20)
    stage, bonus = get_evolution_stage(rabbit_data["victims"])
    rabbit_damage = int(rabbit_damage * (1 + bonus))
    boss_fight["hunter_hp"] -= rabbit_damage
    
    result_text += f"🐰 {rabbit_data['name']} контратаковал на {rabbit_damage}!\n"
    
    if boss_fight["hunter_hp"] <= 0:
        # Победа зайца
        damage = random.randint(3, 15)
        rabbit_data["weight"] += damage
        rabbit_data["size"] += damage / 10
        rabbit_data["wins"] += 1
        save_rabbit()
        
        profile = get_user_profile(message.from_user.id)
        profile["weight"] -= damage
        profile["losses"] += 1
        save_users()
        
        boss_fight = None
        
        await message.answer(
            f"{result_text}\n"
            f"💀 ПОРАЖЕНИЕ! {rabbit_data['name']} победил!\n"
            f"Заяц откусил {damage} кг. Вы потеряли {damage} кг."
        )
        return
    
    await message.answer(
        f"{result_text}\n"
        f"🐰 {rabbit_data['name']}: {boss_fight['rabbit_hp']} HP\n"
        f"🗡️ Охотник: {boss_fight['hunter_hp']} HP"
    )

# ============= ЗАПУСК БОТА =============

async def on_startup():
    """Действия при запуске бота"""
    logger.info("Бот запускается...")
    
    # Загружаем данные
    load_whitelist()
    load_rabbit()
    load_users()
    
    # Запускаем таймеры
    asyncio.create_task(hunger_timer())
    asyncio.create_task(daily_stats_timer())
    
    logger.info("Бот запущен успешно!")

async def main():
    """Главная функция"""
    await on_startup()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
