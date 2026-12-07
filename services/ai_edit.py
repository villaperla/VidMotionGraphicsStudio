"""Editar con IA (v5).

Dos vías, sin inventar cambios:
1. Con token OpenRouter: se le pide a la IA que devuelva SOLO un JSON de
   cambios con operaciones conocidas (ver OPS). Se valida cada operación
   y solo se aplican las válidas.
2. Sin token: editor local por reglas/palabras clave. Aplica cambios
   reales al proyecto (texto, estilo, velocidad, personaje, animación,
   añadir/quitar escena) y devuelve la lista exacta de lo que cambió.
   Si la instrucción no se entiende, devuelve ok=False y no cambia nada.
"""
import json, re, requests
from config import OPENROUTER_URL

OPS = ("set_text", "set_heading", "set_style", "set_character", "set_speed",
       "set_animation", "set_transition", "add_scene", "remove_scene",
       "set_orientation", "set_resolution", "set_voice")

ANIMATIONS = ("pop", "slide", "zoom", "fade", "bounce", "rebotar", "deslizar")
STYLES = ["Neón", "Minimal", "Cinematográfico", "Dibujos", "Templo / Devocional",
          "Corporativo", "Motivacional", "Infantil", "Retro", "Cyberpunk",
          "Acuarela", "Pizarra", "3D", "Papel"]
CHARACTERS = ("predicador", "maestro", "nino", "robot", "mujer", "anciano", "ninguno")

def _scenes(project):
    return (project.get("script") or {}).get("scenes") or []

def _apply_ops(project, ops):
    """Aplica operaciones validadas. Devuelve (changes:list[str], applied:bool)."""
    changes, script = [], project.setdefault("script", {})
    scenes = script.setdefault("scenes", [])
    for op in ops:
        kind = (op or {}).get("op")
        if kind == "set_text":
            i = int(op.get("scene", 1)) - 1
            txt = (op.get("text") or "").strip()
            if 0 <= i < len(scenes) and txt:
                scenes[i]["narration"] = txt
                scenes[i]["on_screen"] = txt[:60]
                changes.append(f"Escena {i+1}: texto cambiado a «{txt[:60]}»")
        elif kind == "set_heading":
            i = int(op.get("scene", 1)) - 1
            txt = (op.get("text") or "").strip()
            if 0 <= i < len(scenes) and txt:
                scenes[i]["heading"] = txt
                changes.append(f"Escena {i+1}: título cambiado a «{txt}»")
        elif kind == "set_style" and op.get("value") in STYLES:
            project["style"] = op["value"]
            changes.append(f"Estilo cambiado a {op['value']}")
        elif kind == "set_character" and op.get("value") in CHARACTERS:
            project["character"] = op["value"]
            changes.append(f"Personaje presentador cambiado a {op['value']}")
        elif kind == "set_speed":
            try:
                v = float(op.get("value", 1.0))
                if 0.5 <= v <= 2.0:
                    project["speed"] = v
                    changes.append(f"Velocidad del audio cambiada a {v}×")
            except Exception:
                pass
        elif kind == "set_animation":
            v = (op.get("value") or "").strip().lower()
            if v in ("pop", "slide", "zoom", "fade", "bounce"):
                for sc in scenes:
                    sc["animation"] = v
                project["animation"] = v
                changes.append(f"Animación de entrada de todas las escenas: {v}")
        elif kind == "set_transition" and op.get("value") in ("fade", "slide", "zoom"):
            project["transition"] = op["value"]
            changes.append(f"Transición entre escenas: {op['value']}")
        elif kind == "set_orientation" and op.get("value") in ("vertical", "horizontal", "cuadrado"):
            project["orientation"] = op["value"]
            changes.append(f"Formato cambiado a {op['value']}")
        elif kind == "set_resolution" and op.get("value") in ("480p", "720p", "1080p"):
            project["resolution"] = op["value"]
            changes.append(f"Resolución cambiada a {op['value']}")
        elif kind == "add_scene":
            txt = (op.get("text") or "Nueva escena: escribe aquí la narración.").strip()
            scenes.append({"n": len(scenes) + 1, "heading": op.get("heading") or f"Escena {len(scenes)+1}",
                           "narration": txt, "on_screen": txt[:60],
                           "visual": "Escena añadida con IA", "animation": project.get("animation", "pop")})
            project["scenes_count"] = len(scenes)
            changes.append(f"Escena añadida: «{txt[:60]}»")
        elif kind == "remove_scene":
            i = int(op.get("scene", len(scenes))) - 1
            if 0 <= i < len(scenes) and len(scenes) > 1:
                gone = scenes.pop(i)
                changes.append(f"Escena {i+1} eliminada («{gone.get('heading','')}»)")
                for j, sc in enumerate(scenes):
                    sc["n"] = j + 1
                project["scenes_count"] = len(scenes)
    return changes, bool(changes)

def _local_edit(project, instruction):
    """Editor local por palabras clave. Devuelve (ops, explanation)."""
    s = (instruction or "").lower()
    ops = []
    # escena N + texto entre comillas o tras ":"
    m = re.search(r"escena\s*(\d+)", s)
    scene_no = int(m.group(1)) if m else 1
    quoted = re.findall(r"[«\"“]([^»\"”]+)[»\"”]", instruction or "")
    m2 = re.search(r"(?:a|:)\s*(.+)$", instruction or "")
    # Cambiar texto de una escena
    if ("cambia" in s or "pon" in s or "texto" in s) and ("escena" in s or quoted):
        txt = quoted[0] if quoted else (m2.group(1).strip() if m2 else "")
        if txt:
            ops.append({"op": "set_text", "scene": scene_no, "text": txt})
            return ops, "local"
    if "título" in s or "titulo" in s:
        txt = quoted[0] if quoted else (m2.group(1).strip() if m2 else "")
        if txt:
            ops.append({"op": "set_heading", "scene": scene_no, "text": txt})
            return ops, "local"
    for st in STYLES:
        if st.lower() in s:
            ops.append({"op": "set_style", "value": st})
    for ch in CHARACTERS:
        if ch in s or (ch == "nino" and "niño" in s):
            ops.append({"op": "set_character", "value": ch})
    if "más animado" in s or "más animación" in s or "animado" in s:
        ops.append({"op": "set_animation", "value": "bounce"})
    if "zoom" in s:
        ops.append({"op": "set_animation", "value": "zoom"})
    if "desliz" in s or "slide" in s:
        ops.append({"op": "set_animation", "value": "slide"})
    if "más rápido" in s or "mas rapido" in s:
        ops.append({"op": "set_speed", "value": 1.25})
    if "más lento" in s or "mas lento" in s:
        ops.append({"op": "set_speed", "value": 0.75})
    if "vertical" in s:
        ops.append({"op": "set_orientation", "value": "vertical"})
    if "horizontal" in s:
        ops.append({"op": "set_orientation", "value": "horizontal"})
    if "cuadrado" in s:
        ops.append({"op": "set_orientation", "value": "cuadrado"})
    if "añade" in s or "agrega" in s or "nueva escena" in s:
        txt = quoted[0] if quoted else "Nueva escena: escribe aquí la narración."
        ops.append({"op": "add_scene", "text": txt})
    if ("quita" in s or "elimina" in s) and "escena" in s:
        ops.append({"op": "remove_scene", "scene": scene_no})
    if "fundido" in s:
        ops.append({"op": "set_transition", "value": "fade"})
    return ops, "local"

def _openrouter_edit(project, instruction, api_key, model):
    """Pide a OpenRouter un JSON de operaciones. Valida y devuelve ops."""
    prompt = (
        "Eres el editor de un estudio de motion graphics. El usuario quiere cambiar "
        f"su video con esta instrucción: «{instruction}». "
        f"Proyecto actual (JSON): {json.dumps(project, ensure_ascii=False)[:3000]} "
        "Devuelve SOLO JSON válido con esta forma: "
        '{"ops":[{"op":"set_text","scene":2,"text":"..."},'
        '{"op":"set_style","value":"Neón"},{"op":"set_character","value":"robot"},'
        '{"op":"set_speed","value":1.25},{"op":"set_animation","value":"bounce"},'
        '{"op":"add_scene","text":"..."},{"op":"remove_scene","scene":3},'
        '{"op":"set_orientation","value":"vertical"}]} '
        "Usa solo las operaciones de esa lista. Si la instrucción no es clara, devuelve {\"ops\":[]}."
    )
    r = requests.post(OPENROUTER_URL, timeout=45, headers={
        "Authorization": f"Bearer {api_key.strip()}", "Content-Type": "application/json",
        "HTTP-Referer": "https://motion-graphics-studio.local", "X-Title": "Motion Graphics Studio",
    }, json={"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0.3})
    if r.status_code != 200:
        raise ValueError(f"OpenRouter respondió {r.status_code}")
    content = r.json()["choices"][0]["message"]["content"].strip()
    if content.startswith("```"):
        content = content.strip("`").replace("json", "", 1).strip()
    data = json.loads(content)
    ops = [o for o in (data.get("ops") or []) if isinstance(o, dict) and o.get("op") in OPS]
    return ops

def apply_ai_edit(project, instruction, api_key="", model="openai/gpt-4o-mini"):
    """Devuelve (project_actualizado, changes, source, error).
    source: 'openrouter' | 'local' | 'none'. Nunca inventa cambios."""
    if not (instruction or "").strip():
        return project, [], "none", "Escribe qué quieres cambiar."
    if api_key and api_key.strip():
        try:
            ops = _openrouter_edit(project, instruction, api_key, model)
            if ops:
                changes, ok = _apply_ops(project, ops)
                if ok:
                    return project, changes, "openrouter", ""
            # OpenRouter no devolvió nada útil: cae al editor local
            ops, _ = _local_edit(project, instruction)
            changes, ok = _apply_ops(project, ops)
            if ok:
                return project, changes, "local", "OpenRouter no devolvió un cambio claro; se aplicó con el editor local."
            return project, [], "none", "OpenRouter no devolvió ningún cambio aplicable. Prueba con algo concreto, por ejemplo: «cambia el texto de la escena 2 a “Dios te ama”»."
        except Exception as e:
            ops, _ = _local_edit(project, instruction)
            changes, ok = _apply_ops(project, ops)
            if ok:
                return project, changes, "local", f"OpenRouter falló ({e}); se aplicó con el editor local."
            return project, [], "none", f"OpenRouter falló: {e}"
    ops, _ = _local_edit(project, instruction)
    changes, ok = _apply_ops(project, ops)
    if ok:
        return project, changes, "local", ""
    return project, [], "none", ("No entendí ese cambio. Prueba por ejemplo: «hazlo más animado», "
        "«cambia el texto de la escena 2 a “…”», «pon el personaje robot», "
        "«hazlo más rápido», «añade una escena» o «cambia el estilo a Neón».")
