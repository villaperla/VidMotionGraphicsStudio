"""Motion Graphics Studio v2 — Flask app completa."""
import os, json, sqlite3, threading, uuid, time
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, session
from dotenv import load_dotenv
load_dotenv()
import config
from storage import init_db, get_setting, set_setting, hash_pw
from services.openrouter import generate_script, test_connection as or_test
from services.tts import synthesize, VOICES
from services.renderer import render_video, probe
from services.facebook import publish_video, test_page, list_videos
from services import backup as backup_svc

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
init_db()
JOBS = {}

def _db():
    return sqlite3.connect(config.DB_PATH)

def _log(job_id, msg):
    JOBS[job_id]["log"].append(msg)
    c = _db(); c.execute("UPDATE jobs SET log=? WHERE id=?", ("\n".join(JOBS[job_id]["log"]), job_id)); c.commit(); c.close()

def _progress(job_id, pct, status=None):
    JOBS[job_id]["progress"] = pct
    if status:
        JOBS[job_id]["status"] = status
    c = _db(); c.execute("UPDATE jobs SET progress=?, status=? WHERE id=?", (pct, JOBS[job_id]["status"], job_id)); c.commit(); c.close()

def _logo_path():
    p = Path(config.UPLOADS_DIR) / "logo.png"
    return str(p) if p.exists() else None

def run_job(job_id, payload):
    job_dir = Path(config.JOBS_DIR) / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    try:
        api_key = get_setting("openrouter_api_key", os.environ.get("OPENROUTER_API_KEY", ""))
        model = get_setting("openrouter_model", config.OPENROUTER_MODEL)
        if payload.get("script"):
            script = payload["script"]
            script["source"] = "editado-por-usuario"
            _log(job_id, f"Guion editado por el usuario: {len(script['scenes'])} escenas.")
        else:
            _log(job_id, f"Generando guion con {model if api_key else 'plantilla local (sin token)'}…")
            script = generate_script(api_key, model, payload["title"], payload["description"],
                                     payload["type"], payload["style"], int(payload.get("scenes", 3)))
            _log(job_id, f"Guion listo ({script['source']}): {len(script['scenes'])} escenas.")
        JOBS[job_id]["script"] = script
        if payload.get("intro_outro"):
            script["scenes"] = ([{"n": 0, "heading": payload["title"],
                                  "narration": f"Bienvenidos. {payload['title']}.",
                                  "on_screen": payload["title"], "visual": "Portada con el título del video"}]
                                + script["scenes"]
                                + [{"n": 99, "heading": "¡Gracias por ver!",
                                    "narration": "Gracias por ver este video. Comparte, comenta y suscríbete.",
                                    "on_screen": "¡Gracias!", "visual": "Cierre con llamada a suscribirse"}])
            _log(job_id, "Intro y outro añadidos.")
        _progress(job_id, 25, "tts")
        audios, durations = [], []
        voice = payload.get("voice", "es-MX-JorgeNeural")
        for i, sc in enumerate(script["scenes"]):
            ok, path, dur, prov = synthesize(sc["narration"], voice, str(job_dir / f"scene{i+1}.mp3"))
            audios.append(path); durations.append(dur + 0.5)
            _log(job_id, f"Escena {i+1}: voz {prov}, {dur:.1f}s — {sc['heading']}")
            _progress(job_id, 25 + int(35 * (i + 1) / len(script["scenes"])), "tts")
        _log(job_id, "Renderizando MP4 con ffmpeg + Pillow…")
        _progress(job_id, 65, "rendering")
        out, total = render_video(job_dir, script, audios, durations,
                                  payload.get("orientation", "vertical"), payload.get("resolution", "480p"),
                                  payload.get("style", "Neón"), fps=24,
                                  character=payload.get("character", "predicador"),
                                  music=bool(payload.get("music")),
                                  logo_path=_logo_path())
        dest = Path(config.OUTPUT_DIR) / f"{job_id}.mp4"
        import shutil; shutil.copy(out, dest)
        _log(job_id, f"Video listo: {total:.1f}s, {dest.name}")
        c = _db(); c.execute("UPDATE jobs SET output_path=? WHERE id=?", (str(dest), job_id)); c.commit(); c.close()
        JOBS[job_id]["output_path"] = str(dest)
        _progress(job_id, 100, "done")
        # Respaldo automático en la nube (si está configurado; nunca rompe el trabajo)
        try:
            ok_b, msg_b = backup_svc.sync_video(JOBS[job_id])
            _log(job_id, f"Respaldo: {msg_b}")
        except Exception as e:
            _log(job_id, f"Respaldo no disponible: {e}")
    except Exception as e:
        _log(job_id, f"ERROR: {e}")
        _progress(job_id, 100, "error")

def _new_job(payload):
    job_id = str(uuid.uuid4())[:8]
    JOBS[job_id] = {"status": "queued", "progress": 0, "log": [], "output_path": None, **payload}
    c = _db(); c.execute("INSERT INTO jobs(id,title,description,type,style,orientation,resolution,voice,status,progress,log) VALUES(?,?,?,?,?,?,?,?,?,?,?)",
                         (job_id, payload["title"], payload["description"], payload["type"], payload["style"],
                          payload["orientation"], payload["resolution"], payload["voice"], "queued", 0, ""))
    c.commit(); c.close()
    threading.Thread(target=run_job, args=(job_id, payload), daemon=True).start()
    return job_id

def _payload_from(d):
    return {"title": d.get("title", "Video sin título"), "description": d.get("description", ""),
            "type": d.get("type", "devocional"), "style": d.get("style", "Neón"),
            "orientation": d.get("orientation", "vertical"), "resolution": d.get("resolution", "480p"),
            "voice": d.get("voice", "es-MX-JorgeNeural"), "scenes": int(d.get("scenes", 3)),
            "character": d.get("character", "predicador"),
            "music": bool(d.get("music")), "intro_outro": bool(d.get("intro_outro")),
            "script": d.get("script")}

@app.route("/")
def index():
    return render_template("index.html", voices=VOICES, styles=config.STYLES, types=config.TYPES,
                           templates=config.TEMPLATES, characters=config.CHARACTERS)

@app.route("/library")
def library():
    c = _db(); rows = c.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall(); c.close()
    jobs = [dict(zip(["id", "title", "description", "type", "style", "orientation", "resolution",
                      "voice", "status", "progress", "log", "output_path", "facebook_id", "created_at"], r)) for r in rows]
    return render_template("library.html", jobs=jobs)

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST" and request.form.get("action") == "login":
        if request.form.get("user") == config.ADMIN_USER and hash_pw(request.form.get("password", "")) == hash_pw(get_setting("admin_password", config.ADMIN_PASSWORD)):
            session["admin"] = True
            return redirect(url_for("admin"))
        return render_template("admin.html", error="Usuario o contraseña incorrectos", logged=False, settings={}, backup={})
    if request.method == "POST" and session.get("admin"):
        for k in ("openrouter_api_key", "openrouter_model", "facebook_page_id", "facebook_page_access_token",
                  "tts_provider", "default_resolution", "default_orientation", "admin_password",
                  "supabase_url", "supabase_key", "studio_url", "watermark_text"):
            if k in request.form and request.form[k] != "":
                set_setting(k, request.form[k])
        try:
            backup_svc.sync_settings()
        except Exception:
            pass
        return redirect(url_for("admin"))
    keys = ("openrouter_api_key", "openrouter_model", "facebook_page_id", "facebook_page_access_token",
            "tts_provider", "default_resolution", "default_orientation", "supabase_url",
            "supabase_key", "studio_url", "watermark_text")
    settings = {k: get_setting(k, "") for k in keys}
    settings["openrouter_model"] = settings["openrouter_model"] or config.OPENROUTER_MODEL
    return render_template("admin.html", logged=session.get("admin", False), settings=settings,
                           error=None, backup=backup_svc.status())

@app.route("/automation", methods=["GET", "POST"])
def automation():
    c = _db()
    if request.method == "POST":
        c.execute("INSERT INTO automation(name,topic,type,style,orientation,resolution,voice,schedule) VALUES(?,?,?,?,?,?,?,?)",
                  (request.form.get("name"), request.form.get("topic"), request.form.get("type", "devocional"),
                   request.form.get("style", "Templo / Devocional"), request.form.get("orientation", "vertical"),
                   request.form.get("resolution", "720p"), request.form.get("voice", "es-MX-JorgeNeural"),
                   request.form.get("schedule", "daily 07:00")))
        c.commit()
    rows = c.execute("SELECT * FROM automation ORDER BY id DESC").fetchall(); c.close()
    return render_template("automation.html", rows=rows, styles=config.STYLES, types=config.TYPES, voices=VOICES)

@app.route("/api/templates")
def api_templates():
    return jsonify(config.TEMPLATES)

@app.route("/api/script", methods=["POST"])
def api_script():
    """Genera solo el guion (para editar escenas antes de renderizar)."""
    d = request.get_json(force=True)
    api_key = get_setting("openrouter_api_key", os.environ.get("OPENROUTER_API_KEY", ""))
    model = get_setting("openrouter_model", config.OPENROUTER_MODEL)
    script = generate_script(api_key, model, d.get("title", "Video"), d.get("description", ""),
                             d.get("type", "devocional"), d.get("style", "Neón"), int(d.get("scenes", 3)))
    return jsonify(script)

@app.route("/api/generate", methods=["POST"])
def api_generate():
    d = request.get_json(force=True)
    return jsonify({"job_id": _new_job(_payload_from(d))})

@app.route("/api/render", methods=["POST"])
def api_render():
    """Renderiza con un guion ya editado por el usuario."""
    d = request.get_json(force=True)
    payload = _payload_from(d)
    payload["script"] = d.get("script")
    if not payload["script"] or not payload["script"].get("scenes"):
        return jsonify({"error": "Falta el guion editado"}), 400
    return jsonify({"job_id": _new_job(payload)})

@app.route("/api/jobs/<job_id>")
def api_job(job_id):
    if job_id in JOBS:
        return jsonify(JOBS[job_id])
    c = _db(); r = c.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone(); c.close()
    if not r:
        return jsonify({"error": "no existe"}), 404
    keys = ["id", "title", "description", "type", "style", "orientation", "resolution", "voice",
            "status", "progress", "log", "output_path", "facebook_id", "created_at"]
    d = dict(zip(keys, r)); d["log"] = (d["log"] or "").split("\n")
    return jsonify(d)

@app.route("/api/jobs/<job_id>/download")
def api_download(job_id):
    c = _db(); r = c.execute("SELECT output_path FROM jobs WHERE id=?", (job_id,)).fetchone(); c.close()
    if not r or not r[0] or not Path(r[0]).exists():
        return jsonify({"error": "video aún no listo"}), 404
    return send_file(r[0], as_attachment=True, download_name=f"{job_id}.mp4", mimetype="video/mp4")

@app.route("/api/publish/facebook", methods=["POST"])
def api_publish():
    d = request.get_json(force=True)
    page_id = get_setting("facebook_page_id", os.environ.get("FACEBOOK_PAGE_ID", ""))
    token = get_setting("facebook_page_access_token", os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", ""))
    c = _db(); r = c.execute("SELECT output_path,title,description FROM jobs WHERE id=?", (d.get("job_id"),)).fetchone(); c.close()
    if not r or not r[0]:
        return jsonify({"ok": False, "message": "Video no encontrado o no listo"}), 404
    ok, msg, vid = publish_video(page_id, token, r[0], r[1], r[2] or "")
    if ok:
        c = _db(); c.execute("UPDATE jobs SET facebook_id=? WHERE id=?", (vid, d.get("job_id"))); c.commit(); c.close()
    return jsonify({"ok": ok, "message": msg, "video_id": vid})

@app.route("/api/test/openrouter", methods=["POST"])
def api_test_or():
    d = request.get_json(force=True, silent=True) or {}
    key = d.get("api_key") or get_setting("openrouter_api_key", "")
    model = d.get("model") or get_setting("openrouter_model", config.OPENROUTER_MODEL)
    ok, msg = or_test(key, model)
    return jsonify({"ok": ok, "message": msg})

@app.route("/api/test/facebook", methods=["POST"])
def api_test_fb():
    d = request.get_json(force=True, silent=True) or {}
    pid = d.get("page_id") or get_setting("facebook_page_id", "")
    tok = d.get("token") or get_setting("facebook_page_access_token", "")
    ok, msg = test_page(pid, tok)
    return jsonify({"ok": ok, "message": msg})

@app.route("/api/test/tts", methods=["POST"])
def api_test_tts():
    d = request.get_json(force=True, silent=True) or {}
    ok, path, dur, prov = synthesize(d.get("text", "Hola, esto es una prueba de voz."), d.get("voice", "es-MX-JorgeNeural"), "jobs/test-tts.mp3")
    return jsonify({"ok": ok, "provider": prov, "duration": dur, "path": path})

@app.route("/api/tts/sample/<voice>")
def api_tts_sample(voice):
    """Muestra de voz: genera un audio corto y lo sirve para escucharlo."""
    ok, path, dur, prov = synthesize("Hola, soy la voz de tu estudio de motion graphics. Así sonaré en tu video.",
                                     voice, "jobs/sample-voice.mp3")
    if not Path(path).exists():
        return jsonify({"error": "no se pudo generar la muestra"}), 500
    return send_file(path, mimetype="audio/mpeg")

@app.route("/api/upload/logo", methods=["POST"])
def api_upload_logo():
    f = request.files.get("logo")
    if not f:
        return jsonify({"ok": False, "message": "No se recibió ningún archivo"}), 400
    dest = Path(config.UPLOADS_DIR) / "logo.png"
    f.save(dest)
    return jsonify({"ok": True, "message": "Logo guardado. Se mostrará en la esquina de los videos."})

# ---- Respaldo ----
@app.route("/api/backup/status")
def api_backup_status():
    return jsonify(backup_svc.status())

@app.route("/api/backup/now", methods=["POST"])
def api_backup_now():
    ok, msg, n = True, "", 0
    c = _db(); rows = c.execute("SELECT * FROM jobs").fetchall(); c.close()
    keys = ["id", "title", "description", "type", "style", "orientation", "resolution", "voice",
            "status", "progress", "log", "output_path", "facebook_id", "created_at"]
    for r in rows:
        job = dict(zip(keys, r)); job["script"] = {}
        ok1, msg1 = backup_svc.sync_video(job)
        if ok1:
            n += 1
        else:
            ok, msg = False, msg1
    ok2, msg2 = backup_svc.sync_settings()
    if n:
        return jsonify({"ok": True, "message": f"Respaldo completado: {n} videos en Supabase. {msg2}"})
    return jsonify({"ok": ok, "message": msg or msg2})

@app.route("/api/backup/export")
def api_backup_export():
    buf = backup_svc.export_local()
    return send_file(buf, as_attachment=True, download_name="respaldo-motion-studio.zip",
                     mimetype="application/zip")

@app.route("/api/backup/import", methods=["POST"])
def api_backup_import():
    f = request.files.get("file")
    if not f:
        return jsonify({"ok": False, "message": "No se recibió ningún archivo"}), 400
    ok, msg, n = backup_svc.import_local(f.read())
    return jsonify({"ok": ok, "message": msg, "count": n})

@app.route("/api/backup/restore")
def api_backup_restore():
    ok, msg, items = backup_svc.restore_list()
    return jsonify({"ok": ok, "message": msg, "videos": items})

@app.route("/api/test/backup", methods=["POST"])
def api_test_backup():
    d = request.get_json(force=True, silent=True) or {}
    ok, msg = backup_svc.test_connection(d.get("url"), d.get("key"))
    return jsonify({"ok": ok, "message": msg})

@app.route("/health")
def health():
    import shutil
    return jsonify({"ok": True, "ffmpeg": bool(shutil.which("ffmpeg")), "jobs": len(JOBS),
                    "backup": backup_svc.status().get("configured", False)})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
