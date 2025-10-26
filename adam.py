import asyncio
import sqlite3
import logging
import os
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext

from aiogram.fsm.state import State, StatesGroup

# Настройка логирования
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Токен бота
BOT_TOKEN = "8358425731:AAGTZ8ry1LbCefsiIv-1p-FC4hVKiymdJTw"

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Глобальная переменная для блокировки админки
ADMIN_BLOCKED = False
SECRET_PASSWORD = "pik123"  # Секретный пароль для разблокировки

# Список участников для автоматического добавления
MEMBERS_LIST = [
    "Симончик Константин Сергеевич",
    "Белоус Павел Владимирович",
    "Романчик Юрий Иосифович",
    "Романчик Павел Юрьевич",
    "Макуть Павел Андреевич",
    "Кушнеревич Давид Александрович",
    "Макуть Юрий",
    "Демиденко Александр Васильевич",
    "Янушкевич Наталья Ивановна",
    "Галушкин Егор Геннадьевич",
    "Лобан Дмитрий Романович",
    "Литвинко Матвей Сергеевич",
    "Сидорук Виктор Евеньевич",
    "Исаченко Семён Константинович",
    "Качко Валерий Иванович",
    "Дрозд Сергей Владимирович",
    "Свириидова Диана Дмитриевна",
    "Смоленчук Марина Петровна",
    "Попитич Валерий",
    "Щербук Владимир Геннадьевич",
    "Качко Раиса Сергеевна",
    "Лукашевич Антон Сергеевич",
    "Билинская Анна Сергеевна",
    "Козел Анна Викторовна",
    "Корень Илья Юрьевич",
    "Шеляг Вероника Викторовна",
    "Шеляг Максим Александрович",
    "Войтулевич Анастасия Андреевна",
    "Федоренко Жан Владимирович",
    "Романчик Наталья Иосифовна",
    "Литвинко Анна Владимировна",
    "Жишко Артур",
    "Клопот Владислав Тимофеевич",
    "Осовец Арсений Олегович",
    "Игнатьева Эрика Сергеевна",
    "Жигман Тимофей Александрович",
    "Ошуркевич Анастасия Александровна",
    "Ошуркевич Анна Александровна",
    "Данилюк Яна Валерьевна",
    "Гладыщук Юлия Александровна",
    "Куделько Константин Николевич",
    "Исаченко Семён Константинович",
    "Лукша Дмитрий Павлович",
    "Кречик Роман Сергеевич",
    "Гимик Есфирь Валерьевна",
    "Пинкевич Ян Петрович",
    "Пинкевич Ирина Викторовна",
    "Форостяный Иван Юрьевич",
    "Величко Милана Евгеньевна",
    "Момот Дмитрий Иванович",
    "Войтулевич Агата Андреевна",
    "Денищик Никита Юрьевич",
    "Кожевников Владимир Алексеевич",
    "Гимик Даниил Валерьевич",
    "Бахмач Владимир Александрович",
    "Чилик Елена Терентьевна",
    "Мельникова Полина Константиновна",
    "Сенаторов Андрей Михайлович",
    "Сенаторова Вера Владимировна",
    "Сенаторова Марианна Андреевна",
    "Савчук Татьяна Николаевна",
    "Денищик Юрий Ростиславович",
    "Мякшило Николай Николаевич"
]


# Состояния FSM
class AdminStates(StatesGroup):
    waiting_for_admin_password = State()
    waiting_for_member_id = State()
    waiting_for_points = State()
    waiting_for_reason = State()
    waiting_for_new_member_name = State()
    waiting_for_delete_confirmation = State()
    waiting_for_specific_member_id = State()
    waiting_for_search_name = State()
    waiting_for_new_password = State()
    waiting_for_unlock_password = State()
    waiting_for_points_all = State()
    waiting_for_reason_all = State()


class DeputyAdminStates(StatesGroup):
    waiting_for_deputy_password = State()
    waiting_for_member_id = State()
    waiting_for_points = State()
    waiting_for_reason = State()


class UserStates(StatesGroup):
    waiting_for_member_id = State()
    waiting_for_pin_code = State()


# База данных
class Database:
    def __init__(self):
        self.db_path = 'loyalty (4).db'
        self._recreate_database_if_corrupted()
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.create_tables()
        self.initialize_members()

    def _recreate_database_if_corrupted(self):
        """Проверяет и воссоздает базу данных если она повреждена"""
        if os.path.exists(self.db_path):
            try:
                # Пробуем подключиться к существующей базе
                test_conn = sqlite3.connect(self.db_path)
                test_cursor = test_conn.cursor()
                test_cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
                test_conn.close()
            except sqlite3.DatabaseError:
                # Если база повреждена, создаем новую
                logger.warning("Обнаружена поврежденная база данных. Создаем новую...")
                backup_path = f"{self.db_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                try:
                    os.rename(self.db_path, backup_path)
                    logger.info(f"Старая база данных сохранена как: {backup_path}")
                except Exception as e:
                    logger.error(f"Не удалось создать backup: {e}")

    def create_tables(self):
        cursor = self.conn.cursor()

        # Создаем таблицы по одной с обработкой ошибок
        tables_sql = [
            '''CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                balance INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )''',
            '''CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id TEXT NOT NULL,
                points INTEGER NOT NULL,
                reason TEXT NOT NULL,
                admin_id TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )''',
            '''CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                is_active BOOLEAN DEFAULT 1,
                role TEXT DEFAULT 'admin'
            )''',
            '''CREATE TABLE IF NOT EXISTS member_pins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id TEXT UNIQUE NOT NULL,
                pin_code TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )'''
        ]

        for sql in tables_sql:
            try:
                cursor.execute(sql)
            except Exception as e:
                logger.error(f"Ошибка создания таблицы: {e}")
                # Пробуем восстановить базу
                self.conn.close()
                self._recreate_database_if_corrupted()
                self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
                cursor = self.conn.cursor()
                cursor.execute(sql)

        # Проверяем и добавляем недостающие колонки
        self._add_missing_columns()

        # Создаем администраторов если их нет
        self._initialize_admins()

        self.conn.commit()

    def _add_missing_columns(self):
        """Добавляет недостающие колонки в таблицы"""
        cursor = self.conn.cursor()

        # Проверяем таблицу admins
        cursor.execute("PRAGMA table_info(admins)")
        columns = [column[1] for column in cursor.fetchall()]

        if 'role' not in columns:
            try:
                cursor.execute('ALTER TABLE admins ADD COLUMN role TEXT DEFAULT "admin"')
                logger.info("Добавлена колонка role в таблицу admins")
            except Exception as e:
                logger.error(f"Ошибка добавления колонки role: {e}")

        if 'is_active' not in columns:
            try:
                cursor.execute('ALTER TABLE admins ADD COLUMN is_active BOOLEAN DEFAULT 1')
                logger.info("Добавлена колонка is_active в таблицу admins")
            except Exception as e:
                logger.error(f"Ошибка добавления колонки is_active: {e}")

    def _initialize_admins(self):
        """Инициализирует администраторов"""
        cursor = self.conn.cursor()

        # Администратор
        cursor.execute('SELECT * FROM admins WHERE username = "admin"')
        if not cursor.fetchone():
            try:
                cursor.execute('INSERT INTO admins (username, password, is_active, role) VALUES (?, ?, ?, ?)',
                               ('admin', 'admin123', 1, 'admin'))
                logger.info("Создан администратор: admin")
            except Exception as e:
                logger.error(f"Ошибка создания администратора: {e}")

        # Зам-администратор
        cursor.execute('SELECT * FROM admins WHERE username = "zam"')
        if not cursor.fetchone():
            try:
                cursor.execute('INSERT INTO admins (username, password, is_active, role) VALUES (?, ?, ?, ?)',
                               ('zam', '02', 1, 'deputy'))
                logger.info("Создан зам-администратор: zam")
            except Exception as e:
                logger.error(f"Ошибка создания зам-администратора: {e}")

    def initialize_members(self):
        """Инициализация списка участников при первом запуске"""
        cursor = self.conn.cursor()

        # Проверяем, есть ли уже участники
        cursor.execute('SELECT COUNT(*) FROM members')
        count = cursor.fetchone()[0]

        if count == 0:
            logger.info("Добавление участников из списка...")
            for i, name in enumerate(MEMBERS_LIST, 1):
                member_id = f"{i:03d}"
                try:
                    cursor.execute('INSERT INTO members (member_id, name) VALUES (?, ?)', (member_id, name))
                    logger.info(f"Добавлен участник: {name} (ID: {member_id})")
                except sqlite3.IntegrityError:
                    logger.warning(f"Участник с ID {member_id} уже существует")

            self.conn.commit()
            logger.info(f"Добавлено {len(MEMBERS_LIST)} участников")

    def create_member(self, member_id, name):
        cursor = self.conn.cursor()
        try:
            cursor.execute('INSERT INTO members (member_id, name) VALUES (?, ?)', (member_id, name))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_member(self, member_id):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM members WHERE member_id = ?', (member_id,))
        return cursor.fetchone()

    def get_all_members(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM members 
            ORDER BY CAST(member_id AS INTEGER), member_id
        ''')
        return cursor.fetchall()

    def add_transaction(self, member_id, points, reason, admin_id):
        cursor = self.conn.cursor()
        cursor.execute('UPDATE members SET balance = balance + ? WHERE member_id = ?', (points, member_id))
        cursor.execute('INSERT INTO transactions (member_id, points, reason, admin_id) VALUES (?, ?, ?, ?)',
                       (member_id, points, reason, admin_id))
        self.conn.commit()

    def add_points_to_all_members(self, points, reason, admin_id):
        cursor = self.conn.cursor()
        try:
            # Получаем всех участников
            cursor.execute('SELECT member_id FROM members')
            members = cursor.fetchall()

            # Начисляем баллы каждому участнику
            for member in members:
                member_id = member[0]
                cursor.execute('UPDATE members SET balance = balance + ? WHERE member_id = ?', (points, member_id))
                cursor.execute('INSERT INTO transactions (member_id, points, reason, admin_id) VALUES (?, ?, ?, ?)',
                               (member_id, points, reason, admin_id))

            self.conn.commit()
            return len(members)
        except Exception as e:
            logger.error(f"Ошибка при начислении баллов всем участникам: {e}")
            self.conn.rollback()
            return 0

    def get_transactions(self, member_id, limit=10):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM transactions WHERE member_id = ? ORDER BY created_at DESC LIMIT ?',
                       (member_id, limit))
        return cursor.fetchall()

    def check_admin(self, username, password):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM admins WHERE username = ? AND password = ? AND is_active = 1',
                       (username, password))
        return cursor.fetchone() is not None

    def get_admin_role(self, username):
        cursor = self.conn.cursor()
        cursor.execute('SELECT role FROM admins WHERE username = ?', (username,))
        result = cursor.fetchone()
        return result[0] if result else None

    def get_next_member_id(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT member_id FROM members 
            ORDER BY CAST(member_id AS INTEGER) DESC, member_id DESC 
            LIMIT 1
        ''')
        result = cursor.fetchone()

        if result:
            last_id = result[0]
            try:
                last_number = int(last_id)
                return f"{last_number + 1:03d}"
            except ValueError:
                cursor.execute('''
                    SELECT member_id FROM members 
                    WHERE member_id GLOB '[0-9]*'
                    ORDER BY CAST(member_id AS INTEGER) DESC 
                    LIMIT 1
                ''')
                numeric_result = cursor.fetchone()
                if numeric_result:
                    last_number = int(numeric_result[0])
                    return f"{last_number + 1:03d}"
                else:
                    return "001"
        else:
            return "001"

    def delete_member(self, member_id):
        cursor = self.conn.cursor()
        try:
            cursor.execute('DELETE FROM members WHERE member_id = ?', (member_id,))
            cursor.execute('DELETE FROM transactions WHERE member_id = ?', (member_id,))
            cursor.execute('DELETE FROM member_pins WHERE member_id = ?', (member_id,))
            self.conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"Ошибка удаления участника: {e}")
            return False

    def delete_all_members(self):
        cursor = self.conn.cursor()
        try:
            cursor.execute('DELETE FROM members')
            cursor.execute('DELETE FROM transactions')
            cursor.execute('DELETE FROM member_pins')
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f"Ошибка удаления всех участников: {e}")
            return False

    def get_members_count(self):
        cursor = self.conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM members')
        return cursor.fetchone()[0]

    def search_members_by_name(self, name_query):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM members 
            WHERE name LIKE ? 
            ORDER BY CAST(member_id AS INTEGER), member_id
        ''', (f'%{name_query}%',))
        return cursor.fetchall()

    def get_member_by_sequential_number(self, sequential_number):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM members 
            ORDER BY CAST(member_id AS INTEGER), member_id 
            LIMIT 1 OFFSET ?
        ''', (sequential_number - 1,))
        return cursor.fetchone()

    def change_admin_password(self, new_password, username="admin"):
        cursor = self.conn.cursor()
        try:
            cursor.execute('UPDATE admins SET password = ? WHERE username = ?', (new_password, username))
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f"Ошибка смены пароля: {e}")
            return False

    def block_admin(self):
        cursor = self.conn.cursor()
        try:
            cursor.execute('UPDATE admins SET is_active = 0 WHERE username = "admin"')
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f"Ошибка блокировки админа: {e}")
            return False

    def unblock_admin(self):
        cursor = self.conn.cursor()
        try:
            cursor.execute('UPDATE admins SET is_active = 1 WHERE username = "admin"')
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f"Ошибка разблокировки админа: {e}")
            return False

    def is_admin_active(self):
        cursor = self.conn.cursor()
        try:
            cursor.execute('SELECT is_active FROM admins WHERE username = "admin"')
            result = cursor.fetchone()
            return result[0] if result else True
        except sqlite3.OperationalError:
            return True

    def set_member_pin(self, member_id, pin_code):
        cursor = self.conn.cursor()
        try:
            cursor.execute('DELETE FROM member_pins WHERE member_id = ?', (member_id,))
            cursor.execute('INSERT INTO member_pins (member_id, pin_code) VALUES (?, ?)', (member_id, pin_code))
            self.conn.commit()
            return True
        except Exception as e:
            logger.error(f"Ошибка установки PIN: {e}")
            return False

    def check_member_pin(self, member_id, pin_code):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM member_pins WHERE member_id = ? AND pin_code = ?', (member_id, pin_code))
        return cursor.fetchone() is not None

    def member_has_pin(self, member_id):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM member_pins WHERE member_id = ?', (member_id,))
        return cursor.fetchone() is not None

    def get_all_pins(self):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT mp.member_id, m.name, mp.pin_code, mp.created_at 
            FROM member_pins mp
            JOIN members m ON mp.member_id = m.member_id
            ORDER BY mp.created_at DESC
        ''')
        return cursor.fetchall()


# Инициализация базы данных с обработкой ошибок
try:
    db = Database()
    logger.info("База данных успешно инициализирована")
except Exception as e:
    logger.error(f"Критическая ошибка инициализации базы данных: {e}")
    # Создаем новую базу данных принудительно
    if os.path.exists('libiconv.dll.db'):
        os.remove('libiconv.dll.db')
    db = Database()



# Клавиатуры
def get_main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="👤 Мой баланс"), KeyboardButton(text="📊 История операций")]
        ],
        resize_keyboard=True
    )


def get_admin_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Начислить BTC"), KeyboardButton(text="➖ Списать BTC")],
            [KeyboardButton(text="👥 Все участники"), KeyboardButton(text="➕ Добавить участника")],
            [KeyboardButton(text="🗑️ Удалить участников"), KeyboardButton(text="📊 Статистика")],
            [KeyboardButton(text="🔍 Найти участника"), KeyboardButton(text="📋 Посмотреть PIN-коды")],
            [KeyboardButton(text="💰 Начислить всем BTC"), KeyboardButton(text="⚙️ Настройки админки")],
            [KeyboardButton(text="⬅️ Выйти из админки")]
        ],
        resize_keyboard=True
    )


def get_deputy_admin_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="➕ Начислить BTC"), KeyboardButton(text="➖ Списать BTC")],
            [KeyboardButton(text="⬅️ Выйти из панели зам-админа")]
        ],
        resize_keyboard=True
    )


def get_points_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="10"), KeyboardButton(text="20"), KeyboardButton(text="30")],
            [KeyboardButton(text="50"), KeyboardButton(text="100"), KeyboardButton(text="200")],
            [KeyboardButton(text="⌨️ Другое количество"), KeyboardButton(text="⬅️ Отмена")]
        ],
        resize_keyboard=True
    )


def get_cancel_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="⬅️ Отмена")]],
        resize_keyboard=True
    )


def get_back_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="⬅️ Назад")]],
        resize_keyboard=True
    )


def get_delete_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="❌ Удалить конкретного участника")],
            [KeyboardButton(text="🗑️ Удалить ВСЕХ участников")],
            [KeyboardButton(text="⬅️ Назад в админку")]
        ],
        resize_keyboard=True
    )


def get_confirmation_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="✅ ДА, удалить всех"), KeyboardButton(text="❌ НЕТ, отменить")]
        ],
        resize_keyboard=True
    )


def get_search_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔍 Поиск по ID"), KeyboardButton(text="👤 Поиск по имени")],
            [KeyboardButton(text="⬅️ Назад в админку")]
        ],
        resize_keyboard=True
    )


def get_admin_settings_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔐 Сменить пароль"), KeyboardButton(text="🚫 Заблокировать админку")],
            [KeyboardButton(text="✅ Разблокировать админку"), KeyboardButton(text="⬅️ Назад в админку")]
        ],
        resize_keyboard=True
    )


# Основные обработчики
@dp.message(Command("start"))
async def cmd_start(message: types.Message, state: FSMContext):
    user_full_name = message.from_user.full_name  # Получаем полное имя пользователя

    await message.answer(
        f"👋 Добро пожаловать в систему лояльности, {user_full_name}!\n\n"
        "📖 Для доступа к системе необходимо ввести ваш ID участника\n\n"
        "📝 Введите ваш ID участника (3 цифры):",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(UserStates.waiting_for_member_id)
    await state.update_data(action="check_pin", full_name=user_full_name)


@dp.message(UserStates.waiting_for_member_id)
async def process_member_id_for_pin(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Отмена":
        await message.answer("Операция отменена.", reply_markup=get_main_keyboard())
        await state.clear()
        return

    member_id = message.text.strip()

    if not member_id.isdigit() or len(member_id) != 3:
        await message.answer(
            "❌ Неверный формат ID. ID должен состоять из 3 цифр.\n\n"
            "Примеры правильных ID:\n"
            "• 001\n• 023\n• 156\n\n"
            "📝 Введите ваш ID участника (3 цифры):",
            reply_markup=get_cancel_keyboard()
        )
        return

    member = db.get_member(member_id)

    if not member:
        await message.answer(
            f"❌ Участник с ID '{member_id}' не найден.\n"
            "Проверьте правильность ID и попробуйте снова.\n\n"
            "📝 Введите ваш ID участника (3 цифры):",
            reply_markup=get_cancel_keyboard()
        )
        return

    data = await state.get_data()
    action = data.get('action', '')

    if action == "setup_pin":
        await state.update_data(member_id=member_id, member_name=member[2])

        await message.answer(
            f"✅ Участник найден!\n\n"
            f"👤 ФИО: {member[2]}\n"
            f"🔢 ID: {member_id}\n\n"
            f"❗️ Теперь придумайте пароль для вашего ID\n"
            f"Пароль может содержать любые символы\n\n"
            f"📝 Введите ваш пароль:",
            reply_markup=get_cancel_keyboard()
        )
        await state.set_state(UserStates.waiting_for_pin_code)
    else:
        await state.update_data(member_id=member_id, member_data=member)

        if not db.member_has_pin(member_id):
            await state.update_data(member_name=member[2])
            await message.answer(
                f"🔐 Для участника {member[2]} (ID: {member_id}) пароль не установлен\n\n"
                f"❗️ Придумайте пароль для вашего ID\n"
                f"Пароль может содержать любые символы\n\n"
                f"📝 Введите ваш пароль:",
                reply_markup=get_cancel_keyboard()
            )
            await state.set_state(UserStates.waiting_for_pin_code)
            await state.update_data(action="setup_pin")
            return

        await message.answer(
            f"✅ Участник найден!\n\n"
            f"👤 ФИО: {member[2]}\n"
            f"🔢 ID: {member_id}\n\n"
            f"🔒 Введите ваш пароль для доступа к данным:",
            reply_markup=get_cancel_keyboard()
        )
        await state.set_state(UserStates.waiting_for_pin_code)


@dp.message(UserStates.waiting_for_pin_code)
async def process_pin_code(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Отмена":
        await message.answer("❌ Операция отменена.", reply_markup=get_main_keyboard())
        await state.clear()
        return

    pin_code = message.text.strip()
    data = await state.get_data()
    member_id = data.get('member_id')
    member = data.get('member_data')
    action = data.get('action', '')
    member_name = data.get('member_name')

    if action == "setup_pin":
        if len(pin_code) < 1:
            await message.answer(
                "❌ Пароль не может быть пустым!\n\n"
                "📝 Введите ваш пароль:",
                reply_markup=get_cancel_keyboard()
            )
            return

        if db.set_member_pin(member_id, pin_code):
            logger.info(f"Установлен пароль для участника {member_id}: {pin_code}")

            await message.answer(
                f"✅ Пароль успешно установлен!\n\n"
                f"👤 Ваше ФИО: {member_name}\n"
                f"🔢 Ваш ID: {member_id}\n"
                f"🔒 Ваш пароль: {pin_code}\n\n"
                f"⚠️ ВНИМАНИЕ!\n"
                f"• Перепроверьте ваш ID на бейдже\n"
                f"• Запомните ваш пароль\n"
                f"• Без пароля вы не сможете получить доступ к вашим данным\n\n"
                f"Теперь вы можете просматривать ваш баланс и историю операций.",
                reply_markup=get_main_keyboard()
            )
        else:
            await message.answer(
                "❌ Ошибка при установке пароля. Попробуйте снова.",
                reply_markup=get_main_keyboard()
            )
    else:
        if not db.check_member_pin(member_id, pin_code):
            await message.answer("❌ Неверный пароль. Попробуйте снова.")
            return

        if action == "balance":
            balance = member[3]
            await message.answer(
                f"💰 Ваш текущий баланс: {balance} BTC\n\n"
                f"👤 ФИО: {member[2]}\n"
                f"🔢 ID: {member_id}",
                reply_markup=get_main_keyboard()
            )

        elif action == "history":
            transactions = db.get_transactions(member_id)
            if not transactions:
                await message.answer(
                    f"📊 История операций пуста\n\n"
                    f"👤 ФИО: {member[2]}\n"
                    f"🔢 ID: {member_id}",
                    reply_markup=get_main_keyboard()
                )
            else:
                history_text = f"📊 История операций для {member[2]} (ID: {member_id}):\n\n"
                for trans in transactions:
                    date = datetime.strptime(trans[5], '%Y-%m-%d %H:%M:%S').strftime('%d.%m.%Y %H:%M')
                    sign = "+" if trans[2] > 0 else ""
                    operation_type = "🟢 Начисление" if trans[2] > 0 else "🔴 Списание"
                    history_text += f"{operation_type}\n"
                    history_text += f"💰 BTC: {sign}{trans[2]}\n"
                    history_text += f"📝 Причина: {trans[3]}\n\n"

                history_text += f"💳 Текущий баланс: {member[3]} BTC"
                await message.answer(history_text, reply_markup=get_main_keyboard())
        else:
            await message.answer(
                f"✅ Успешный вход!\n\n"
                f"👤 ФИО: {member[2]}\n"
                f"🔢 ID: {member_id}\n"
                f"💰 Баланс: {member[3]} BTC\n\n"
                f"Теперь вы можете просматривать ваш баланс и историю операций.",
                reply_markup=get_main_keyboard()
            )

    await state.clear()


# Секретная команда /pik
@dp.message(Command("pik"))
async def cmd_pik(message: types.Message, state: FSMContext):
    await message.answer("🔐 Введите секретный пароль для доступа к системным функциям:")
    await state.set_state(AdminStates.waiting_for_unlock_password)


@dp.message(AdminStates.waiting_for_unlock_password)
async def process_unlock_password(message: types.Message, state: FSMContext):
    if message.text == SECRET_PASSWORD:
        global ADMIN_BLOCKED
        ADMIN_BLOCKED = False
        db.unblock_admin()

        await message.answer(
            "✔️ Доступ к системным функциям разрешен!\n\n"
            "Админка разблокирована. Выберите действие:",
            reply_markup=get_admin_settings_keyboard()
        )
        await state.clear()
    else:
        await message.answer("❌ Неверный секретный пароль!")
        await state.clear()


# Обработчики для администратора
@dp.message(F.text == "🔐 Панель администратора")
async def cmd_admin(message: types.Message, state: FSMContext):
    global ADMIN_BLOCKED

    if ADMIN_BLOCKED:
        await message.answer("❌ Админка заблокирована. Используйте команду /pik для разблокировки.")
        return

    if not db.is_admin_active():
        await message.answer("❌ Админка заблокирована. Используйте команду /pik для разблокировки.")
        return

    await message.answer("🔐 Введите пароль администратора:")
    await state.set_state(AdminStates.waiting_for_admin_password)


@dp.message(Command("admin"))
async def cmd_admin_command(message: types.Message, state: FSMContext):
    global ADMIN_BLOCKED

    if ADMIN_BLOCKED:
        await message.answer("❌ Админка заблокирована. Используйте команду /pik для разблокировки.")
        return

    if not db.is_admin_active():
        await message.answer("❌ Админка заблокирована. Используйте команду /pik для разблокировки.")
        return

    await message.answer("🔐 Введите пароль администратора:")
    await state.set_state(AdminStates.waiting_for_admin_password)


@dp.message(AdminStates.waiting_for_admin_password)
async def process_admin_password(message: types.Message, state: FSMContext):
    if db.check_admin("admin", message.text):
        await message.answer("✅ Успешный вход в панель администратора!",
                             reply_markup=get_admin_keyboard())
        await state.clear()
    else:
        await message.answer("❌ Неверный пароль. Попробуйте снова.")


# Обработчики для зам-администратора
@dp.message(F.text == "👨‍💼 Панель зам-админа")
async def cmd_deputy_admin(message: types.Message, state: FSMContext):
    await message.answer("👨‍💼 Введите пароль зам-администратора:")
    await state.set_state(DeputyAdminStates.waiting_for_deputy_password)


@dp.message(Command("zam"))
async def cmd_zam_command(message: types.Message, state: FSMContext):
    await message.answer("👨‍💼 Введите пароль зам-администратора:")
    await state.set_state(DeputyAdminStates.waiting_for_deputy_password)


@dp.message(DeputyAdminStates.waiting_for_deputy_password)
async def process_deputy_password(message: types.Message, state: FSMContext):
    if db.check_admin("zam", message.text):
        await message.answer("✅ Успешный вход в панель зам-администратора!",
                             reply_markup=get_deputy_admin_keyboard())
        await state.clear()
    else:
        await message.answer("❌ Неверный пароль. Попробуйте снова.")


# Обработчики для участников с проверкой пароля
@dp.message(F.text == "👤 Мой баланс")
async def show_balance(message: types.Message, state: FSMContext):
    await message.answer(
        "🔒 Для доступа к вашему балансу требуется аутентификация\n\n"
        "Введите ваш ID участника (3 цифры):",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(UserStates.waiting_for_member_id)
    await state.update_data(action="balance")


@dp.message(F.text == "📊 История операций")
async def show_history(message: types.Message, state: FSMContext):
    await message.answer(
        "🔒 Для доступа к истории операций требуется аутентификация\n\n"
        "Введите ваш ID участника (3 цифры):",
        reply_markup=get_cancel_keyboard()
    )
    await state.set_state(UserStates.waiting_for_member_id)
    await state.update_data(action="history")


# Общие обработчики для начисления/списания BTC
@dp.message(F.text == "➖ Списать BTC")
async def start_remove_points(message: types.Message, state: FSMContext):
    await message.answer(
        "💸 Режим списания BTC\n\n"
        "Введите ID участника (3 цифры):",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(DeputyAdminStates.waiting_for_member_id)
    await state.update_data(action="remove", source_keyboard="deputy")


@dp.message(F.text == "➕ Начислить BTC")
async def start_add_points(message: types.Message, state: FSMContext):
    await message.answer(
        "💰 Режим начисления BTC\n\n"
        "Введите ID участника (3 цифры):",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(DeputyAdminStates.waiting_for_member_id)
    await state.update_data(action="add", source_keyboard="deputy")


# Обработка ввода ID участника зам-администратором
@dp.message(DeputyAdminStates.waiting_for_member_id)
async def process_deputy_member_id(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Назад":
        await message.answer("Операция отменена.", reply_markup=get_deputy_admin_keyboard())
        await state.clear()
        return

    member_id = message.text.strip()

    if not member_id.isdigit() or len(member_id) != 3:
        await message.answer(
            "❌ Неверный формат ID. ID должен состоять из 3 цифр.\n\n"
            "Примеры правильных ID:\n"
            "• 001\n• 023\n• 156\n• 999\n\n"
            "Введите ID участника:",
            reply_markup=get_back_keyboard()
        )
        return

    member = db.get_member(member_id)

    if not member:
        await message.answer(
            f"❌ Участник с ID '{member_id}' не найден.\n"
            "Проверьте правильность ID и попробуйте снова.",
            reply_markup=get_back_keyboard()
        )
        return

    data = await state.get_data()
    await state.update_data(
        member_id=member_id,
        member_name=member[2],
        current_balance=member[3]
    )

    action_type = "списания" if data.get('action') == 'remove' else "начисления"

    await message.answer(
        f"✅ Участник найден!\n\n"
        f"👤 ФИО: {member[2]}\n"
        f"🔢 ID: {member_id}\n"
        f"💰 Текущий баланс: {member[3]} BTC\n"
        f"🔒 Пароль установлен: {'✅ Да' if db.member_has_pin(member_id) else '❌ Нет'}\n\n"
        f"Выберите количество BTC для {action_type}:",
        reply_markup=get_points_keyboard()
    )

    await state.set_state(DeputyAdminStates.waiting_for_points)


# Обработка выбора количества баллов зам-администратором
@dp.message(DeputyAdminStates.waiting_for_points)
async def process_deputy_points_input(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Отмена":
        await message.answer("Операция отменена.", reply_markup=get_deputy_admin_keyboard())
        await state.clear()
        return

    if message.text == "⌨️ Другое количество":
        await message.answer("Введите количество BTC:", reply_markup=get_cancel_keyboard())
        return

    try:
        points = int(message.text)
        if points <= 0:
            await message.answer("❌ Введите положительное число.", reply_markup=get_points_keyboard())
            return

        data = await state.get_data()

        if data.get('action') == 'remove' and points > data.get('current_balance', 0):
            await message.answer(
                f"❌ Недостаточно BTC для списания.\n"
                f"Текущий баланс: {data.get('current_balance')} BTC",
                reply_markup=get_points_keyboard()
            )
            return

        actual_points = -points if data.get('action') == 'remove' else points
        await state.update_data(points=actual_points, absolute_points=points)

        action_word = "списания" if data.get('action') == 'remove' else "начисления"
        await message.answer(
            f"📝 Введите причину {action_word} {points} BTC:",
            reply_markup=get_cancel_keyboard()
        )
        await state.set_state(DeputyAdminStates.waiting_for_reason)

    except ValueError:
        await message.answer("❌ Введите число.", reply_markup=get_points_keyboard())


@dp.message(DeputyAdminStates.waiting_for_reason)
async def process_deputy_reason_input(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Отмена":
        await message.answer("Операция отменена.", reply_markup=get_deputy_admin_keyboard())
        await state.clear()
        return

    data = await state.get_data()

    db.add_transaction(
        member_id=data['member_id'],
        points=data['points'],
        reason=message.text,
        admin_id=str(message.from_user.id)
    )

    member = db.get_member(data['member_id'])
    new_balance = member[3]

    action_type = "списано" if data['points'] < 0 else "начислено"
    absolute_points = data['absolute_points']

    await message.answer(
        f"✅ Операция выполнена!\n\n"
        f"👤 Участник: {data['member_name']}\n"
        f"💰 BTC {action_type}: {absolute_points}\n"
        f"📝 Причина: {message.text}\n"
        f"💳 Новый баланс: {new_balance} BTC",
        reply_markup=get_deputy_admin_keyboard()
    )

    await state.clear()


# Обработка ввода ID участника администратором
@dp.message(AdminStates.waiting_for_member_id)
async def process_admin_member_id(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Назад":
        await message.answer("Операция отменена.", reply_markup=get_admin_keyboard())
        await state.clear()
        return

    member_id = message.text.strip()

    if not member_id.isdigit() or len(member_id) != 3:
        await message.answer(
            "❌ Неверный формат ID. ID должен состоять из 3 цифр.\n\n"
            "Примеры правильных ID:\n"
            "• 001\n• 023\n• 156\n• 999\n\n"
            "Введите ID участника:",
            reply_markup=get_back_keyboard()
        )
        return

    member = db.get_member(member_id)

    if not member:
        await message.answer(
            f"❌ Участник с ID '{member_id}' не найден.\n"
            "Проверьте правильность ID и попробуйте снова.",
            reply_markup=get_back_keyboard()
        )
        return

    data = await state.get_data()
    await state.update_data(
        member_id=member_id,
        member_name=member[2],
        current_balance=member[3]
    )

    action_type = "списания" if data.get('action') == 'remove' else "начисления"

    await message.answer(
        f"✅ Участник найден!\n\n"
        f"👤 ФИО: {member[2]}\n"
        f"🔢 ID: {member_id}\n"
        f"💰 Текущий баланс: {member[3]} BTC\n"
        f"🔒 Пароль установлен: {'✅ Да' if db.member_has_pin(member_id) else '❌ Нет'}\n\n"
        f"Выберите количество BTC для {action_type}:",
        reply_markup=get_points_keyboard()
    )

    await state.set_state(AdminStates.waiting_for_points)


# Обработка выбора количества баллов
@dp.message(AdminStates.waiting_for_points)
async def process_points_input(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Отмена":
        await message.answer("Операция отменена.", reply_markup=get_admin_keyboard())
        await state.clear()
        return

    if message.text == "⌨️ Другое количество":
        await message.answer("Введите количество BTC:", reply_markup=get_cancel_keyboard())
        return

    try:
        points = int(message.text)
        if points <= 0:
            await message.answer("❌ Введите положительное число.", reply_markup=get_points_keyboard())
            return

        data = await state.get_data()

        if data.get('action') == 'remove' and points > data.get('current_balance', 0):
            await message.answer(
                f"❌ Недостаточно BTC для списания.\n"
                f"Текущий баланс: {data.get('current_balance')} BTC",
                reply_markup=get_points_keyboard()
            )
            return

        actual_points = -points if data.get('action') == 'remove' else points
        await state.update_data(points=actual_points, absolute_points=points)

        action_word = "списания" if data.get('action') == 'remove' else "начисления"
        await message.answer(
            f"📝 Введите причину {action_word} {points} BTC:",
            reply_markup=get_cancel_keyboard()
        )
        await state.set_state(AdminStates.waiting_for_reason)

    except ValueError:
        await message.answer("❌ Введите число.", reply_markup=get_points_keyboard())


@dp.message(AdminStates.waiting_for_reason)
async def process_reason_input(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Отмена":
        await message.answer("Операция отменена.", reply_markup=get_admin_keyboard())
        await state.clear()
        return

    data = await state.get_data()

    db.add_transaction(
        member_id=data['member_id'],
        points=data['points'],
        reason=message.text,
        admin_id=str(message.from_user.id)
    )

    member = db.get_member(data['member_id'])
    new_balance = member[3]

    action_type = "списано" if data['points'] < 0 else "начислено"
    absolute_points = data['absolute_points']

    await message.answer(
        f"✅ Операция выполнена!\n\n"
        f"👤 Участник: {data['member_name']}\n"
        f"💰 BTC {action_type}: {absolute_points}\n"
        f"📝 Причина: {message.text}\n"
        f"💳 Новый баланс: {new_balance} BTC",
        reply_markup=get_admin_keyboard()
    )

    await state.clear()


# Обработчики, доступные только для полного администратора
@dp.message(F.text == "➕ Добавить участника")
async def add_member_start(message: types.Message, state: FSMContext):
    await message.answer("👤 Введите ФИО нового участника:")
    await state.set_state(AdminStates.waiting_for_new_member_name)


@dp.message(AdminStates.waiting_for_new_member_name)
async def process_new_member(message: types.Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 2:
        await message.answer("❌ ФИО должно содержать минимум 2 символа.")
        return

    new_id = db.get_next_member_id()

    if db.create_member(new_id, name):
        all_members = db.get_all_members()
        sequential_number = 1
        for index, member in enumerate(all_members, 1):
            if member[1] == new_id:
                sequential_number = index
                break

        await message.answer(
            f"✅ Участник {name} добавлен!\n"
            f"🔢 ID: {new_id}\n"
            f"🔢 Порядковый номер: {sequential_number}\n\n"
            f"⚠️ Участнику необходимо установить пароль при первом входе через /start",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer("❌ Ошибка при создания участника.")

    await state.clear()


@dp.message(F.text == "🗑️ Удалить участников")
async def delete_members_menu(message: types.Message, state: FSMContext):
    members_count = db.get_members_count()
    await message.answer(
        f"🗑️ Управление удалением участников\n\n"
        f"📊 Всего участников в системе: {members_count}\n\n"
        f"Выберите действие:",
        reply_markup=get_delete_keyboard()
    )


@dp.message(F.text == "❌ Удалить конкретного участника")
async def delete_specific_member(message: types.Message, state: FSMContext):
    await message.answer(
        "👤 Удаление конкретного участника\n\n"
        "Введите ID участника (3 цифры) для удаления:",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(AdminStates.waiting_for_specific_member_id)


@dp.message(AdminStates.waiting_for_specific_member_id)
async def process_specific_member_deletion(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Назад":
        await delete_members_menu(message, state)
        return

    member_id = message.text.strip()

    if not member_id.isdigit() or len(member_id) != 3:
        await message.answer(
            "❌ Неверный формат ID. ID должен состоять из 3 цифр.\n\n"
            "Введите ID участника для удаления:",
            reply_markup=get_back_keyboard()
        )
        return

    member = db.get_member(member_id)

    if not member:
        await message.answer(
            f"❌ Участник с ID '{member_id}' не найден.\n"
            "Проверьте правильность ID и попробуйте снова.",
            reply_markup=get_back_keyboard()
        )
        return

    if db.delete_member(member_id):
        await message.answer(
            f"✅ Участник успешно удален!\n\n"
            f"👤 ФИО: {member[2]}\n"
            f"🔢 ID: {member_id}\n\n"
            f"Все данные участника, история операций и пароль удалены из системы.",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer(
            "❌ Ошибка при удалении участника.",
            reply_markup=get_admin_keyboard()
        )

    await state.clear()


@dp.message(F.text == "🗑️ Удалить ВСЕХ участников")
async def delete_all_members_confirmation(message: types.Message, state: FSMContext):
    members_count = db.get_members_count()

    if members_count == 0:
        await message.answer(
            "❌ В системе нет участников для удаления.",
            reply_markup=get_delete_keyboard()
        )
        return

    await message.answer(
        f"🚨 ВНИМАНИЕ! Вы собираетесь удалить ВСЕХ участников!\n\n"
        f"📊 Будет удалено: {members_count} участников\n"
        f"💸 Все BTC, история операций и пароли будут безвозвратно утеряны!\n\n"
        f"❓ Вы уверены, что хотите продолжить?\n\n"
        f"Для подтверждения введите: ✅ ДА, удалить всех",
        reply_markup=get_confirmation_keyboard()
    )
    await state.set_state(AdminStates.waiting_for_delete_confirmation)


@dp.message(AdminStates.waiting_for_delete_confirmation)
async def process_all_members_deletion(message: types.Message, state: FSMContext):
    if message.text == "✅ ДА, удалить всех":
        members_count = db.get_members_count()

        if db.delete_all_members():
            await message.answer(
                f"✅ Все участники успешно удалены!\n\n"
                f"🗑️ Удалено: {members_count} участников\n"
                f"📊 База данных очищена\n"
                f"🔒 Все пароли удалены\n\n"
                f"Система готова к новой работе.",
                reply_markup=get_admin_keyboard()
            )
        else:
            await message.answer(
                "❌ Произошла ошибка при удаления участников.",
                reply_markup=get_admin_keyboard()
            )
    else:
        await message.answer(
            "❌ Удаление всех участников отменено.",
            reply_markup=get_admin_keyboard()
        )

    await state.clear()


@dp.message(F.text == "📋 Посмотреть PIN-коды")
async def show_all_pins(message: types.Message):
    pins = db.get_all_pins()

    if not pins:
        await message.answer("❌ В системе нет установленных паролей.")
        return

    pins_text = "🔐 Список всех паролей:\n\n"
    for pin in pins:
        created_date = datetime.strptime(pin[3], '%Y-%m-%d %H:%M:%S').strftime('%d.%m.%Y %H:%M')
        pins_text += (f"👤 Участник: {pin[1]}\n"
                      f"🔢 ID: {pin[0]}\n"
                      f"🔒 Пароль: {pin[2]}\n"
                      f"📅 Установлен: {created_date}\n\n")

    if len(pins_text) > 4096:
        for x in range(0, len(pins_text), 4096):
            await message.answer(pins_text[x:x + 4096])
    else:
        await message.answer(pins_text, reply_markup=get_admin_keyboard())


@dp.message(F.text == "💰 Начислить всем BTC")
async def add_points_to_all_start(message: types.Message, state: FSMContext):
    members_count = db.get_members_count()

    if members_count == 0:
        await message.answer("❌ В системе нет участников для начисления BTC.")
        return

    await message.answer(
        f"💰 Начисление BTC всем участникам\n\n"
        f"📊 Всего участников: {members_count}\n\n"
        f"Выберите количество BTC для начисления всем участникам:",
        reply_markup=get_points_keyboard()
    )
    await state.set_state(AdminStates.waiting_for_points_all)


@dp.message(AdminStates.waiting_for_points_all)
async def process_points_all_input(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Отмена":
        await message.answer("Операция отменена.", reply_markup=get_admin_keyboard())
        await state.clear()
        return

    if message.text == "⌨️ Другое количество":
        await message.answer("Введите количество BTC для начисления всем участникам:",
                             reply_markup=get_cancel_keyboard())
        return

    try:
        points = int(message.text)
        if points <= 0:
            await message.answer("❌ Введите положительное число.", reply_markup=get_points_keyboard())
            return

        await state.update_data(points=points)

        await message.answer(
            f"📝 Введите причину начисления {points} BTC всем участникам:",
            reply_markup=get_cancel_keyboard()
        )
        await state.set_state(AdminStates.waiting_for_reason_all)

    except ValueError:
        await message.answer("❌ Введите число.", reply_markup=get_points_keyboard())


@dp.message(AdminStates.waiting_for_reason_all)
async def process_reason_all_input(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Отмена":
        await message.answer("Операция отменена.", reply_markup=get_admin_keyboard())
        await state.clear()
        return

    data = await state.get_data()
    points = data['points']
    reason = message.text

    members_count = db.add_points_to_all_members(points, reason, str(message.from_user.id))

    if members_count > 0:
        await message.answer(
            f"✅ BTC успешно начислены всем участникам!\n\n"
            f"💰 Начислено BTC: {points}\n"
            f"📝 Причина: {reason}\n"
            f"👥 Количество участников: {members_count}\n"
            f"💸 Общая сумма: {points * members_count} BTC",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer(
            "❌ Ошибка при начислении BTC всем участникам.",
            reply_markup=get_admin_keyboard()
        )

    await state.clear()


@dp.message(F.text == "⚙️ Настройки админки")
async def admin_settings(message: types.Message):
    await message.answer(
        "⚙️ Настройки администратора\n\n"
        "Выберите действие:",
        reply_markup=get_admin_settings_keyboard()
    )


@dp.message(F.text == "🔐 Сменить пароль")
async def change_password_start(message: types.Message, state: FSMContext):
    await message.answer("Введите новый пароль администратора (минимум 4 символа):")
    await state.set_state(AdminStates.waiting_for_new_password)


@dp.message(AdminStates.waiting_for_new_password)
async def process_new_password(message: types.Message, state: FSMContext):
    new_password = message.text.strip()

    if len(new_password) < 4:
        await message.answer("❌ Пароль должен содержать минимум 4 символа. Попробуйте снова:")
        return

    if db.change_admin_password(new_password):
        await message.answer(
            f"✅ Пароль успешно изменен!\n\n"
            f"🔐 Новый пароль: {new_password}\n\n"
            f"Не забудьте сохранить новый пароль!",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer("❌ Ошибка при смене пароля.", reply_markup=get_admin_keyboard())

    await state.clear()


@dp.message(F.text == "🚫 Заблокировать админку")
async def block_admin_panel(message: types.Message):
    global ADMIN_BLOCKED

    if db.block_admin():
        ADMIN_BLOCKED = True
        await message.answer(
            "🚫 Админка заблокирована!\n\n"
            "Для разблокировки используйте команду:\n"
            "/pik\n\n"
            "Теперь доступ к админ-панели невозможен до ввода секретного пароля.",
            reply_markup=get_main_keyboard()
        )
    else:
        await message.answer("❌ Ошибка при блокировке админки.", reply_markup=get_admin_keyboard())


@dp.message(F.text == "✅ Разблокировать админку")
async def unblock_admin_panel(message: types.Message):
    global ADMIN_BLOCKED

    if db.unblock_admin():
        ADMIN_BLOCKED = False
        await message.answer(
            "✅ Админка разблокирована!\n\n"
            "Теперь доступ к админ-панели восстановлен.",
            reply_markup=get_admin_keyboard()
        )
    else:
        await message.answer("❌ Ошибка при разблокировке админки.", reply_markup=get_admin_settings_keyboard())


# Общие обработчики для админа и зам-админа
@dp.message(F.text == "👥 Все участники")
async def show_all_members(message: types.Message):
    members = db.get_all_members()
    if not members:
        await message.answer("❌ Участники не найдены.")
        return

    members_text = "👥 Список всех участников:\n\n"
    for index, member in enumerate(members, 1):
        pin_status = "🔐" if db.member_has_pin(member[1]) else "❌"
        members_text += (f"\n"
                         f"{index}. {member[2]} (ID: {member[1]}) - {member[3]} BTC {pin_status}\n")

    if len(members_text) > 4096:
        for x in range(0, len(members_text), 4096):
            await message.answer(members_text[x:x + 4096])
    else:
        await message.answer(members_text)


@dp.message(F.text == "📊 Статистика")
async def show_stats(message: types.Message):
    members = db.get_all_members()
    total_members = len(members)
    total_points = sum(member[3] for member in members)
    avg_balance = total_points // total_members if total_members > 0 else 0

    members_with_pin = sum(1 for member in members if db.member_has_pin(member[1]))
    members_without_pin = total_members - members_with_pin

    stats_text = (
        f"📊 Статистика системы:\n\n"
        f"👥 Участников: {total_members}\n"
        f"💰 Всего BTC: {total_points}\n"
        f"📈 Средний баланс: {avg_balance} BTC\n"
        f"✔ С паролем: {members_with_pin}\n"
        f"❌ Без пароля: {members_without_pin}"
    )
    await message.answer(stats_text)


@dp.message(F.text == "🔍 Найти участника")
async def search_member_menu(message: types.Message):
    await message.answer(
        "🔍 Поиск участника\n\n"
        "Выберите способ поиска:",
        reply_markup=get_search_keyboard()
    )


@dp.message(F.text == "🔍 Поиск по ID")
async def search_by_id(message: types.Message, state: FSMContext):
    await message.answer(
        "🔢 Поиск по ID\n\n"
        "Введите ID участника (3 цифры):",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(AdminStates.waiting_for_member_id)
    await state.update_data(action="search")


@dp.message(F.text == "👤 Поиск по имени")
async def search_by_name(message: types.Message, state: FSMContext):
    await message.answer(
        "👤 Поиск по имени\n\n"
        "Введите часть имени участника (можно с маленькой буквы):",
        reply_markup=get_back_keyboard()
    )
    await state.set_state(AdminStates.waiting_for_search_name)


@dp.message(AdminStates.waiting_for_search_name)
async def process_search_by_name(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Назад":
        await search_member_menu(message)
        await state.clear()
        return

    search_query = message.text.strip()

    if len(search_query) < 2:
        await message.answer(
            "❌ Слишком короткий запрос. Введите минимум 2 символа.",
            reply_markup=get_back_keyboard()
        )
        return

    members = db.search_members_by_name(search_query)

    if not members:
        await message.answer(
            f"❌ Участники по запросу '{search_query}' не найдены.\n\n"
            f"Попробуйте:\n"
            f"• Ввести другое имя\n"
            f"• Использовать поиск по ID\n"
            f"• Проверить правильность написания",
            reply_markup=get_search_keyboard()
        )
        await state.clear()
        return

    if len(members) == 1:
        member = members[0]
        all_members = db.get_all_members()
        sequential_number = 1
        for index, m in enumerate(all_members, 1):
            if m[1] == member[1]:
                sequential_number = index
                break

        pin_status = "🔐 Установлен" if db.member_has_pin(member[1]) else "🔓 Не установлен"

        result_text = (
            f"✅ Найден 1 участник:\n\n"
            f"1. {member[2]} (ID: {member[1]}) - {member[3]} BTC\n"
            f"🔢 Порядковый номер: {sequential_number}\n"
            f"🔐 Пароль: {pin_status}\n"
        )
    else:
        result_text = f"🔍 Найдено участников: {len(members)}\n\n"
        for index, member in enumerate(members, 1):
            pin_status = "🔐" if db.member_has_pin(member[1]) else "🔓"
            result_text += f"{index}. {member[2]} (ID: {member[1]}) - {member[3]} BTC {pin_status}\n"

    await message.answer(
        result_text,
        reply_markup=get_search_keyboard()
    )
    await state.clear()


# Обработка поиска по ID (обновленная версия)
@dp.message(AdminStates.waiting_for_member_id)
async def process_admin_member_id_search(message: types.Message, state: FSMContext):
    if message.text == "⬅️ Назад":
        await search_member_menu(message)
        await state.clear()
        return

    member_id = message.text.strip()

    if not member_id.isdigit() or len(member_id) != 3:
        await message.answer(
            "❌ Неверный формат ID. ID должен состоять из 3 цифр.\n\n"
            "Примеры правильных ID:\n"
            "• 001\n• 023\n• 156\n• 999\n\n"
            "Введите ID участника:",
            reply_markup=get_back_keyboard()
        )
        return

    member = db.get_member(member_id)

    if not member:
        await message.answer(
            f"❌ Участник с ID '{member_id}' не найден.\n\n"
            f"Попробуйте:\n"
            f"• Проверить правильность ID\n"
            f"• Использовать поиск по имени\n"
            f"• Посмотреть список всех участников",
            reply_markup=get_search_keyboard()
        )
        await state.clear()
        return

    all_members = db.get_all_members()
    sequential_number = 1
    for index, m in enumerate(all_members, 1):
        if m[1] == member_id:
            sequential_number = index
            break

    pin_status = "🔐 Установлен" if db.member_has_pin(member_id) else "🔓 Не установлен"

    await message.answer(
        f"✅ Участник найден!\n\n"
        f"👤 ФИО: {member[2]}\n"
        f"🔢 ID: {member_id}\n"
        f"🔢 Порядковый номер: {sequential_number}\n"
        f"💰 Баланс: {member[3]} BTC\n"
        f"🔒 Пароль: {pin_status}\n"
        f"Для операций с участником используйте соответствующие кнопки в админ-панели.",
        reply_markup=get_search_keyboard()
    )
    await state.clear()


@dp.message(F.text == "⬅️ Выйти из админки")
async def exit_admin(message: types.Message):
    await message.answer(
        "Вы вышли из режима администратора.",
        reply_markup=get_main_keyboard()
    )


@dp.message(F.text == "⬅️ Выйти из панели зам-админа")
async def exit_deputy_admin(message: types.Message):
    await message.answer(
        "Вы вышли из режима зам-администратора.",
        reply_markup=get_main_keyboard()
    )


@dp.message(F.text == "⬅️ Назад в админку")
async def back_to_admin_from_settings(message: types.Message):
    await message.answer("Возврат в панель администратора.", reply_markup=get_admin_keyboard())


# Запуск бота
async def main():
    logger.info("Запуск бота...")

    global ADMIN_BLOCKED
    ADMIN_BLOCKED = not db.is_admin_active()

    if ADMIN_BLOCKED:
        logger.warning("Админка заблокирована. Для разблокировки используйте /pik")
    else:
        logger.info("Админка активна")

    try:
        await dp.start_polling(bot, skip_updates=True)
    except Exception as e:
        logger.error(f"Ошибка запуска бота: {e}")


if __name__ == "__main__":
    asyncio.run(main())