# create_admin.py
import sqlite3
import os
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(__file__), "hospital.db")

DEFAULT_ADMIN_USERNAME = os.environ.get("ADMIN_EMAIL", "admin@hms.com")
DEFAULT_ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")

def ensure_admin():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("CREATE TABLE IF NOT EXISTS admin (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL, password TEXT NOT NULL)")
    conn.commit()

    cursor.execute("SELECT * FROM admin WHERE username = ?", (DEFAULT_ADMIN_USERNAME,))
    existing = cursor.fetchone()
    if existing:
        print("Admin user already exists:", DEFAULT_ADMIN_USERNAME)
    else:
        hashed = generate_password_hash(DEFAULT_ADMIN_PASSWORD)
        cursor.execute("INSERT INTO admin (username, password) VALUES (?, ?)", (DEFAULT_ADMIN_USERNAME, hashed))
        conn.commit()
        print("Created default admin:", DEFAULT_ADMIN_USERNAME)

    conn.close()

if __name__ == "__main__":
    ensure_admin()
