# TEST-LOG v5 — Motion Graphics Studio v5 (remaster)

Fecha: 2026-12-07. Prueba local real en Flask (puerto 5001, `.venv` de v4).

## /health
- `GET /health` → `{"ok": true, "version": "v5", "ffmpeg": true, "jobs": 0, "audios": 0, "backup": false}`
- `GET /` → 200, muestra "Motion Graphics Studio v5" y "Mis proyectos".

## Proyectos (API)
- `POST /api/projects` — título "Prueba v5 devocional", tipo devocional, vertical 480p, personaje predicador, 3 escenas.
  - Proyecto creado: id `9cbe72a4`, guion `local-fallback-no-token` (sin token OpenRouter en la prueba), 3 escenas.
- `GET /api/projects` → 1 proyecto.

## Editar con IA (sin token, editor local)
- "hazlo más animado y pon el personaje robot" → cambios aplicados: personaje cambiado a robot, animación de entrada bounce en todas las escenas. Fuente: `local`.
- "cambia el texto de la escena 2 a «Dios te ama con todo su corazón»" → cambio aplicado: escena 2 con ese texto. Fuente: `local`.
- Verificado con `GET /api/projects`: personaje `robot`, escena 2 con el texto nuevo.

## Video de prueba
- `POST /api/projects/9cbe72a4/generate` → job `3722d6b7`, estado `done`, progreso 100%.
- Log del job: voz `gTTS` en las 3 escenas (edge-tts no disponible en este entorno, gTTS funcionó), duraciones 6.3s / 3.1s / 5.9s, "Video listo: 17.8s" según el log (suma de escenas + pausas 0.5s).
- Archivo: `output/3722d6b7.mp4` — 460 KB (470910 bytes), 480×854 vertical, h264 + aac, 24 fps.
- Duración medida con ffprobe: **14.4 s** (el contenedor recorta con `-shortest` al audio; el log interno suma 17.8 s con pausas). Un poco por encima del objetivo 8–12 s porque las narraciones de prueba eran largas; con escenas más cortas queda en ese rango.
- Fotogramas NO estáticos: diferencia media de píxeles entre fotogramas a 1s/3s/5s/7s/9s: 4.63 / 2.90 / 3.80 / 13.26 (cambia en cada momento: fondo animado, partículas, karaoke y cambio de escena).
- Subtítulos: `jobs/3722d6b7/subtitles.srt` generado (3 entradas con tiempos reales).
- Miniatura: `jobs/3722d6b7/thumbnail.jpg` generada (59 KB).
- Descarga: `GET /api/jobs/3722d6b7/download` → 200, 470910 bytes.

## Qué no se probó en esta pasada
- OpenRouter con token real (no hay token en este entorno; el flujo con token usa el mismo botón Guardar y probar de v4).
- Mi audio propio con silencedetect en v5 (el código es el de v3, sin cambios; la ruta TTS sí se probó).
- Colab: NO se montó (lo hace el agente principal con el navegador, como se pidió).

## Nota
- El video de prueba quedó en `output/3722d6b7.mp4` y `jobs/3722d6b7/` (excluidos del ZIP y de Git por `.gitignore`).
- La base de datos de prueba (`data/studio.db`, con el proyecto de prueba) se limpió antes de empaquetar, para que el ZIP empiece vacío.
