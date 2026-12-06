# TEST-LOG — Motion Graphics Studio (2026-12-06)

## Entorno
- Python 3.12.3, Flask 3.0.3, Pillow 10.4.0, ffmpeg 8.1.2 (sistema), imageio-ffmpeg 0.5.1 (respaldo en Render).
- `pip install -r requirements.txt` en venv: OK, imports OK.

## Pruebas
1. **Health:** `GET /health` → `{"ffmpeg": true, "jobs": 0, "ok": true}`. `GET /` → 200, HTML del Estudio.
2. **Generar video sin token OpenRouter (fallback local):**
   - POST `/api/generate` — título "Prueba Templo", devocional, estilo Templo/Devocional, vertical 480p, 2 escenas, voz es-MX-JorgeNeural.
   - Job `a44fd88e` → status `done`, progress 100.
   - Log: guion local-fallback-no-token, 2 escenas; Escena 1 voz gtts 6.3s; Escena 2 voz gtts 6.8s; "Video listo: 14.6s".
   - **MP4 verificado con ffprobe:** `output/a44fd88e.mp4`, 238.301 bytes, **480×854 vertical, h264 + aac, duración 12,314 s** (la duración ffprobe es la del audio concatenado; el total calculado con pausas era 14,6 s).
   - `GET /api/jobs/<id>/download` → 200, 238.301 bytes. Biblioteca muestra "Prueba Templo". Admin y Automatización cargan 200.
3. **OpenRouter con token falso:** POST `/api/test/openrouter` con `sk-or-fake` → `{"ok": false, "message": "Error de conexión: … Read timed out"}`. No se rompe la app; el generador usa el guion local.
4. **Facebook con token falso:** POST `/api/test/facebook` con page_id 123 / token fake → `{"ok": false, "message": "Facebook 400: Invalid OAuth access token"}`. Error claro, sin crash. **No se probó con una Página real — el usuario debe poner su Page ID y Page Access Token.**
5. **TTS en esta VM:** edge-tts falla por el proxy de la VM (SSL WRONG_VERSION_NUMBER en speech.platform.bing.com) y tras 15 s de límite pasa a gTTS, que sí funciona (14 KB por escena). En internet normal edge-tts es la voz principal. El código tiene ese límite para no colgar el trabajo.
6. **Bug encontrado y corregido:** `renderer.py` usaba `proc.communicate()` después de cerrar stdin → "flush of closed file". Corregido a `stderr.read() + wait()`. El retest posterior llegó a `done`.

## Muestra
- `output/sample-video.mp4` es copia del video de prueba (480×854, 12,3 s, h264+aac).
