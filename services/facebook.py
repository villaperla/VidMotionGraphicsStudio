"""Facebook Graph API — subir/publicar video en una Página. Sin tokens fijos."""
import os, requests
from config import FACEBOOK_API_VERSION

def _base(page_id):
    return f"https://graph.facebook.com/{FACEBOOK_API_VERSION}/{page_id}/videos"

def test_page(page_id, token):
    if not page_id or not token:
        return False, "Falta Page ID o Page Access Token en Administración."
    try:
        r = requests.get(f"https://graph.facebook.com/{FACEBOOK_API_VERSION}/{page_id}",
            params={"access_token": token, "fields": "name,fan_count"}, timeout=20)
        if r.status_code == 200:
            d = r.json()
            return True, f"Página conectada: {d.get('name')} ({d.get('fan_count','?')} seguidores)."
        return False, f"Facebook {r.status_code}: {r.text[:300]}"
    except Exception as e:
        return False, f"Error de conexión: {e}"

def publish_video(page_id, token, video_path, title, description):
    """Sube y publica. Devuelve (ok, mensaje, video_id|None)."""
    if not page_id or not token:
        return False, "Configura primero Page ID y Page Access Token en Administración.", None
    if not os.path.exists(video_path):
        return False, f"No existe el video: {video_path}", None
    size = os.path.getsize(video_path)
    # Límite de subida simple de Graph: 1 GB / 20 min aprox. en la práctica, avisar si es muy grande.
    if size > 900_000_000:
        return False, "Video mayor a 900 MB: usa subida reanudable (no incluida en v1).", None
    try:
        with open(video_path, "rb") as f:
            r = requests.post(_base(page_id), timeout=600, data={
                "access_token": token, "title": title, "description": description},
                files={"file": (os.path.basename(video_path), f, "video/mp4")})
        if r.status_code in (200, 201):
            vid = r.json().get("id")
            return True, f"Video publicado en Facebook. ID: {vid}", vid
        return False, f"Facebook {r.status_code}: {r.text[:500]}", None
    except Exception as e:
        return False, f"Error al subir a Facebook: {e}", None

def list_videos(page_id, token, limit=10):
    try:
        r = requests.get(f"https://graph.facebook.com/{FACEBOOK_API_VERSION}/{page_id}/videos",
            params={"access_token": token, "fields": "id,title,description,created_time", "limit": limit}, timeout=20)
        return r.status_code == 200, r.json() if r.status_code == 200 else r.text[:300]
    except Exception as e:
        return False, str(e)
