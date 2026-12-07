import os
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
JOBS_DIR = BASE_DIR / "jobs"
OUTPUT_DIR = BASE_DIR / "output"
UPLOADS_DIR = BASE_DIR / "uploads"
for d in (DATA_DIR, JOBS_DIR, OUTPUT_DIR, UPLOADS_DIR):
    d.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "studio.db"
SECRET_KEY = os.environ.get("SECRET_KEY", "cambia-esta-clave-en-produccion")
ADMIN_USER = os.environ.get("ADMIN_USER", "admin")
# Contraseña por defecto: admin123 — cámbiala en Admin o con ADMIN_PASSWORD
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL", "openai/gpt-4o-mini")
OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
FACEBOOK_PAGE_ID = os.environ.get("FACEBOOK_PAGE_ID", "")
FACEBOOK_PAGE_ACCESS_TOKEN = os.environ.get("FACEBOOK_PAGE_ACCESS_TOKEN", "")
FACEBOOK_API_VERSION = "v19.0"
# Respaldo en la nube (Supabase, gratis) — se configura en Admin o por variables
SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_KEY = os.environ.get("SUPABASE_KEY", "")
STUDIO_URL = os.environ.get("STUDIO_URL", "")
RESOLUTIONS = {"480p": (854, 480), "720p": (1280, 720), "1080p": (1920, 1080)}
ORIENTATIONS = {"vertical": "9:16", "horizontal": "16:9", "cuadrado": "1:1"}
SPANISH_VOICES = [
    ("es-ES-AlvaroNeural", "Álvaro (España, masculino)"),
    ("es-ES-ElviraNeural", "Elvira (España, femenino)"),
    ("es-MX-JorgeNeural", "Jorge (México, masculino)"),
    ("es-MX-DaliaNeural", "Dalia (México, femenino)"),
    ("es-US-AlonsoNeural", "Alonso (EE. UU., masculino)"),
    ("es-US-PalomaNeural", "Paloma (EE. UU., femenino)"),
    ("es-AR-TomasNeural", "Tomás (Argentina, masculino)"),
    ("es-CO-GonzaloNeural", "Gonzalo (Colombia, masculino)"),
    ("es-CL-CatalinaNeural", "Catalina (Chile, femenino)"),
]
STYLES = ["Neón", "Minimal", "Cinematográfico", "Dibujos", "Templo / Devocional",
          "Corporativo", "Motivacional", "Infantil",
          "Retro", "Cyberpunk", "Acuarela", "Pizarra", "3D", "Papel"]
TYPES = ["devocional", "educativo", "promocional", "historia", "motivacional",
         "noticia", "tutorial", "música", "cumpleaños", "negocio", "deportes", "cocina"]
CHARACTERS = [
    ("predicador", "Predicador (toga y barba)"),
    ("maestro", "Maestro (gafas y libro)"),
    ("nino", "Niño (gorra)"),
    ("robot", "Robot"),
    ("mujer", "Mujer (pelo largo)"),
    ("anciano", "Anciano (barba blanca y bastón)"),
    ("ninguno", "Sin personaje"),
]
# 12 plantillas listas para usar
TEMPLATES = [
    {"id": "devocional", "image": "/static/img/templates/devocional.jpg", "name": "Devocional diario", "emoji": "🙏", "type": "devocional",
     "style": "Templo / Devocional", "orientation": "vertical", "resolution": "720p",
     "voice": "es-MX-JorgeNeural", "scenes": 4,
     "description": "Un mensaje corto de fe para empezar el día: una pregunta, un versículo y una decisión práctica."},
    {"id": "noticia", "image": "/static/img/templates/noticia.jpg", "name": "Noticia rápida", "emoji": "📰", "type": "noticia",
     "style": "Minimal", "orientation": "horizontal", "resolution": "720p",
     "voice": "es-ES-AlvaroNeural", "scenes": 3,
     "description": "Resume una noticia en 3 escenas: qué pasó, por qué importa y qué sigue."},
    {"id": "promo", "image": "/static/img/templates/promo.jpg", "name": "Promo de negocio", "emoji": "🚀", "type": "promocional",
     "style": "Corporativo", "orientation": "vertical", "resolution": "720p",
     "voice": "es-MX-DaliaNeural", "scenes": 3,
     "description": "Presenta tu producto o servicio: el problema, la solución y la llamada a la acción."},
    {"id": "historia", "image": "/static/img/templates/historia.jpg", "name": "Historia bíblica", "emoji": "📖", "type": "historia",
     "style": "Cinematográfico", "orientation": "horizontal", "resolution": "1080p",
     "voice": "es-ES-ElviraNeural", "scenes": 5,
     "description": "Cuenta una historia bíblica escena por escena, con personajes y moraleja final."},
    {"id": "motivacional", "image": "/static/img/templates/motivacional.jpg", "name": "Motivacional", "emoji": "🔥", "type": "motivacional",
     "style": "Motivacional", "orientation": "vertical", "resolution": "720p",
     "voice": "es-US-AlonsoNeural", "scenes": 3,
     "description": "Frases fuertes para animar: el reto, la verdad y el paso de hoy."},
    {"id": "tutorial", "image": "/static/img/templates/tutorial.jpg", "name": "Tutorial paso a paso", "emoji": "🎓", "type": "tutorial",
     "style": "Pizarra", "orientation": "horizontal", "resolution": "720p",
     "voice": "es-MX-JorgeNeural", "scenes": 4,
     "description": "Enseña algo en pasos claros: qué necesitas, paso 1, paso 2 y resultado."},
    {"id": "musica", "image": "/static/img/templates/musica.jpg", "name": "Video musical", "emoji": "🎵", "type": "música",
     "style": "Neón", "orientation": "vertical", "resolution": "720p",
     "voice": "es-MX-DaliaNeural", "scenes": 3,
     "description": "Letra o mensaje con ritmo: estrofa, estribillo y cierre con música de fondo."},
    {"id": "cumpleanos", "image": "/static/img/templates/cumpleanos.jpg", "name": "Cumpleaños", "emoji": "🎂", "type": "cumpleaños",
     "style": "Infantil", "orientation": "vertical", "resolution": "720p",
     "voice": "es-ES-ElviraNeural", "scenes": 3,
     "description": "Felicitación animada: saludo, buenos deseos y ¡feliz cumpleaños!"},
    {"id": "negocio", "image": "/static/img/templates/negocio.jpg", "name": "Negocio / Ventas", "emoji": "💼", "type": "negocio",
     "style": "Cyberpunk", "orientation": "horizontal", "resolution": "720p",
     "voice": "es-CO-GonzaloNeural", "scenes": 3,
     "description": "Oferta y ventas: qué ofreces, por qué eres la mejor opción y cómo contactarte."},
    {"id": "educativo", "image": "/static/img/templates/educativo.jpg", "name": "Educativo", "emoji": "📚", "type": "educativo",
     "style": "Acuarela", "orientation": "horizontal", "resolution": "720p",
     "voice": "es-CL-CatalinaNeural", "scenes": 4,
     "description": "Explica un tema con ejemplos: la idea, el ejemplo, el dato clave y el resumen."},
    {"id": "deportes", "image": "/static/img/templates/deportes.jpg", "name": "Deportes", "emoji": "⚽", "type": "deportes",
     "style": "3D", "orientation": "vertical", "resolution": "720p",
     "voice": "es-AR-TomasNeural", "scenes": 3,
     "description": "Resumen deportivo: el partido, el momento clave y el resultado."},
    {"id": "cocina", "image": "/static/img/templates/cocina.jpg", "name": "Receta de cocina", "emoji": "🍳", "type": "cocina",
     "style": "Papel", "orientation": "vertical", "resolution": "720p",
     "voice": "es-MX-DaliaNeural", "scenes": 4,
     "description": "Una receta paso a paso: ingredientes, preparación, cocción y a servir."},
]


# --- Imágenes de muestra de las plantillas ---
# Los JPG se generan con Pillow si faltan (en Colab/Render el repo solo
# lleva el código). Si Pillow falla, la página sigue funcionando: el
# <img> lleva onerror y muestra el emoji de la plantilla.
try:
    _tpl_dir = BASE_DIR / "static" / "img" / "templates"
    _missing = [t for t in TEMPLATES if not (_tpl_dir / f"{t['id']}.jpg").exists()]
    if _missing:
        from tools.make_template_images import make_one, PALETTE
        _tpl_dir.mkdir(parents=True, exist_ok=True)
        for _t in _missing:
            _c1, _c2, _letter, _title = PALETTE[_t["id"]]
            make_one(_t["id"], _c1, _c2, _letter, _title, _tpl_dir / f"{_t['id']}.jpg")
except Exception:
    pass
