# 🎬 Motion Graphics Studio v5 — REMASTER

## Novedades de la v5 (vs v4)
- **📁 Proyectos con IA:** la página principal es la lista de proyectos (crear, abrir, duplicar, eliminar). Cada proyecto guarda título, descripción, guion, formato, audio, plantilla, estilo y presentador en SQLite local (`data/studio.db`, tabla `projects`).
- **🧭 Wizard en 5 pasos:** 1 Idea (título + descripción, la IA propone el guion), 2 Formato (vertical 9:16 / horizontal 16:9 / cuadrado 1:1, 480p/720p/1080p), 3 Audio (tu MP3/WAV, grabar nota de voz, o TTS gratis; onda y duración; sincronización por pausas reales), 4 Plantilla y estilo (las 12 plantillas v4 con imagen) + personaje presentador, 5 Revisar → entra al Estudio. Se puede volver atrás sin perder nada.
- **🎬 Estudio / Editor:** editor visual por escenas (texto, título, texto en pantalla, animación de entrada por escena), karaoke frase por frase, botón Generar video con progreso real.
- **✨ Editar con IA:** caja "Editar con IA — describe qué quieres cambiar". Con token OpenRouter, la IA interpreta el cambio y devuelve operaciones validadas; sin token, un editor local por reglas aplica cambios reales (texto, estilo, velocidad, personaje, animación, añadir/quitar escena). Siempre muestra qué cambió; nunca inventa un cambio no aplicado.
- **🎨 Render remasterizado:** fondo degradado animado + partículas en movimiento, zoom Ken Burns, lower-thirds, karaoke cinético palabra por palabra (la palabra actual crece y se pone dorada), transiciones, y personajes presentadores que hablan: boca que se abre/cierra al hablar, parpadeo y gestos con el brazo. Escenas literales ampliadas: mesa, libro/Biblia, sol, iglesia, corazón, cruz, pan/comida, agua, fuego, flor, balón, música, regalo, casa, estrella y manos/oración se dibujan según lo que dice la narración.
- Se mantiene todo lo de v3/v4: mi audio con silencedetect y pausas 0.5s, karaoke con tiempos reales, .srt, miniatura, imagen de fondo propia, velocidad, lotes, Administración con OpenRouter (botón único Guardar y probar, sin token en el código), respaldo Supabase opcional y publicación programada en Facebook.

## Límites honestos de v5
- Los personajes son dibujados animados (Pillow), no video real de personas: hablan con boca, parpadeo y gestos, pero no son actores reales.
- Editar con IA sin token solo entiende instrucciones concretas por reglas (ver ejemplos en el Estudio); con token, OpenRouter interpreta cambios más libres, pero solo se aplican operaciones validadas.
- Render gratis / Colab: usa 480p/720p para pruebas; 1080p solo para videos cortos.

# 🎬 Motion Graphics Studio v5 — REMASTER + MI AUDIO

## Novedades de la v4 (vs v3)
- **🔑 OpenRouter corregido:** había un `<form>` anidado en Administración que cerraba el formulario principal antes del botón "Guardar todo" (guardar no hacía nada), y el botón "Probar" enviaba un cuerpo vacío sin el token pegado (siempre decía que faltaba el token). Ahora: un solo formulario, botón "Guardar y probar", el test usa el token escrito, los tokens se limpian de espacios al guardar, y los errores son claros (401 token inválido, 402 sin créditos, 404 modelo no existe). Estado visible: "Token guardado (…XXXX)" o "Sin token".
- **🧭 Estudio en 3 pasos:** 1) Título + descripción, 2) plantilla y estilo, 3) crea el video. El video se crea siempre: con OpenRouter si el token es válido, con guion local si no lo hay.
- **🖼️ Imágenes de muestra:** cada una de las 12 plantillas tiene su imagen en `static/img/templates/<id>.jpg`, generada con Pillow (sin internet). Si faltan, la app las regenera sola al arrancar (`tools/make_template_images.py`).
- **Modelo OpenRouter:** campo con lista de modelos recomendados, por defecto `openai/gpt-4o-mini`.

## Novedades de la v3 (vs v2)

Web moderna en **Python + Flask** para crear videos motion graphics de todo
tipo: devocional, noticia, promo, historia, motivacional, tutorial, música,
cumpleaños, negocio, educativo, deportes y cocina. Animados, dinámicos y
profesionales, en móvil y en computador. La IA escribe el guion, una voz
gratis lo narra, ffmpeg lo renderiza en MP4 y, si quieres, se publica en tu
Página de Facebook. Con Administración, Biblioteca, Automatización y
**respaldo en Supabase (gratis)**. Incluye el proyecto **AIDE** para compilar
la APK que abre tu Studio en el teléfono.

## Novedades de la v3 (vs v2)
- **🎙️ MI AUDIO (lo principal):** antes de crear el video sube tu propia
  narración (MP3, WAV, M4A, OGG, FLAC, máx. 100 MB) o graba una nota de voz
  con el micrófono del teléfono. El video usa TU voz, no TTS.
- **Sincronización con tu audio real:** mide el audio con ffprobe y detecta
  tus pausas reales con `silencedetect` (pausas de 0.5s entre escenas, como
  tu video devocional). Cada escena muestra sus tiempos reales
  (inicio–fin) y el karaoke palabra por palabra sigue el reloj del audio.
- **Auto-guion desde mi audio:** divide tu audio por silencios y lo
  **transcribe de verdad** (SpeechRecognition + Google Web Speech, gratis,
  sin clave). Si no se puede transcribir, crea escenas temporizadas con
  texto editable — nunca inventa texto.
- **Procesado de audio:** normalización de volumen (loudnorm), velocidad
  0.75×/1×/1.25× sin cambiar el tono (atempo), quitar silencio del
  inicio/fin (opcional), fundido de entrada/salida.
- **Forma de onda** de tu audio en el Estudio (120 picos), reproductor,
  biblioteca de audios guardados para reutilizarlos en otros videos.
- **Subtítulos .srt** generados con los tiempos medidos + **miniatura
  1280×720** automática en cada video (descargables junto al MP4).
- **Imagen de fondo propia** (sube una foto y las escenas se dibujan sobre
  ella, oscurecida para que se lea el texto).
- **Transiciones** a elegir: fundido, deslizante o zoom (Ken Burns).
- **Lote:** crea hasta 10 videos en cola de una vez, desde una lista de títulos.
- **Publicación programada en Facebook:** elige fecha/hora y la app lo
  publica sola (hilo programador; en Render gratis es best-effort porque la
  app duerme — en un servidor siempre encendido es puntual).
- Se mantiene todo lo de v2: 12 plantillas, 14 estilos, 6 personajes,
  editor de escenas, Supabase, Facebook, Admin, AIDE.

## Novedades de la v2 (vs v1)
- **12 plantillas** listas (toca una y se rellena todo el formulario).
- **14 estilos** (Neón, Retro, Cyberpunk, Acuarela, Pizarra, 3D, Papel…) y
  **6 personajes dibujados** (predicador, maestro, niño, robot, mujer, anciano).
- **Editor de escenas:** genera el guion, edita cada escena y luego renderiza.
- **Vista previa de voz** (escucha la voz antes de crear el video).
- **Música de fondo** (tono ambiental suave) e **intro/outro** automáticos.
- **Subida de logo** (marca de agua en la esquina del video).
- **Respaldo:** Supabase gratis (Postgres SQL) + exportar/importar ZIP local.
  Guía completa en `README-BACKUP.md`.
- **Diseño nuevo:** oscuro, glassmorphism, móvil primero, responsive.
- **App Android con AIDE** en `android-aide/` (ver `android-aide/README-AIDE.md`):
  splash con logo, “Despertando el servidor…”, reintentos hasta que Render
  despierta, WebView, descargas de MP4. Cambias solo la URL.

## Cómo usar MI AUDIO (v3, paso a paso)
1. En el Estudio, en **“🎙️ Mi audio”**, arrastra tu MP3/WAV o toca para elegirlo. También puedes pulsar **“Grabar nota de voz”** y hablarle al micrófono.
2. Verás el reproductor, la duración, las frases detectadas y la forma de onda. Pulsa **“Auto-guion desde mi audio”** para transcribirlo y crear las escenas con sus tiempos reales (o escribe tu guion y usa **“Editar escenas”**).
3. Elige **“Usar MI audio”** en “Voz del video” (se activa solo al subir uno). Ajusta velocidad, normalización, transición e imagen de fondo si quieres.
4. Crea el video. En el registro verás cada escena con sus segundos reales (`Escena 1: audio 0.0s–4.0s`). Descarga el MP4, los subtítulos .srt y la miniatura.
5. Tus audios quedan guardados en **Biblioteca → Mis audios** para usarlos en otros videos sin volver a subirlos.

Límites de Mi audio: máx. 100 MB por archivo; la transcripción es por
segmentos con Google Web Speech (gratis, sin clave; necesita internet y
funciona mejor con audio claro y pausas entre frases). El video dura la
suma de tus frases de voz + 0.5s de pausa entre escenas (el silencio largo
entre frases se recorta a 0.5s, como pediste en tu video devocional).

## Qué hace
- **Estudio:** título, descripción detallada, tipo, estilo, personaje,
  orientación (Vertical 9:16, Horizontal 16:9, Cuadrado 1:1), resolución
  (480p, 720p, 1080p), voz en español, nº de escenas, música, intro/outro.
- **IA con OpenRouter:** en Administración pegas **tu token** (`sk-or-v1-…`)
  y eliges el modelo (por defecto `openai/gpt-4o-mini`). Sin token, la app
  sigue funcionando con un guion local de respaldo.
- **Voz gratis, sin clave:** `edge-tts` como principal y `gTTS` como respaldo.
  Pausas de 0,5 s entre escenas. Botón para escuchar la voz.
- **Render MP4 real:** Pillow dibuja cada escena (personaje, mesa literal si
  se menciona, fondo con zoom Ken Burns, karaoke palabra por palabra, barra
  de progreso) y ffmpeg lo codifica en H.264 + AAC a 24 fps.
- **Facebook:** en Administración pones tu Page ID y Page Access Token.
  Desde la Biblioteca o el Estudio publicas el MP4 en tu Página.
- **Automatización:** crea trabajos (ej. devocional diario) con tema, estilo y horario.
- **Administración:** login `admin` / `admin123` (¡cámbialo!), prueba de
  conexión OpenRouter, de Página de Facebook y de Supabase.

## Correr en local
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # opcional, pega tus tokens
python app.py          # abre http://127.0.0.1:5000
```

## Desplegar en Render (gratis)
1. Sube este proyecto a GitHub (o usa el ZIP).
2. En https://render.com → New → Web Service → conecta tu repo.
3. Render detecta `render.yaml`: Python 3.12, `pip install -r requirements.txt`, `gunicorn app:app`.
4. En Environment pon: `OPENROUTER_API_KEY` (opcional), `FACEBOOK_PAGE_ID`,
   `FACEBOOK_PAGE_ACCESS_TOKEN`, `SUPABASE_URL`, `SUPABASE_KEY`,
   `ADMIN_PASSWORD` (cambia `admin123`), `SECRET_KEY`.
5. Despliega. La URL será `https://tu-app.onrender.com`.
6. **Respaldo:** sigue `README-BACKUP.md` (cuenta gratis en Supabase,
   ejecuta `sql/supabase_schema.sql`, pega URL + service_role key en Admin).

**ffmpeg en Render gratis:** Render no instala ffmpeg por apt. Esta app usa
el ffmpeg del sistema si existe y, si no, `imageio-ffmpeg`, que trae un
binario estático dentro del paquete Python.

## App Android con AIDE
Ver `android-aide/README-AIDE.md`. Resumen: cambia la URL en
`android-aide/app/src/main/assets/config.json` y en
`android-aide/app/src/main/res/values/strings.xml` por tu URL de Render,
abre `android-aide/` en AIDE, compila e instala. La app muestra el logo y
“Despertando el servidor…” hasta que Render responde.

## Conectar Facebook
1. Crea una app en https://developers.facebook.com → añade Graph API.
2. En https://developers.facebook.com/tools/explorer/ elige tu Página,
   permisos `pages_manage_posts` y `pages_read_engagement`, genera un Page
   Access Token (mejor de larga duración).
3. Pégalo en Administración → Probar página. Luego publica desde Biblioteca.

## Límites honestos
- Render gratis duerme tras inactividad (la app Android lo espera y reintenta)
  y tiene poca RAM/CPU: usa 480p/720p para pruebas y 1080p solo para videos cortos.
- Render gratis borra `data/` y `output/` al redesplegar: usa el respaldo
  local (ZIP) y Supabase. Descarga el ZIP local cada semana.
- Supabase gratis: 500 MB, 2 proyectos, se pausa tras 1 semana sin actividad.
- TTS gratis (edge-tts) tiene límites de uso; si falla, la app usa gTTS y,
  en último caso, silencio con la duración estimada.
- Facebook: videos hasta ~1 GB / 20 min en subida simple.
- Los trabajos corren en hilos en el mismo proceso (sin Celery/Redis),
  pensado para uso personal en Render gratis.
- La APK no se compiló en esta VM (se validaron Java y XML); se construye en AIDE.
- Nunca subas tu `.env` con tokens reales a GitHub.

## Estructura
```
app.py  config.py  storage.py  services/{openrouter,tts,renderer,facebook,backup}.py
sql/supabase_schema.sql  README-BACKUP.md
templates/{base,index,library,admin,automation}.html  static/{css,js,img}
android-aide/  (proyecto AIDE: Java + WebView + splash)
render.yaml  Procfile  Dockerfile  requirements.txt  README.md
```
