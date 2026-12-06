# TEST-LOG v3 — Motion Graphics Studio (2026-12-06)

## Entorno
- Python 3.12.3, Flask 3.0.3, Pillow 10.4.0, ffmpeg/ffprobe 8.1.2 (sistema),
  imageio-ffmpeg 0.5.1, SpeechRecognition 3.14.3 (nuevo en requirements.txt).
- `pip install -r requirements.txt` en venv: OK, imports OK (`import app` OK).
- Sin faster-whisper / whisper instalados (modelos de cientos de MB, no
  viables en Render gratis): la transcripción usa SpeechRecognition +
  Google Web Speech (gratis, sin clave), probada y funcionando.

## Pruebas web
1. **Páginas:** `GET /`, `/library`, `/admin` → 200. `GET /health` →
   `{"audios":0,"backup":false,"ffmpeg":true,"jobs":0,"ok":true}`.

## Pruebas MI AUDIO (lo principal)
Audio de prueba: narración real en español creada con gTTS (2 frases con
0.5s de silencio real entre ellas), re-codificado a MP3 limpio,
`/tmp/test-audio.mp3`, 9.57s. Copia guardada como `output/sample-audio-v3.mp3`.
2. **Subida:** `POST /api/audio/upload` (mi-narracion.mp3) → ok, 9.6s,
   codec mp3, **2 frases detectadas por silencedetect: 0.0–3.97s y
   5.05–9.12s**, 2 silencios, waveform de 120 picos.
3. **Auto-guion:** `POST /api/audio/<id>/auto-script` (2 escenas) →
   `source: "own-audio-transcribed"`, **transcribed 2/2**:
   - Escena 1 (0.0–3.97s): "hola este es un vídeo devocional con mi propia voz"
   - Escena 2 (5.05–9.12s): "tu cuerpo es templo del Espíritu Santo cuídalo cada día"
   Transcripción exacta del audio real, sin inventar texto.
4. **Video CON mi audio:** job `5e8e5ecf` → `done`, 100%. Log:
   `Mi audio: mi-narracion.mp3 (9.6s, mp3)`, `Audio procesado: 9.6s
   (velocidad 1.0x, normalizado)`, `Pausas reales detectadas: 2 silencios,
   2 frases de voz`, `Escena 1: audio 0.0s–4.0s`, `Escena 2: audio 5.0s–9.1s`.
   **ffprobe: `output/sample-video-v3.mp4`, 480×854 vertical, h264 + aac,
   duración 8.54s, 224.091 bytes.** La duración es la suma de las frases
   de voz (3.97+4.07=8.04s) + 0.5s de pausa entre escenas: el silencio
   largo entre frases se recorta a 0.5s, según la preferencia del usuario.
   El audio del MP4 ES su voz (mismas palabras, mismo orden).
   Descarga MP4 → 200, 224.091 bytes. SRT → 200 (2 entradas con tiempos
   medidos 00:00:00,000–00:00:03,980 y 00:00:04,480–00:00:08,560).
   Miniatura → 200, 1280×720.
5. **Velocidad 1.25× con mi audio:** job `16392a8d` → `done`. MP4 7.29s
   (más corto que 8.54s a 1×, como corresponde). Sin errores.
6. **Archivo no audio:** `POST /api/audio/upload` con `.txt` →
   `{"ok": false, "message": "Formato no aceptado (.txt). Sube MP3, WAV,
   M4A, OGG o FLAC."}` — error claro, sin crash.
7. **Biblioteca de audios:** `GET /api/audios` lista el audio subido;
   `GET /api/audio/<id>/waveform` devuelve 120 picos y duración 9.572s.
8. **Imagen de fondo:** `POST /api/upload/image` (JPG) → ok, path guardado.

## Pruebas de que no se rompió v1/v2
9. **Video TTS (sin mi audio):** job `3cf24d78` → `done`, 100%.
   MP4 horizontal 480p, video+audio, duración 10.25s, transición slide.
10. **Lote:** `POST /api/batch` con 2 videos → `{"count":2,
    "job_ids":["851b6a1c","3fe71c4e"]}`; ambos llegaron a `done` 100%.
11. **Programar Facebook:** `POST /api/schedule/facebook`
    (2099-01-01 07:00) → ok, mensaje claro. Fecha inválida ("ayer") →
    ok:false, "Fecha inválida. Usa formato AAAA-MM-DD HH:MM".
12. **Respaldo sin claves (v2, sin cambios):** backup no configurado,
    mensaje claro, sin crash (el trabajo de mi audio lo registró en el log).

## Muestra
- `output/sample-video-v3.mp4` — video con MI AUDIO (480×854, 8.5s, h264+aac).
- `output/sample-audio-v3.mp3` — el audio de prueba usado (9.6s, tu voz de prueba).
- `output/sample-video.mp4` — muestra v2 (TTS) que se conserva.

## Límites honestos (v3)
- La transcripción usa Google Web Speech gratis: necesita internet, funciona
  mejor con voz clara y pausas; si falla un segmento, esa escena queda con
  texto editable y source `timed-no-transcription` (nunca se inventa texto).
- No hay faster-whisper local: en Render gratis no cabe el modelo.
- El programador de Facebook es best-effort: Render gratis duerme la app,
  así que una publicación programada puede salir tarde; en un servidor
  siempre encendido es puntual. No se probó publicar con una Página real.
- Audio máx. 100 MB; videos largos con audio propio tardan lo que tarde
  ffmpeg (480p recomendado en Render gratis).
