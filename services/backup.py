"""Respaldo en la nube con Supabase (Postgres gratis) + exportación local.

Proveedor elegido (investigado 2026-12-06): Supabase Free
- Postgres real (SQL), 500 MB de base de datos, 1 GB de archivos, 5 GB de
  transferencia al mes, 2 proyectos activos, sin tarjeta de crédito.
- Se crea la cuenta en https://supabase.com (gratis, con correo o GitHub).
- Se pausa tras 1 semana sin actividad (se reactiva con un clic en el panel).
- Alternativa documentada en README-BACKUP.md: Neon (1 GB, despierta solo).
- La app NUNCA depende de Supabase: sin claves, todo funciona en local
  (SQLite) y los endpoints devuelven {"configured": false} sin romperse.
- Solo se respaldan METADATOS (título, descripción, guion, estado...), nunca
  los archivos MP4 ni los tokens (el token de OpenRouter y el de Facebook
  NO se suben a Supabase).
"""
import json, os, sqlite3, zipfile, io
from pathlib import Path
import requests
import config
from storage import get_setting

TABLES = ("videos", "settings_backup")

def status():
    """Estado del respaldo: configurado o no, sin lanzar excepciones."""
    url = get_setting("supabase_url", config.SUPABASE_URL)
    key = get_setting("supabase_key", config.SUPABASE_KEY)
    if not url or not key:
        return {"configured": False,
                "message": "Backup en la nube no configurado. Pon tu URL y tu clave de Supabase en Administración (ver README-BACKUP.md). El respaldo local sí funciona."}
    return {"configured": True, "url": url,
            "message": "Supabase configurado. Los videos se respaldan automáticamente al terminar."}

def _headers(key):
    return {"apikey": key, "Authorization": f"Bearer {key}",
            "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates"}

def _rest(url, key, path, method="GET", payload=None):
    r = requests.request(method, url.rstrip("/") + "/rest/v1/" + path,
                         headers=_headers(key), json=payload, timeout=20)
    return r

def test_connection(url=None, key=None):
    url = url or get_setting("supabase_url", config.SUPABASE_URL)
    key = key or get_setting("supabase_key", config.SUPABASE_KEY)
    if not url or not key:
        return False, "Falta la URL o la clave de Supabase."
    try:
        r = _rest(url, key, "videos?select=id&limit=1")
        if r.status_code in (200, 404):
            return True, "Conexión OK con Supabase (tabla videos accesible)."
        return False, f"Supabase respondió {r.status_code}: {r.text[:300]}. ¿Creaste las tablas con sql/supabase_schema.sql?"
    except Exception as e:
        return False, f"Error de conexión: {e}"

def sync_video(job):
    """Sube/actualiza un video (metadatos) en Supabase. Devuelve (ok, msg)."""
    st = status()
    if not st["configured"]:
        return False, st["message"]
    url, key = st["url"], get_setting("supabase_key", config.SUPABASE_KEY)
    payload = {
        "id": job.get("id"),
        "title": job.get("title", ""),
        "description": job.get("description", ""),
        "type": job.get("type", ""),
        "style": job.get("style", ""),
        "orientation": job.get("orientation", ""),
        "resolution": job.get("resolution", ""),
        "voice": job.get("voice", ""),
        "status": job.get("status", ""),
        "progress": int(job.get("progress", 0)),
        "script": job.get("script") or {},
        "facebook_id": job.get("facebook_id"),
    }
    try:
        r = _rest(url, key, "videos", method="POST", payload=payload)
        if r.status_code in (200, 201):
            return True, "Video respaldado en Supabase."
        return False, f"Supabase {r.status_code}: {r.text[:300]}"
    except Exception as e:
        return False, f"Error al respaldar: {e}"

def sync_settings():
    """Respalda los ajustes no sensibles (sin tokens) en Supabase."""
    st = status()
    if not st["configured"]:
        return False, st["message"]
    url, key = st["url"], get_setting("supabase_key", config.SUPABASE_KEY)
    safe = {}
    for k in ("openrouter_model", "tts_provider", "default_resolution",
              "default_orientation", "studio_url"):
        v = get_setting(k, "")
        if v:
            safe[k] = v
    try:
        r = _rest(url, key, "settings_backup", method="POST",
                  payload={"id": 1, "settings": safe})
        if r.status_code in (200, 201):
            return True, "Ajustes respaldados en Supabase."
        return False, f"Supabase {r.status_code}: {r.text[:300]}"
    except Exception as e:
        return False, f"Error al respaldar ajustes: {e}"

def restore_list():
    """Devuelve la lista de videos guardados en Supabase."""
    st = status()
    if not st["configured"]:
        return False, st["message"], []
    url, key = st["url"], get_setting("supabase_key", config.SUPABASE_KEY)
    try:
        r = _rest(url, key, "videos?select=*&order=created_at.desc&limit=100")
        if r.status_code == 200:
            return True, "Restaurado desde Supabase.", r.json()
        return False, f"Supabase {r.status_code}: {r.text[:300]}", []
    except Exception as e:
        return False, f"Error al restaurar: {e}", []

def export_local():
    """ZIP local de respaldo: SQLite + metadatos JSON. No incluye MP4."""
    buf = io.BytesIO()
    db = Path(config.DB_PATH)
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        if db.exists():
            z.write(db, "studio.db")
        c = sqlite3.connect(db) if db.exists() else None
        rows = []
        if c:
            try:
                rows = [dict(zip(["id", "title", "description", "type", "style",
                                  "orientation", "resolution", "voice", "status",
                                  "progress", "log", "output_path", "facebook_id",
                                  "created_at"], r))
                        for r in c.execute("SELECT * FROM jobs").fetchall()]
            except Exception:
                rows = []
            c.close()
        z.writestr("videos.json", json.dumps(rows, ensure_ascii=False, indent=2))
        z.writestr("README.txt", "Respaldo local de Motion Graphics Studio.\n"
                   "Para restaurar: Administración → Respaldo → Importar respaldo.\n"
                   "Los MP4 no se incluyen: vuelve a renderizar o guarda tus MP4 aparte.")
    buf.seek(0)
    return buf

def import_local(file_bytes):
    """Restaura metadatos desde un ZIP exportado. Devuelve (ok, msg, n)."""
    try:
        z = zipfile.ZipFile(io.BytesIO(file_bytes))
        data = json.loads(z.read("videos.json").decode("utf-8"))
        c = sqlite3.connect(config.DB_PATH)
        n = 0
        for row in data:
            c.execute(
                "INSERT OR REPLACE INTO jobs(id,title,description,type,style,orientation,"
                "resolution,voice,status,progress,log,output_path,facebook_id,created_at)"
                " VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (row.get("id"), row.get("title"), row.get("description"), row.get("type"),
                 row.get("style"), row.get("orientation"), row.get("resolution"),
                 row.get("voice"), row.get("status", "done"), row.get("progress", 100),
                 row.get("log", ""), row.get("output_path"), row.get("facebook_id"),
                 row.get("created_at")))
            n += 1
        c.commit(); c.close()
        return True, f"Restaurados {n} videos en la biblioteca local.", n
    except Exception as e:
        return False, f"No se pudo importar el respaldo: {e}", 0
