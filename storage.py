import json, sqlite3, hashlib
from pathlib import Path
from config import DB_PATH

def init_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(DB_PATH)
    c.execute("""CREATE TABLE IF NOT EXISTS jobs(
        id TEXT PRIMARY KEY, title TEXT, description TEXT, type TEXT, style TEXT,
        orientation TEXT, resolution TEXT, voice TEXT, status TEXT, progress INTEGER,
        log TEXT, output_path TEXT, facebook_id TEXT, created_at TEXT DEFAULT (datetime('now')) )""")
    c.execute("""CREATE TABLE IF NOT EXISTS settings(
        key TEXT PRIMARY KEY, value TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS automation(
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, topic TEXT, type TEXT,
        style TEXT, orientation TEXT, resolution TEXT, voice TEXT, schedule TEXT, active INTEGER DEFAULT 1)""")
    c.commit(); c.close()

def get_setting(key, default=""):
    init_db()
    c = sqlite3.connect(DB_PATH); r = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone(); c.close()
    return r[0] if r else default

def set_setting(key, value):
    init_db()
    c = sqlite3.connect(DB_PATH)
    c.execute("INSERT INTO settings(key,value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))
    c.commit(); c.close()

def hash_pw(pw): return hashlib.sha256(pw.encode()).hexdigest()
