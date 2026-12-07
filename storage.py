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
    # v3: biblioteca de audios propios del usuario
    c.execute("""CREATE TABLE IF NOT EXISTS audios(
        id TEXT PRIMARY KEY, filename TEXT, original_name TEXT, path TEXT,
        duration REAL, codec TEXT, size INTEGER,
        created_at TEXT DEFAULT (datetime('now')) )""")
    # v3: publicaciones programadas en Facebook
    c.execute("""CREATE TABLE IF NOT EXISTS scheduled(
        id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT, title TEXT,
        publish_at TEXT, status TEXT DEFAULT 'pending', message TEXT DEFAULT '',
        created_at TEXT DEFAULT (datetime('now')) )""")
    # v3: columnas nuevas en jobs (migración suave si la BD ya existe)
    # v5: proyectos (wizard + Estudio/Editor). El guion y la configuración
    # se guardan como JSON; compatible con el respaldo local/Supabase
    # existente (los jobs siguen siendo la unidad de video renderizado).
    c.execute("""CREATE TABLE IF NOT EXISTS projects(
        id TEXT PRIMARY KEY, title TEXT, description TEXT, type TEXT, style TEXT,
        orientation TEXT, resolution TEXT, voice TEXT, character TEXT,
        scenes_count INTEGER DEFAULT 3, script_json TEXT DEFAULT '{}',
        audio_id TEXT, audio_mode TEXT DEFAULT 'tts', speed REAL DEFAULT 1.0,
        transition TEXT DEFAULT 'fade', background_image TEXT,
        music INTEGER DEFAULT 0, intro_outro INTEGER DEFAULT 0,
        last_job_id TEXT, created_at TEXT DEFAULT (datetime('now')),
        updated_at TEXT DEFAULT (datetime('now')) )""")
    for col, ddl in (
        ("audio_id", "TEXT"), ("audio_mode", "TEXT DEFAULT 'tts'"),
        ("transition", "TEXT DEFAULT 'fade'"), ("speed", "REAL DEFAULT 1.0"),
        ("srt_path", "TEXT"), ("thumbnail_path", "TEXT"),
        ("background_image", "TEXT"),
    ):
        try:
            c.execute(f"ALTER TABLE jobs ADD COLUMN {col} {ddl}")
        except Exception:
            pass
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
