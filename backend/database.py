import sqlite3
import os
from datetime import datetime

# DATA_DIR can be set to a persistent volume path (e.g. /data on Railway)
_data_dir = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(__file__), ".."))
os.makedirs(_data_dir, exist_ok=True)
DB_PATH = os.path.join(_data_dir, "tutoring.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS materials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            curriculum TEXT NOT NULL,
            subject TEXT NOT NULL,
            grade_level TEXT,
            material_type TEXT NOT NULL,
            topic TEXT,
            content TEXT,
            file_path TEXT,
            file_name TEXT,
            tags TEXT,
            notes TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_curriculum ON materials(curriculum);
        CREATE INDEX IF NOT EXISTS idx_subject ON materials(subject);
        CREATE INDEX IF NOT EXISTS idx_type ON materials(material_type);
    """)

    conn.commit()
    conn.close()


def material_to_dict(row):
    d = dict(row)
    if d.get("tags"):
        d["tags"] = [t.strip() for t in d["tags"].split(",") if t.strip()]
    else:
        d["tags"] = []
    return d
