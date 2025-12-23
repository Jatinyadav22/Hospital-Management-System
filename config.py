import os

# Force absolute path for hospital.db
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE_PATH = os.path.join(BASE_DIR, "hospital.db")

# print("✅ DATABASE_PATH in config.py:", DATABASE_PATH)
