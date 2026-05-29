import sqlite3

conn = sqlite3.connect("bot.db", check_same_thread=False)
c = conn.cursor()

c.execute("""
CREATE TABLE IF NOT EXISTS tracking (
    user_id INTEGER,
    url TEXT,
    last_price REAL
)
""")

conn.commit()


def add_track(user_id, url):
    c.execute(
        "INSERT INTO tracking (user_id, url, last_price) VALUES (?, ?, ?)",
        (user_id, url, None)
    )
    conn.commit()


def remove_track(user_id):
    c.execute("DELETE FROM tracking WHERE user_id = ?", (user_id,))
    conn.commit()


def get_all_tracks():
    c.execute("SELECT user_id, url, last_price FROM tracking")
    return c.fetchall()


def update_price(user_id, url, price):
    c.execute("""
        UPDATE tracking
        SET last_price = ?
        WHERE user_id = ? AND url = ?
    """, (price, user_id, url))
    conn.commit()