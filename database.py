import sqlite3
from config import DATABASE_PATH

def get_db_connection():
    conn = sqlite3.connect(
        DATABASE_PATH,
        timeout=15,             # ⏳ Wait up to 15s if DB is busy
        check_same_thread=False 
    )
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Admin Table (predefined single admin)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS admin (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    );
    """)

    # Department Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS department (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        description TEXT
    );
    """)

    # Doctor Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS doctor (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        specialization TEXT,
        department_id INTEGER,
        availability TEXT,
        FOREIGN KEY(department_id) REFERENCES department(id)
    );
    """)

    # Patient Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS patient (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        contact TEXT,
        address TEXT
    );
    """)

    # Appointment Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS appointment (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doctor_id INTEGER NOT NULL,
        patient_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        time TEXT NOT NULL,
        status TEXT DEFAULT 'Booked',
        FOREIGN KEY(doctor_id) REFERENCES doctor(id),
        FOREIGN KEY(patient_id) REFERENCES patient(id)
    );
    """)

    # Treatment Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS treatment (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        appointment_id INTEGER NOT NULL,
        diagnosis TEXT,
        prescription TEXT,
        notes TEXT,
        FOREIGN KEY(appointment_id) REFERENCES appointment(id)
    );
    """)

    conn.commit()
    conn.close()
    print("✅ Database and tables created successfully!")

if __name__ == "__main__":
    init_db()
