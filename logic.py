import sqlite3
import hashlib
import os
from datetime import datetime
import shutil

DB_PATH = os.path.join(os.path.dirname(__file__), 'users.db')
UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')

# Создаём папку для фото, если её нет
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            login TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            password TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Таблица вещей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            category TEXT NOT NULL,
            wanted TEXT NOT NULL,
            photo TEXT,
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    # Таблица бронирований
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_id INTEGER NOT NULL,
            booker_id INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (item_id) REFERENCES items (id),
            FOREIGN KEY (booker_id) REFERENCES users (id)
        )
    ''')
    
    # Таблица завершённых обменов
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS exchanges (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            booking_id INTEGER NOT NULL,
            item_id INTEGER NOT NULL,
            donor_id INTEGER NOT NULL,
            recipient_id INTEGER NOT NULL,
            completed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (booking_id) REFERENCES bookings (id),
            FOREIGN KEY (donor_id) REFERENCES users (id),
            FOREIGN KEY (recipient_id) REFERENCES users (id)
        )
    ''')
    
    # Создаём админа, если его нет
    cursor.execute('SELECT id FROM users WHERE login = "admin"')
    if not cursor.fetchone():
        hashed_password = hashlib.sha256("admin".encode()).hexdigest()
        cursor.execute('''
            INSERT INTO users (login, name, phone, password, is_admin)
            VALUES (?, ?, ?, ?, ?)
        ''', ("admin", "Администратор", "000", hashed_password, 1))
    
    conn.commit()
    conn.close()

# ---------- ПОЛЬЗОВАТЕЛИ ----------
def register_user(login, name, phone, password):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    try:
        hashed_password = hashlib.sha256(password.encode()).hexdigest()
        cursor.execute('''
            INSERT INTO users (login, name, phone, password, is_admin)
            VALUES (?, ?, ?, ?, 0)
        ''', (login, name, phone, hashed_password))
        conn.commit()
        return True, "Регистрация успешна!"
    except sqlite3.IntegrityError:
        return False, "Пользователь с таким логином уже существует"
    finally:
        conn.close()

def login_user(login, password):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    hashed_password = hashlib.sha256(password.encode()).hexdigest()
    cursor.execute('''
        SELECT id, login, name, phone, is_admin FROM users
        WHERE login = ? AND password = ?
    ''', (login, hashed_password))
    user = cursor.fetchone()
    conn.close()
    if user:
        return True, {
            "id": user[0], 
            "login": user[1], 
            "name": user[2], 
            "phone": user[3],
            "is_admin": user[4]
        }
    else:
        return False, None

def get_user_by_id(user_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT id, login, name, phone, is_admin FROM users WHERE id = ?', (user_id,))
    user = cursor.fetchone()
    conn.close()
    if user:
        return {
            "id": user[0], 
            "login": user[1], 
            "name": user[2], 
            "phone": user[3],
            "is_admin": user[4]
        }
    return None

def get_all_users():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT id, login, name, phone, is_admin FROM users')
    users = cursor.fetchall()
    conn.close()
    return users

# ---------- ФУНКЦИИ ДЛЯ РАБОТЫ С ФОТО ----------
def save_photo(uploaded_file, item_id):
    if uploaded_file is None:
        return None
    
    file_extension = os.path.splitext(uploaded_file.name)[1].lower()
    if file_extension not in ['.jpg', '.jpeg', '.png', '.gif']:
        return None
    
    filename = f"{item_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}{file_extension}"
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    
    with open(filepath, 'wb') as f:
        f.write(uploaded_file.getbuffer())
    
    return f"uploads/{filename}"

def delete_photo(photo_path):
    if photo_path:
        full_path = os.path.join(os.path.dirname(__file__), photo_path)
        if os.path.exists(full_path):
            os.remove(full_path)

# ---------- ВЕЩИ ----------
def add_item(user_id, title, category, wanted, photo=None):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO items (user_id, title, category, wanted, photo, status)
        VALUES (?, ?, ?, ?, ?, 'active')
    ''', (user_id, title, category, wanted, photo))
    conn.commit()
    item_id = cursor.lastrowid
    conn.close()
    return item_id

def get_all_active_items():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT items.id, items.title, items.category, items.wanted, items.photo, items.status,
               users.id, users.name, users.phone
        FROM items
        JOIN users ON items.user_id = users.id
        WHERE items.status = 'active'
        ORDER BY items.created_at DESC
    ''')
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for row in rows:
        result.append({
            "id": row[0],
            "title": row[1],
            "category": row[2],
            "wanted": row[3],
            "photo": row[4],
            "status": row[5],
            "owner_id": row[6],
            "owner_name": row[7],
            "owner_phone": row[8]
        })
    return result

def get_item_by_id(item_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT items.id, items.title, items.category, items.wanted, items.photo, items.status, items.user_id,
               users.name, users.phone
        FROM items
        JOIN users ON items.user_id = users.id
        WHERE items.id = ?
    ''', (item_id,))
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "id": row[0],
            "title": row[1],
            "category": row[2],
            "wanted": row[3],
            "photo": row[4],
            "status": row[5],
            "owner_id": row[6],
            "owner_name": row[7],
            "owner_phone": row[8]
        }
    return None

def get_my_items(user_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT id, title, category, wanted, photo, status, created_at
        FROM items
        WHERE user_id = ?
        ORDER BY created_at DESC
    ''', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for row in rows:
        booking_count = get_booking_count_for_item(row[0])
        result.append({
            "id": row[0],
            "title": row[1],
            "category": row[2],
            "wanted": row[3],
            "photo": row[4],
            "status": row[5],
            "created_at": row[6],
            "booking_count": booking_count
        })
    return result

def get_booking_count_for_item(item_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM bookings WHERE item_id = ? AND status = "pending"', (item_id,))
    count = cursor.fetchone()[0]
    conn.close()
    return count

def close_my_item(item_id, user_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('SELECT user_id, status FROM items WHERE id = ?', (item_id,))
    item = cursor.fetchone()
    
    if not item:
        conn.close()
        return False, "Вещь не найдена"
    
    if item[0] != user_id:
        conn.close()
        return False, "Это не ваша вещь"
    
    if item[1] == 'closed':
        conn.close()
        return False, "Вещь уже закрыта"
    
    if item[1] == 'booked':
        conn.close()
        return False, "Вещь уже забронирована, закрыть нельзя"
    
    cursor.execute('UPDATE items SET status = "closed" WHERE id = ?', (item_id,))
    cursor.execute('''
        UPDATE bookings SET status = "cancelled" 
        WHERE item_id = ? AND status = "pending"
    ''', (item_id,))
    
    conn.commit()
    conn.close()
    return True, "Заявка закрыта"

def admin_delete_item(item_id, admin_id):
    """Удаляет любую вещь (только для админа)"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Проверяем, что пользователь - админ
    cursor.execute('SELECT is_admin FROM users WHERE id = ?', (admin_id,))
    user = cursor.fetchone()
    
    if not user or user[0] != 1:
        conn.close()
        return False, "Нет прав администратора"
    
    # Получаем путь к фото
    cursor.execute('SELECT photo FROM items WHERE id = ?', (item_id,))
    result = cursor.fetchone()
    photo_path = result[0] if result else None
    
    cursor.execute('DELETE FROM items WHERE id = ?', (item_id,))
    deleted = cursor.rowcount > 0
    
    if deleted and photo_path:
        delete_photo(photo_path)
    
    if deleted:
        cursor.execute('DELETE FROM bookings WHERE item_id = ?', (item_id,))
    
    conn.commit()
    conn.close()
    return deleted, "Объявление удалено администратором"

def delete_my_item(item_id, user_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('SELECT photo FROM items WHERE id = ? AND user_id = ?', (item_id, user_id))
    result = cursor.fetchone()
    photo_path = result[0] if result else None
    
    cursor.execute('DELETE FROM items WHERE id = ? AND user_id = ?', (item_id, user_id))
    deleted = cursor.rowcount > 0
    
    if deleted and photo_path:
        delete_photo(photo_path)
    
    if deleted:
        cursor.execute('DELETE FROM bookings WHERE item_id = ?', (item_id,))
    
    conn.commit()
    conn.close()
    return deleted

def get_all_categories():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('SELECT DISTINCT category FROM items WHERE status = "active"')
    rows = cursor.fetchall()
    conn.close()
    return [row[0] for row in rows if row[0]]

# ---------- БРОНИРОВАНИЯ ----------
def create_booking(item_id, booker_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('SELECT status, user_id FROM items WHERE id = ?', (item_id,))
    item = cursor.fetchone()
    
    if not item:
        conn.close()
        return False, "Вещь не найдена"
    
    if item[0] != 'active':
        conn.close()
        return False, "Вещь уже недоступна"
    
    if item[1] == booker_id:
        conn.close()
        return False, "Нельзя забронировать свою вещь"
    
    cursor.execute('''
        SELECT id FROM bookings 
        WHERE item_id = ? AND status IN ('pending', 'approved')
    ''', (item_id,))
    existing = cursor.fetchone()
    
    if existing:
        conn.close()
        return False, "На эту вещь уже есть заявка"
    
    cursor.execute('''
        INSERT INTO bookings (item_id, booker_id, status)
        VALUES (?, ?, 'pending')
    ''', (item_id, booker_id))
    
    cursor.execute('UPDATE items SET status = "pending" WHERE id = ?', (item_id,))
    
    conn.commit()
    booking_id = cursor.lastrowid
    conn.close()
    
    return True, booking_id

def approve_booking(booking_id, owner_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute('''
        SELECT items.user_id, items.title, bookings.booker_id
        FROM bookings
        JOIN items ON bookings.item_id = items.id
        WHERE bookings.id = ?
    ''', (booking_id,))
    result = cursor.fetchone()
    
    if not result or result[0] != owner_id:
        conn.close()
        return False, "Нет прав для подтверждения", None
    
    cursor.execute('UPDATE bookings SET status = "approved" WHERE id = ?', (booking_id,))
    cursor.execute('''
        UPDATE items SET status = "booked" 
        WHERE id = (SELECT item_id FROM bookings WHERE id = ?)
    ''', (booking_id,))
    
    cursor.execute('''
        SELECT users.name, users.phone
        FROM users
        WHERE id = ?
    ''', (result[2],))
    booker = cursor.fetchone()
    
    conn.commit()
    conn.close()
    
    return True, "Заявка одобрена", {
        "item_title": result[1],
        "booker_name": booker[0],
        "booker_phone": booker[1]
    }

def cancel_booking(booking_id, user_id, is_owner=False):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    if is_owner:
        cursor.execute('''
            UPDATE bookings SET status = 'cancelled' 
            WHERE id = ? AND item_id IN (SELECT id FROM items WHERE user_id = ?)
        ''', (booking_id, user_id))
    else:
        cursor.execute('''
            UPDATE bookings SET status = 'cancelled' 
            WHERE id = ? AND booker_id = ?
        ''', (booking_id, user_id))
    
    cancelled = cursor.rowcount > 0
    
    if cancelled:
        cursor.execute('''
            UPDATE items SET status = 'active' 
            WHERE id = (SELECT item_id FROM bookings WHERE id = ?)
        ''', (booking_id,))
    
    conn.commit()
    conn.close()
    return cancelled

def get_pending_bookings_for_owner(owner_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT bookings.id, items.title, users.name, users.phone, 
               bookings.created_at, items.id
        FROM bookings
        JOIN items ON bookings.item_id = items.id
        JOIN users ON bookings.booker_id = users.id
        WHERE items.user_id = ? AND bookings.status = 'pending'
        ORDER BY bookings.created_at DESC
    ''', (owner_id,))
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for row in rows:
        result.append({
            "booking_id": row[0],
            "item_title": row[1],
            "item_id": row[5],
            "booker_name": row[2],
            "booker_phone": row[3],
            "created_at": row[4]
        })
    return result

def get_my_bookings(booker_id):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT bookings.id, items.title, items.category, items.wanted, 
               users.name, users.phone, bookings.status, items.id
        FROM bookings
        JOIN items ON bookings.item_id = items.id
        JOIN users ON items.user_id = users.id
        WHERE bookings.booker_id = ?
        ORDER BY bookings.created_at DESC
    ''', (booker_id,))
    rows = cursor.fetchall()
    conn.close()
    
    result = []
    for row in rows:
        result.append({
            "booking_id": row[0],
            "item_title": row[1],
            "item_id": row[7],
            "category": row[2],
            "wanted": row[3],
            "owner_name": row[4],
            "owner_phone": row[5],
            "status": row[6]
        })
    return result

init_db()