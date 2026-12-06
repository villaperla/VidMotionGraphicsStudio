# TEST-LOG v2 — Motion Graphics Studio (2026-12-06)

## Entorno
- Python 3.12.3, Flask 3.0.3, Pillow 10.4.0, ffmpeg 8.1.2 (sistema), imageio-ffmpeg 0.5.1.
- `pip install -r requirements.txt` en venv: OK, imports OK.

## Pruebas web
1. **Páginas:** `GET /`, `/library`, `/admin`, `/automation` → 200. `GET /health` → `{"backup": false, "ffmpeg": true, "jobs": 0, "ok": true}`.
2. **Plantillas:** `GET /api/templates` → 12 plantillas (devocional, noticia, promo, historia, motivacional, tutorial, música, cumpleaños, negocio, educativo, deportes, cocina).
3. **Guion + editor de escenas:** `POST /api/script` (devocional, Retro, 2 escenas) → guion local-fallback, 2 escenas. Se editó la narración de la escena 1 y se renderizó con `POST /api/render` (personaje robot, música de fondo, intro/outro, vertical 480p).
4. **Video v2:** job `d688308a` → `done`, 100%. Log: 4 escenas (intro + 2 + outro), voces gTTS (edge-tts falló por el proxy de la VM, como en v1), "Video listo: 22.2s". **ffprobe: `output/sample-video.mp4`, 480×854 vertical, h264 + aac, duración 21,17 s, 361.439 bytes.** `GET /api/jobs/<id>/download` → 200, 361.439 bytes.
5. **Respaldo sin claves:** `GET /api/backup/status` → `{"configured": false, "message": "Backup en la nube no configurado…"}`. `GET /api/backup/export` → 200, ZIP con `studio.db` + `videos.json` + README. `GET /api/backup/restore` → ok:false, mensaje claro, sin crash. `POST /api/test/backup` sin claves → ok:false, "Falta la URL o la clave de Supabase". El trabajo terminó con el log "Respaldo: Backup en la nube no configurado…" sin romperse.
6. **OpenRouter / Facebook con tokens falsos (v1, sin cambios):** error claro, sin crash. No probado con Página real ni con token real.

## Pruebas AIDE (android-aide/)
- XML bien formado (parser Python): AndroidManifest.xml, activity_splash.xml, activity_main.xml, strings.xml → OK. `assets/config.json` válido, `studio_url` presente.
- Java: primer intento falló solo por codificación US-ASCII de la VM (acentos en español). Corregido con `encoding = 'UTF-8'` en `app/build.gradle`. Segundo intento: faltaba la clase `R` generada (normal con javac directo). Con `aapt2` 35.0.0 (compile + link, con copia temporal del manifiesto con atributo `package`, porque Gradle usa `namespace`) se generó `R.java` y **javac -encoding UTF-8 compiló los 3 Java sin errores**: MainActivity, SplashActivity, WakeUpHelper (+ R).
- **La APK NO se construyó en esta VM** (no hay Gradle/Android Studio aquí); se construye en AIDE, como documenta README-AIDE.md.

## Muestra
- `output/sample-video.mp4` es copia del video de prueba v2 (480×854, 21,2 s, h264+aac, robot, estilo Retro, música + intro/outro).

## Cambios vs v1 (resumen)
- 12 plantillas, 14 estilos, 6 personajes, editor de escenas, vista previa de voz, música de fondo, intro/outro, subida de logo, diseño responsive nuevo, respaldo Supabase + export/import local, proyecto AIDE con splash y despertar de Render.
