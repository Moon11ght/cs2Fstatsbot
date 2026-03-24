import sqlite3

def init_db():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    # Створюємо таблицю, де user_id + nickname — унікальна пара
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS favorites (
            user_id INTEGER,
            nickname TEXT,
            PRIMARY KEY (user_id, nickname)
        )
    """)
    conn.commit()
    conn.close()

def add_favorite(user_id, nickname):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    
    # Перевіряємо поточну кількість гравців у цього юзера
    cursor.execute("SELECT COUNT(*) FROM favorites WHERE user_id = ?", (user_id,))
    count = cursor.fetchone()[0]
    
    # Якщо вже 10 або більше — не додаємо
    if count >= 10:
        conn.close()
        return False
        
    try:
        cursor.execute("INSERT INTO favorites (user_id, nickname) VALUES (?, ?)", (user_id, nickname))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        # Якщо такий гравець вже є в базі для цього юзера
        conn.close()
        return False

def get_favorites(user_id):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    # Дістаємо до 10 нікнеймів
    cursor.execute("SELECT nickname FROM favorites WHERE user_id = ? LIMIT 10", (user_id,))
    res = [row[0] for row in cursor.fetchall()]
    conn.close()
    return res

def remove_favorite(user_id, nickname):
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM favorites WHERE user_id = ? AND nickname = ?", (user_id, nickname))
    conn.commit()
    conn.close()
    return True