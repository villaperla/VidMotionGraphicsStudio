"""Motion Graphics Studio v5 — Flask app completa.
v5: Proyectos con IA (wizard 5 pasos), Estudio/Editor por escenas,
Editar con IA (OpenRouter o editor local por reglas), render remasterizado
(fondo animado, personaje que habla, karaoke cinético, escenas literales).
v4: OpenRouter corregido, Estudio en 3 pasos, imágenes de muestra.
v4: OpenRouter corregido (guardar/probar token, limpieza de espacios,
formulario anidado que impedía guardar), Estudio en 3 pasos, imágenes de
muestra en las 12 plantillas (generadas con Pillow, sin internet).
v3: MI AUDIO propio (subir antes de crear el video, sincronizado con el
audio real: pausas de 0.5s, detección de silencios, karaoke por reloj de
audio), transcripción gratis, subtítulos SRT, miniatura, imagen de fondo,
transiciones, velocidad, biblioteca de audios, lote y publicación programada.
Se mantiene todo lo de v2: OpenRouter, TTS gratis, Supabase, Facebook, Admin, AIDE.
"""
import os, json, sqlite3, threading, uuid, time
from datetime import datetime
from pathlib import Path
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, session
from dotenv import load_dotenv
load_dotenv()
import config
from storage import init_db, get_setting, set_setting, hash_pw
from services.openrouter import generate_script, test_connection as or_test
from services.tts import synthesize, VOICES
from services.renderer import render_video, render_video_own_audio, probe
from services.facebook import publish_video, test_page, list_videos
from services import backup as backup_svc
from services import own_audio as oa
from services.ai_edit import apply_ai_edit
import copy

app = Flask(__name__)
app.secret_key = config.SECRET_KEY
init_db()
JOBS = {}
AUDIO_DIR = Path(config.UPLOADS_DIR) / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
IMAGE_DIR = Path(config.UPLOADS_DIR) / "images"
IMAGE_DIR.mkdir(parents=True, exist_ok=True)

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

def _get_audio(audio_id):
    c = _db(); r = c.execute("SELECT * FROM audios WHERE id=?", (audio_id,)).fetchone(); c.close()
    if not r:
        return None
    return dict(zip(["id", "filename", "original_name", "path", "duration", "codec", "size", "created_at"], r))

PROJECT_KEYS = ["id","title","description","type","style","orientation","resolution","voice","character","scenes_count","script_json","audio_id","audio_mode","speed","transition","background_image","music","intro_outro","last_job_id","created_at","updated_at"]
def _project_row(r):
    d = dict(zip(PROJECT_KEYS, r))
    try: d["script"] = json.loads(d.get("script_json") or "{}") or {}
    except Exception: d["script"] = {}
    d.pop("script_json", None)
    return d
def _get_project(pid):
    c=_db(); r=c.execute("SELECT * FROM projects WHERE id=?", (pid,)).fetchone(); c.close()
    return _project_row(r) if r else None
def _save_project(p):
    c=_db()
    c.execute("""INSERT INTO projects(id,title,description,type,style,orientation,resolution,voice,character,scenes_count,script_json,audio_id,audio_mode,speed,transition,background_image,music,intro_outro,last_job_id,updated_at)
      VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,datetime('now'))
      ON CONFLICT(id) DO UPDATE SET title=excluded.title,description=excluded.description,type=excluded.type,style=excluded.style,orientation=excluded.orientation,resolution=excluded.resolution,voice=excluded.voice,character=excluded.character,scenes_count=excluded.scenes_count,script_json=excluded.script_json,audio_id=excluded.audio_id,audio_mode=excluded.audio_mode,speed=excluded.speed,transition=excluded.transition,background_image=excluded.background_image,music=excluded.music,intro_outro=excluded.intro_outro,last_job_id=excluded.last_job_id,updated_at=datetime('now')""",
      (p["id"], p.get("title","Proyecto sin título"), p.get("description",""), p.get("type","devocional"), p.get("style","Neón"), p.get("orientation","vertical"), p.get("resolution","480p"), p.get("voice","es-MX-JorgeNeural"), p.get("character","predicador"), int(p.get("scenes_count",3) or 3), json.dumps(p.get("script") or {}, ensure_ascii=False), p.get("audio_id"), p.get("audio_mode","tts"), float(p.get("speed",1.0) or 1.0), p.get("transition","fade"), p.get("background_image"), int(bool(p.get("music"))), int(bool(p.get("intro_outro"))), p.get("last_job_id")))
    c.commit(); c.close()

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
                                     payload.get("type", "devocional"), payload.get("style", "Neón"),
                                     int(payload.get("scenes", 3)))
            _log(job_id, f"Guion listo ({script['source']}): {len(script['scenes'])} escenas.")
            if script.get("openrouter_error"):
                _log(job_id, f"OpenRouter falló, usando guion local: {script['openrouter_error']}")
        JOBS[job_id]["script"] = script
        transition = payload.get("transition", "fade")
        bg_image = payload.get("background_image") or None
        speed = float(payload.get("speed", 1.0) or 1.0)
        audio_mode = payload.get("audio_mode", "tts")
        audio_id = payload.get("audio_id")

        # ---- MI AUDIO: usar el audio propio, sincronizado con su reloj real ----
        if audio_mode == "own" and audio_id:
            audio = _get_audio(audio_id)
            if not audio or not Path(audio["path"]).exists():
                raise RuntimeError("El audio propio elegido ya no existe. Vuelve a subirlo.")
            _log(job_id, f"Mi audio: {audio['original_name']} ({audio['duration']:.1f}s, {audio['codec']}).")
            _progress(job_id, 15, "audio")
            processed = job_dir / "own_processed.mp3"
            ok_p, dur_p = oa.process_audio(audio["path"], processed, speed=speed,
                                           normalize=bool(payload.get("normalize", True)),
                                           trim_silence=bool(payload.get("trim_silence", False)))
            if not ok_p:
                raise RuntimeError("No se pudo procesar tu audio (formato no compatible).")
            _log(job_id, f"Audio procesado: {dur_p:.1f}s (velocidad {speed}x, normalizado).")
            segments, silences, total_a = oa.detect_silences(processed)
            _log(job_id, f"Pausas reales detectadas: {len(silences)} silencios, {len(segments)} frases de voz.")
            # Intro/outro solo en modo TTS; con audio propio el audio manda
            n = len(script["scenes"])
            scene_segs = oa.split_segments(segments, n) if segments else []
            if len(scene_segs) != n or not scene_segs:
                # Sin silencios claros: repartir por duración proporcional al texto
                _log(job_id, "Sin silencios claros: reparto el audio por escenas según el texto.")
                scene_segs = []
                words = [max(1, len(sc.get("narration", "").split())) for sc in script["scenes"]]
                tot_w = sum(words)
                t = 0.0
                for w in words:
                    d = dur_p * w / tot_w
                    scene_segs.append({"start": round(t, 2), "end": round(t + d, 2), "duration": round(d, 2)})
                    t += d
            for i, seg in enumerate(scene_segs):
                _log(job_id, f"Escena {i+1}: audio {seg['start']:.1f}s–{seg['end']:.1f}s — {script['scenes'][i].get('heading','')}")
            _progress(job_id, 30, "rendering")
            _log(job_id, "Renderizando MP4 con tu audio (karaoke por reloj de audio)…")
            out, total, thumb, srt = render_video_own_audio(
                job_dir, script, processed, scene_segs,
                payload.get("orientation", "vertical"), payload.get("resolution", "480p"),
                payload.get("style", "Neón"), fps=24,
                character=payload.get("character", "predicador"),
                music=bool(payload.get("music")), logo_path=_logo_path(),
                transition=transition, background_image=bg_image)
            dest = Path(config.OUTPUT_DIR) / f"{job_id}.mp4"
            import shutil; shutil.copy(out, dest)
            _log(job_id, f"Video listo con tu audio: {total:.1f}s, {dest.name}")
            _log(job_id, f"Subtítulos: {srt} · Miniatura: {thumb}")
            c = _db()
            c.execute("UPDATE jobs SET output_path=?, srt_path=?, thumbnail_path=?, audio_id=?, audio_mode=?, transition=?, speed=? WHERE id=?",
                      (str(dest), str(job_dir / "subtitles.srt"), str(job_dir / "thumbnail.jpg"),
                       audio_id, "own", transition, speed, job_id))
            c.commit(); c.close()
            JOBS[job_id]["output_path"] = str(dest)
            _progress(job_id, 100, "done")
        else:
            # ---- TTS (v1/v2, sin cambios de comportamiento) ----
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
                                      logo_path=_logo_path(), transition=transition,
                                      background_image=bg_image)
            dest = Path(config.OUTPUT_DIR) / f"{job_id}.mp4"
            import shutil; shutil.copy(out, dest)
            _log(job_id, f"Video listo: {total:.1f}s, {dest.name}")
            c = _db()
            c.execute("UPDATE jobs SET output_path=?, srt_path=?, thumbnail_path=?, audio_mode=?, transition=?, speed=? WHERE id=?",
                      (str(dest), str(job_dir / "subtitles.srt"), str(job_dir / "thumbnail.jpg"),
                       "tts", transition, speed, job_id))
            c.commit(); c.close()
            JOBS[job_id]["output_path"] = str(dest)
            _progress(job_id, 100, "done")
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
                         (job_id, payload["title"], payload["description"], payload.get("type", "devocional"),
                          payload.get("style", "Neón"), payload.get("orientation", "vertical"),
                          payload.get("resolution", "480p"), payload.get("voice", ""), "queued", 0, ""))
    c.commit(); c.close()
    threading.Thread(target=run_job, args=(job_id, payload), daemon=True).start()
    return job_id

def _payload_from(d):
    return {"title": d.get("title", "Video sin título"), "description": d.get("description", ""),
            "type": d.get("type", "devocional"), "style": d.get("style", "Neón"),
            "orientation": d.get("orientation", "vertical"), "resolution": d.get("resolution", "480p"),
            "voice": d.get("voice", "es-MX-JorgeNeural"), "scenes": int(d.get("scenes", 3) or 3),
            "character": d.get("character", "predicador"),
            "music": bool(d.get("music")), "intro_outro": bool(d.get("intro_outro")),
            "script": d.get("script"),
            "audio_mode": d.get("audio_mode", "tts"), "audio_id": d.get("audio_id"),
            "transition": d.get("transition", "fade"), "speed": float(d.get("speed", 1.0) or 1.0),
            "normalize": bool(d.get("normalize", True)), "trim_silence": bool(d.get("trim_silence", False)),
            "background_image": d.get("background_image")}

def _scheduler_loop():
    """Publica en Facebook los videos programados cuya hora ya llegó.
    Best-effort: en Render gratis la app duerme, así que puede publicarse
    tarde; en un servidor siempre encendido es puntual."""
    while True:
        try:
            time.sleep(60)
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            c = _db()
            rows = c.execute("SELECT id, job_id, title FROM scheduled WHERE status='pending' AND publish_at<=?", (now,)).fetchall()
            c.close()
            for sid, job_id, title in rows:
                try:
                    page_id = get_setting("facebook_page_id", os.environ.get("FACEBOOK_PAGE_ID", ""))
                    token = get_setting("facebook_page_access_token", os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", ""))
                    c2 = _db(); r = c2.execute("SELECT output_path,title,description FROM jobs WHERE id=?", (job_id,)).fetchone(); c2.close()
                    if not r or not r[0]:
                        raise RuntimeError("Video no encontrado")
                    ok, msg, vid = publish_video(page_id, token, r[0], r[1], r[2] or "")
                    c3 = _db()
                    c3.execute("UPDATE scheduled SET status=?, message=? WHERE id=?",
                               ("done" if ok else "error", msg, sid)); c3.commit(); c3.close()
                except Exception as e:
                    c4 = _db(); c4.execute("UPDATE scheduled SET status=?, message=? WHERE id=?", ("error", str(e), sid)); c4.commit(); c4.close()
        except Exception:
            time.sleep(60)

threading.Thread(target=_scheduler_loop, daemon=True).start()

@app.route("/")
def index():
    c = _db(); audios = c.execute("SELECT * FROM audios ORDER BY created_at DESC").fetchall(); c.close()
    audios = [dict(zip(["id", "filename", "original_name", "path", "duration", "codec", "size", "created_at"], r)) for r in audios]
    c2 = _db(); prows = c2.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall(); c2.close()
    projects = [_project_row(r) for r in prows]
    return render_template("index.html", voices=VOICES, styles=config.STYLES, types=config.TYPES,
                           templates=config.TEMPLATES, characters=config.CHARACTERS, audios=audios, projects=projects)

@app.route("/library")
def library():
    c = _db(); rows = c.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
    audios = c.execute("SELECT * FROM audios ORDER BY created_at DESC").fetchall()
    sched = c.execute("SELECT * FROM scheduled ORDER BY publish_at DESC").fetchall(); c.close()
    jobs = [dict(zip(["id", "title", "description", "type", "style", "orientation", "resolution",
                      "voice", "status", "progress", "log", "output_path", "facebook_id", "created_at"], r)) for r in rows]
    audios = [dict(zip(["id", "filename", "original_name", "path", "duration", "codec", "size", "created_at"], r)) for r in audios]
    sched = [dict(zip(["id", "job_id", "title", "publish_at", "status", "message", "created_at"], r)) for r in sched]
    return render_template("library.html", jobs=jobs, audios=audios, scheduled=sched)

@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST" and request.form.get("action") == "login":
        if request.form.get("user") == config.ADMIN_USER and hash_pw(request.form.get("password", "")) == hash_pw(get_setting("admin_password", config.ADMIN_PASSWORD)):
            session["admin"] = True
            return redirect(url_for("admin"))
        return render_template("admin.html", error="Usuario o contraseña incorrectos", logged=False, settings={}, backup={})
    if request.method == "POST" and session.get("admin"):
        # BUG CORREGIDO (v4): antes se guardaba el valor tal cual (con los
        # espacios que se cuelan al pegar el token -> 401) y el botón
        # "Guardar todo" estaba fuera del formulario por un <form> anidado
        # en la plantilla, así que guardar no hacía nada. Ahora se limpian
        # los valores y el token vacío borra el guardado a propósito.
        for k in ("openrouter_api_key", "openrouter_model", "facebook_page_id", "facebook_page_access_token",
                  "tts_provider", "default_resolution", "default_orientation", "admin_password",
                  "supabase_url", "supabase_key", "studio_url", "watermark_text"):
            if k in request.form:
                v = request.form[k].strip()
                if k == "admin_password":
                    if v:
                        set_setting(k, v)
                else:
                    set_setting(k, v)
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
    _or_key = get_setting("openrouter_api_key", "").strip()
    return render_template("admin.html", logged=session.get("admin", False), settings=settings,
                           error=None, backup=backup_svc.status(),
                           openrouter_configured=bool(_or_key),
                           openrouter_last4=_or_key[-4:] if _or_key else "")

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

# ---- PROYECTOS v5 ----
@app.route("/api/projects")
def api_projects():
    c=_db(); rows=c.execute("SELECT * FROM projects ORDER BY updated_at DESC").fetchall(); c.close()
    return jsonify([_project_row(r) for r in rows])

@app.route("/api/projects", methods=["POST"])
def api_project_create():
    d=request.get_json(force=True)
    pid=str(uuid.uuid4())[:8]
    api_key=get_setting("openrouter_api_key", os.environ.get("OPENROUTER_API_KEY",""))
    model=get_setting("openrouter_model", config.OPENROUTER_MODEL)
    script=generate_script(api_key, model, d.get("title","Proyecto sin título"), d.get("description",""),
                           d.get("type","devocional"), d.get("style","Neón"), int(d.get("scenes",3) or 3))
    proj={"id":pid,"title":d.get("title","Proyecto sin título"),"description":d.get("description",""),
          "type":d.get("type","devocional"),"style":d.get("style","Neón"),
          "orientation":d.get("orientation","vertical"),"resolution":d.get("resolution","480p"),
          "voice":d.get("voice","es-MX-JorgeNeural"),"character":d.get("character","predicador"),
          "scenes_count":int(d.get("scenes",3) or 3),"script":script,
          "audio_id":d.get("audio_id"),"audio_mode":d.get("audio_mode","tts"),
          "speed":float(d.get("speed",1.0) or 1.0),"transition":d.get("transition","fade"),
          "background_image":d.get("background_image"),"music":bool(d.get("music")),"intro_outro":False}
    _save_project(proj)
    return jsonify(proj)

@app.route("/api/projects/<pid>")
def api_project_get(pid):
    p=_get_project(pid)
    return jsonify(p) if p else (jsonify({"error":"proyecto no encontrado"}),404)

@app.route("/api/projects/<pid>", methods=["PUT"])
def api_project_update(pid):
    p=_get_project(pid)
    if not p: return jsonify({"error":"proyecto no encontrado"}),404
    d=request.get_json(force=True)
    for k in ("title","description","type","style","orientation","resolution","voice","character","scenes_count","audio_id","audio_mode","speed","transition","background_image","music","intro_outro","last_job_id"):
        if k in d: p[k]=d[k]
    if "script" in d: p["script"]=d["script"]
    if p.get("script"): p["scenes_count"]=len(p["script"].get("scenes",[])) or p.get("scenes_count",3)
    _save_project(p)
    return jsonify(p)

@app.route("/api/projects/<pid>", methods=["DELETE"])
def api_project_delete(pid):
    c=_db(); c.execute("DELETE FROM projects WHERE id=?", (pid,)); c.commit(); c.close()
    return jsonify({"ok":True})

@app.route("/api/projects/<pid>/duplicate", methods=["POST"])
def api_project_duplicate(pid):
    p=_get_project(pid)
    if not p: return jsonify({"error":"proyecto no encontrado"}),404
    p["id"]=str(uuid.uuid4())[:8]; p["title"]=p["title"]+" (copia)"; p["script"]=copy.deepcopy(p.get("script") or {})
    _save_project(p)
    return jsonify(p)

@app.route("/api/projects/<pid>/ai-edit", methods=["POST"])
def api_project_ai_edit(pid):
    p=_get_project(pid)
    if not p: return jsonify({"error":"proyecto no encontrado"}),404
    d=request.get_json(force=True)
    api_key=get_setting("openrouter_api_key", os.environ.get("OPENROUTER_API_KEY",""))
    model=get_setting("openrouter_model", config.OPENROUTER_MODEL)
    updated, changes, source, error = apply_ai_edit(p, d.get("instruction",""), api_key, model)
    if changes:
        _save_project(updated)
        return jsonify({"ok":True,"changes":changes,"source":source,"project":updated,"note":error or ""})
    return jsonify({"ok":False,"changes":[],"source":source,"error":error or "Sin cambios."})

@app.route("/api/projects/<pid>/generate", methods=["POST"])
def api_project_generate(pid):
    p=_get_project(pid)
    if not p: return jsonify({"error":"proyecto no encontrado"}),404
    payload=_payload_from({"title":p["title"],"description":p["description"],"type":p["type"],"style":p["style"],
        "orientation":p["orientation"],"resolution":p["resolution"],"voice":p["voice"],"scenes":p["scenes_count"],
        "character":p["character"],"music":p["music"],"intro_outro":p["intro_outro"],
        "audio_mode":p["audio_mode"],"audio_id":p["audio_id"],"transition":p["transition"],
        "speed":p["speed"],"background_image":p["background_image"]})
    payload["script"]=p.get("script")
    job_id=_new_job(payload)
    p["last_job_id"]=job_id; _save_project(p)
    return jsonify({"job_id":job_id,"project_id":pid})

@app.route("/api/templates")
def api_templates():
    return jsonify(config.TEMPLATES)

@app.route("/api/script", methods=["POST"])
def api_script():
    d = request.get_json(force=True)
    api_key = get_setting("openrouter_api_key", os.environ.get("OPENROUTER_API_KEY", ""))
    model = get_setting("openrouter_model", config.OPENROUTER_MODEL)
    script = generate_script(api_key, model, d.get("title", "Video"), d.get("description", ""),
                             d.get("type", "devocional"), d.get("style", "Neón"), int(d.get("scenes", 3) or 3))
    return jsonify(script)

@app.route("/api/generate", methods=["POST"])
def api_generate():
    d = request.get_json(force=True)
    return jsonify({"job_id": _new_job(_payload_from(d))})

@app.route("/api/batch", methods=["POST"])
def api_batch():
    """Crea varios videos en cola desde una lista de títulos/descripciones."""
    d = request.get_json(force=True)
    items = d.get("videos") or []
    if not items or len(items) > 10:
        return jsonify({"error": "Envía entre 1 y 10 videos"}), 400
    ids = []
    for item in items:
        base = _payload_from(d)
        base.update({"title": item.get("title", "Video sin título"),
                     "description": item.get("description", ""),
                     "type": item.get("type", base["type"])})
        ids.append(_new_job(base))
    return jsonify({"job_ids": ids, "count": len(ids)})

@app.route("/api/render", methods=["POST"])
def api_render():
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

@app.route("/api/jobs/<job_id>/srt")
def api_srt(job_id):
    p = Path(config.JOBS_DIR) / job_id / "subtitles.srt"
    if not p.exists():
        return jsonify({"error": "subtítulos aún no listos"}), 404
    return send_file(p, as_attachment=True, download_name=f"{job_id}.srt", mimetype="text/plain")

@app.route("/api/jobs/<job_id>/thumbnail")
def api_thumbnail(job_id):
    p = Path(config.JOBS_DIR) / job_id / "thumbnail.jpg"
    if not p.exists():
        return jsonify({"error": "miniatura aún no lista"}), 404
    return send_file(p, mimetype="image/jpeg")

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

@app.route("/api/schedule/facebook", methods=["POST"])
def api_schedule():
    """Programa la publicación de un video en Facebook para una fecha/hora."""
    d = request.get_json(force=True)
    job_id, publish_at = d.get("job_id"), d.get("publish_at", "")
    if not job_id or not publish_at:
        return jsonify({"ok": False, "message": "Falta el video o la fecha/hora"}), 400
    try:
        datetime.strptime(publish_at, "%Y-%m-%d %H:%M")
    except Exception:
        return jsonify({"ok": False, "message": "Fecha inválida. Usa formato AAAA-MM-DD HH:MM"}), 400
    c = _db()
    r = c.execute("SELECT title FROM jobs WHERE id=?", (job_id,)).fetchone()
    if not r:
        c.close(); return jsonify({"ok": False, "message": "Video no encontrado"}), 404
    c.execute("INSERT INTO scheduled(job_id,title,publish_at) VALUES(?,?,?)", (job_id, r[0], publish_at))
    c.commit(); c.close()
    return jsonify({"ok": True, "message": f"Programado para el {publish_at}. Se publicará automáticamente (en Render gratis puede tardar si la app está dormida)."})

# ---- MI AUDIO ----
@app.route("/api/audio/upload", methods=["POST"])
def api_audio_upload():
    f = request.files.get("audio")
    if not f or not f.filename:
        return jsonify({"ok": False, "message": "No se recibió ningún archivo de audio"}), 400
    ext = Path(f.filename).suffix.lower()
    if ext not in oa.ALLOWED_EXT:
        return jsonify({"ok": False, "message": f"Formato no aceptado ({ext}). Sube MP3, WAV, M4A, OGG o FLAC."}), 400
    audio_id = str(uuid.uuid4())[:8]
    dest_dir = AUDIO_DIR / audio_id
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / ("audio" + ext)
    f.save(dest)
    if dest.stat().st_size > oa.MAX_BYTES:
        dest.unlink()
        return jsonify({"ok": False, "message": "El audio es demasiado grande (máximo 100 MB)."}), 400
    info = oa.probe_audio(dest)
    if not info.get("ok"):
        dest.unlink()
        return jsonify({"ok": False, "message": "Ese archivo no es un audio válido. Sube un MP3 o WAV de voz."}), 400
    segments, silences, total = oa.detect_silences(dest)
    peaks = oa.waveform_peaks(dest)
    c = _db()
    c.execute("INSERT INTO audios(id,filename,original_name,path,duration,codec,size) VALUES(?,?,?,?,?,?,?)",
              (audio_id, dest.name, f.filename, str(dest), info["duration"], info["codec"], info["size"]))
    c.commit(); c.close()
    return jsonify({"ok": True, "id": audio_id, "name": f.filename,
                    "duration": round(info["duration"], 1), "codec": info["codec"],
                    "segments": segments, "silences": len(silences),
                    "waveform": peaks,
                    "message": f"Audio listo: {info['duration']:.1f}s, {len(segments)} frases detectadas."})

@app.route("/api/audio/<audio_id>/waveform")
def api_audio_waveform(audio_id):
    a = _get_audio(audio_id)
    if not a:
        return jsonify({"error": "audio no encontrado"}), 404
    return jsonify({"waveform": oa.waveform_peaks(a["path"]), "duration": a["duration"]})

@app.route("/api/audio/<audio_id>/play")
def api_audio_play(audio_id):
    a = _get_audio(audio_id)
    if not a or not Path(a["path"]).exists():
        return jsonify({"error": "audio no encontrado"}), 404
    return send_file(a["path"], mimetype="audio/mpeg")

@app.route("/api/audios")
def api_audios():
    c = _db(); rows = c.execute("SELECT * FROM audios ORDER BY created_at DESC").fetchall(); c.close()
    return jsonify([dict(zip(["id", "filename", "original_name", "path", "duration", "codec", "size", "created_at"], r)) for r in rows])

@app.route("/api/audio/<audio_id>", methods=["DELETE"])
def api_audio_delete(audio_id):
    a = _get_audio(audio_id)
    if a:
        try:
            Path(a["path"]).unlink()
        except Exception:
            pass
    c = _db(); c.execute("DELETE FROM audios WHERE id=?", (audio_id,)); c.commit(); c.close()
    return jsonify({"ok": True, "message": "Audio eliminado de la biblioteca."})

@app.route("/api/audio/<audio_id>/auto-script", methods=["POST"])
def api_audio_auto_script(audio_id):
    """Auto-guion desde MI audio: divide por silencios, transcribe cada
    frase (Google gratis) y devuelve escenas con tiempos reales.
    Si la transcripción falla, devuelve escenas temporizadas con texto
    editable y source='timed-no-transcription' (sin inventar texto)."""
    a = _get_audio(audio_id)
    if not a:
        return jsonify({"error": "audio no encontrado"}), 404
    d = request.get_json(force=True, silent=True) or {}
    n_scenes = int(d.get("scenes", 3) or 3)
    title = d.get("title", "Mi video con mi audio")
    segments, silences, total = oa.detect_silences(a["path"])
    scene_segs = oa.split_segments(segments, n_scenes) if segments else []
    if not scene_segs:
        scene_segs = [{"start": 0.0, "end": round(a["duration"], 2), "duration": round(a["duration"], 2)}]
    texts = oa.transcribe_segments(a["path"], scene_segs)
    scenes, transcribed = [], 0
    for i, seg in enumerate(scene_segs):
        text = (texts[i] if texts else "") or ""
        if text:
            transcribed += 1
        scenes.append({"n": i + 1,
                       "heading": f"Escena {i+1}",
                       "narration": text if text else f"[Escribe aquí lo que dices entre {seg['start']:.1f}s y {seg['end']:.1f}s]",
                       "on_screen": (text[:60] if text else f"Escena {i+1}"),
                       "visual": "Escena sincronizada con tu audio",
                       "start": seg["start"], "end": seg["end"], "duration": seg["duration"]})
    source = "own-audio-transcribed" if transcribed == len(scenes) else (
        "own-audio-partial-transcription" if transcribed else "timed-no-transcription")
    return jsonify({"title": title, "scenes": scenes, "source": source,
                    "audio_id": audio_id, "duration": a["duration"],
                    "transcribed": transcribed, "total_scenes": len(scenes)})

@app.route("/api/upload/logo", methods=["POST"])
def api_upload_logo():
    f = request.files.get("logo")
    if not f:
        return jsonify({"ok": False, "message": "No se recibió ningún archivo"}), 400
    dest = Path(config.UPLOADS_DIR) / "logo.png"
    f.save(dest)
    return jsonify({"ok": True, "message": "Logo guardado. Se mostrará en la esquina de los videos."})

@app.route("/api/upload/image", methods=["POST"])
def api_upload_image():
    """Imagen de fondo propia para las escenas."""
    f = request.files.get("image")
    if not f or not f.filename:
        return jsonify({"ok": False, "message": "No se recibió ninguna imagen"}), 400
    ext = Path(f.filename).suffix.lower()
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        return jsonify({"ok": False, "message": "Sube una imagen JPG o PNG."}), 400
    dest = IMAGE_DIR / (str(uuid.uuid4())[:8] + ext)
    f.save(dest)
    return jsonify({"ok": True, "path": str(dest), "message": "Imagen de fondo guardada."})

@app.route("/api/test/openrouter", methods=["POST"])
def api_test_or():
    d = request.get_json(force=True, silent=True) or {}
    # El test usa el token que el usuario acaba de pegar (body) y si no
    # viene, el guardado. Antes el front enviaba {} y el test siempre leía
    # solo el guardado, por eso "pegaba el token y no le dejaba probar".
    from services.openrouter import clean_key, clean_model
    key = clean_key(d.get("api_key") or get_setting("openrouter_api_key", ""))
    model = clean_model(d.get("model") or get_setting("openrouter_model", config.OPENROUTER_MODEL))
    ok, msg = or_test(key, model)
    return jsonify({"ok": ok, "message": msg, "model": model})

@app.route("/api/admin/openrouter-status")
def api_or_status():
    """¿Hay token guardado? Solo devuelve si está configurado y sus últimos 4 caracteres."""
    key = get_setting("openrouter_api_key", "").strip()
    return jsonify({"configured": bool(key), "last4": key[-4:] if key else "",
                    "model": get_setting("openrouter_model", config.OPENROUTER_MODEL) or config.OPENROUTER_MODEL})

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
    ok, path, dur, prov = synthesize("Hola, soy la voz de tu estudio de motion graphics. Así sonaré en tu video.",
                                     voice, "jobs/sample-voice.mp3")
    if not Path(path).exists():
        return jsonify({"error": "no se pudo generar la muestra"}), 500
    return send_file(path, mimetype="audio/mpeg")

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
    c = _db(); na = c.execute("SELECT COUNT(*) FROM audios").fetchone()[0]; c.close()
    return jsonify({"ok": True, "version": "v5", "ffmpeg": bool(shutil.which("ffmpeg")), "jobs": len(JOBS),
                    "audios": na, "backup": backup_svc.status().get("configured", False)})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
