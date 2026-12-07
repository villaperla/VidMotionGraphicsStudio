"""Cliente OpenRouter + guion de respaldo local (sin token).

Reglas:
- El token siempre se limpia (strip) antes de usarse: al pegar un token
  con espacios o saltos de línea la API devolvía 401 y parecía "no guardado".
- Si hay token pero OpenRouter falla, generate_script NO bloquea el video:
  devuelve el guion local y deja el error en `openrouter_error` para que
  la interfaz y el log lo muestren. El video siempre se puede crear.
- test_connection devuelve mensajes claros por código HTTP (401 token
  inválido/revocado, 402 sin créditos, 404 modelo no existe, 429 límite).
"""
import json, requests
from config import OPENROUTER_URL

FALLBACK_TEMPLATES = {
    "devocional": [
        ("La pregunta", "¿Tu manera de vivir glorifica a Dios en todo lo que haces cada día?"),
        ("El templo", "Tu cuerpo es templo del Espíritu Santo, cuídalo en lo que comes, miras y haces."),
        ("La decisión", "Hoy propón en tu corazón vivir para la gloria de Dios, como Daniel."),
    ],
    "cumpleaños": [
        ("¡Feliz cumpleaños!", "Hoy celebramos tu vida, que Dios te bendiga con salud, alegría y muchos años más."),
        ("Buenos deseos", "Que este nuevo año te traiga sueños cumplidos y momentos inolvidables con tu familia."),
        ("A celebrar", "Sopla las velas, pide un deseo y celebra. ¡Feliz cumpleaños!"),
    ],
    "cocina": [
        ("Ingredientes", "Para esta receta necesitas ingredientes frescos y un poco de paciencia."),
        ("Preparación", "Mezcla todo con cuidado, paso a paso, hasta que quede perfecto."),
        ("A servir", "Sirve caliente y disfruta. ¡Buen provecho!"),
    ],
    "deportes": [
        ("El partido", "Un partido inolvidable, con emoción desde el primer minuto."),
        ("El momento clave", "Y llegó el momento que cambió todo: un gol, una jugada, una hazaña."),
        ("El resultado", "Al final, el esfuerzo ganó. Gracias por vivirlo con nosotros."),
    ],
    "negocio": [
        ("El problema", "Sabemos lo que necesitas y por qué aún no lo has resuelto."),
        ("La solución", "Te ofrecemos calidad, buen precio y atención de verdad."),
        ("Contáctanos", "Escríbenos hoy mismo y empecemos a trabajar juntos."),
    ],
    "noticia": [
        ("Qué pasó", "Esto es lo que ocurrió y por qué todos están hablando de ello."),
        ("Por qué importa", "Este hecho cambia las cosas y te afecta más de lo que crees."),
        ("Qué sigue", "Esto es lo que viene ahora. Sigue atento a las novedades."),
    ],
}

# Modelos recomendados (el primero es el valor por defecto sensato)
RECOMMENDED_MODELS = [
    "openai/gpt-4o-mini",
    "openai/gpt-4o",
    "meta-llama/llama-3.1-8b-instruct:free",
    "google/gemini-flash-1.5",
    "anthropic/claude-3.5-sonnet",
]
DEFAULT_MODEL = "openai/gpt-4o-mini"


def clean_key(api_key):
    """Quita espacios/saltos de línea que se cuelan al pegar el token."""
    return (api_key or "").strip()


def clean_model(model):
    m = (model or "").strip()
    return m or DEFAULT_MODEL


def fallback_script(title, description, video_type="devocional", scenes_count=3):
    base = FALLBACK_TEMPLATES.get(video_type) or [
        ("Inicio", f"{title}. {description[:160]}"),
        ("Desarrollo", "En este video descubrirás paso a paso lo más importante de este tema."),
        ("Cierre", "Gracias por ver este video. Comparte, comenta y suscríbete para más contenido."),
    ]
    scenes = []
    for i in range(scenes_count):
        h, t = base[i % len(base)]
        scenes.append({
            "n": i+1, "heading": h,
            "narration": t,
            "on_screen": h,
            "visual": f"Escena {i+1}: {h.lower()}, ilustración literal de lo narrado",
            "duration_hint": max(4.0, len(t.split())*0.45),
        })
    return {"title": title, "scenes": scenes, "source": "local-fallback"}


def _explain_status(status, body):
    if status == 401:
        return ("Token inválido o revocado (401). Revisa que el token esté completo, "
                "empiece por sk-or-v1- y no tenga espacios. Crea uno nuevo en openrouter.ai → Keys.")
    if status == 402:
        return "OpenRouter: sin créditos (402). Añade créditos o usa un modelo :free en openrouter.ai."
    if status == 404:
        return ("Modelo no encontrado (404). El modelo escrito no existe en OpenRouter. "
                f"Prueba con {DEFAULT_MODEL}.")
    if status == 429:
        return "OpenRouter: demasiadas peticiones (429). Espera un minuto y vuelve a probar."
    return f"OpenRouter respondió {status}: {body[:300]}"


def generate_script(api_key, model, title, description, video_type, style, scenes_count=3):
    """Devuelve dict {title, scenes:[...], source}. Si no hay token o falla, usa fallback."""
    api_key = clean_key(api_key)
    model = clean_model(model)
    if not api_key:
        s = fallback_script(title, description, video_type, scenes_count)
        s["source"] = "local-fallback-no-token"
        return s
    prompt = (
        f"Eres un guionista de motion graphics. Crea un guion en español para un video titulado '{title}'. "
        f"Descripción detallada: {description}. Tipo: {video_type}. Estilo visual: {style}. "
        f"Devuelve SOLO JSON válido con esta forma: {{\"title\": \"...\", \"scenes\": [{{\"heading\": \"...\", \"narration\": \"texto para narrar (1-2 frases)\", \"on_screen\": \"texto corto en pantalla\", \"visual\": \"descripción literal de lo que se ve\"}}]}} "
        f"con exactamente {scenes_count} escenas."
    )
    try:
        r = requests.post(OPENROUTER_URL, timeout=60, headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://motion-graphics-studio.local",
            "X-Title": "Motion Graphics Studio",
        }, json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.7})
        if r.status_code != 200:
            raise ValueError(_explain_status(r.status_code, r.text))
        content = r.json()["choices"][0]["message"]["content"].strip()
        if content.startswith("```"):
            content = content.strip("`").replace("json", "", 1).strip()
        data = json.loads(content)
        scenes = []
        for i, sc in enumerate(data.get("scenes", [])[:scenes_count]):
            scenes.append({"n": i+1, "heading": sc.get("heading", f"Escena {i+1}"),
                "narration": sc.get("narration", ""), "on_screen": sc.get("on_screen", sc.get("heading", "")),
                "visual": sc.get("visual", ""), "duration_hint": max(4.0, len(sc.get("narration","").split())*0.45)})
        if not scenes:
            raise ValueError("OpenRouter devolvió 0 escenas")
        return {"title": data.get("title", title), "scenes": scenes, "source": f"openrouter:{model}"}
    except Exception as e:
        s = fallback_script(title, description, video_type, scenes_count)
        s["source"] = "local-fallback-error"
        s["openrouter_error"] = str(e)
        return s


def test_connection(api_key, model):
    api_key = clean_key(api_key)
    model = clean_model(model)
    if not api_key:
        return False, "Falta el token de OpenRouter. Pégalo en Administración y pulsa Guardar."
    if not api_key.startswith("sk-or-"):
        return False, "Ese token no parece de OpenRouter: debe empezar por sk-or-v1-. Revísalo y pégalo completo."
    try:
        r = requests.post(OPENROUTER_URL, timeout=30, headers={
            "Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={"model": model, "messages": [{"role": "user", "content": "Responde solo: OK"}], "max_tokens": 5})
        if r.status_code == 200:
            return True, f"Conexión OK con OpenRouter (modelo {model})."
        return False, _explain_status(r.status_code, r.text)
    except Exception as e:
        return False, f"Error de conexión: {e}"
