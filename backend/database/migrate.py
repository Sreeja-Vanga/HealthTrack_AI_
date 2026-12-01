"""Apply schema migrations to the configured database (MySQL by default, DB_BACKEND=sqlite for SQLite).
Usage (from backend/):  python database/migrate.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv
load_dotenv()
from database.db import connection, init_db
from model.predict import supported_symptoms

if __name__ == "__main__":
    init_db(supported_symptoms())          # creates SQLite tables if needed, seeds symptoms, runs migrate()
    with connection() as c:
        from database.db import migrate
        migrate(c)
    print("Migrations applied.")
