"""TTS gratis, sin clave: edge-tts (principal) + gTTS (respaldo) + silencio."""
import asyncio, os, subprocess, shutil
from pathlib import Path

def _ffmpeg():
    p = shutil.which("ffmpeg")
    if p: return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"

def audio_duration(path):
    try:
        import imageio_ffmpeg
        ff = imageio_ffmpeg.get_ffmpeg_exe()
        probe = ff.replace("ffmpeg", "ffprobe")
    except Exception:
        probe = shutil.which("ffprobe") or "ffprobe"
    try:
        out = subprocess.check_output([probe, "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path)], text=True, timeout=15)
        return float(out.strip())
    except Exception:
        return 0.0

def make_silence(path, seconds=3.0):
    ff = _ffmpeg()
    subprocess.run([ff, "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono",
        "-t", str(seconds), "-c:a", "libmp3lame", "-q:a", "4", str(path)],
        check=False, capture_output=True)
    return Path(path).exists()

async def _edge_tts(text, voice, path):
    import edge_tts
    comm = edge_tts.Communicate(text, voice)
    # Límite de 15 s: en redes con proxy que rompen el websocket, no debe colgar el trabajo
    await asyncio.wait_for(comm.save(str(path)), timeout=15)

def synthesize(text, voice="es-MX-JorgeNeural", out_path="out.mp3", provider="edge-tts"):
    """Devuelve (ok, path, duration, provider_usado). Nunca lanza excepción fatal."""
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    providers = ["edge-tts", "gtts"] if provider == "edge-tts" else ["gtts", "edge-tts"]
    for prov in providers:
        try:
            if prov == "edge-tts":
                asyncio.run(_edge_tts(text, voice, out))
            else:
                from gtts import gTTS
                lang = "es"
                gTTS(text=text, lang=lang).save(str(out))
            if out.exists() and out.stat().st_size > 500:
                d = audio_duration(out) or max(3.0, len(text.split())*0.45)
                return True, str(out), d, prov
        except Exception as e:
            print(f"TTS {prov} falló: {e}")
            continue
    # Último recurso: silencio con la duración estimada (el video sigue siendo válido)
    secs = max(3.0, len(text.split())*0.45)
    make_silence(out, secs)
    return False, str(out), secs, "silencio"

VOICES = [
    ("es-ES-AlvaroNeural", "Álvaro — España M"), ("es-ES-ElviraNeural", "Elvira — España F"),
    ("es-MX-JorgeNeural", "Jorge — México M"), ("es-MX-DaliaNeural", "Dalia — México F"),
    ("es-US-AlonsoNeural", "Alonso — EE.UU. M"), ("es-US-PalomaNeural", "Paloma — EE.UU. F"),
]
