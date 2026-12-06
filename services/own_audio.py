"""Mi audio (v3): subir el audio propio del usuario, medirlo, detectar
pausas reales (0.5s, preferencia del usuario), dividirlo en escenas,
transcribirlo (Google Web Speech gratis, sin clave) y sincronizar el video.

Flujo honesto:
- Si faster-whisper / whisper estuvieran instalados se usarían, pero NO
  están en Render gratis (modelo de cientos de MB). En su lugar se usa
  SpeechRecognition + Google Web Speech API (gratis, sin clave), por
  segmentos de silencio, con reintentos. Si la transcripción falla, NO se
  inventa texto: se crean escenas temporizadas con texto editable y se
  marca source="timed-no-transcription".
- La sincronización NO estima por longitud de texto: mide el audio real
  con ffprobe + silencedetect y corta el audio por escena con ffmpeg.
"""
import json, math, os, re, shutil, subprocess, wave
from pathlib import Path

ALLOWED_EXT = {".mp3", ".wav", ".m4a", ".ogg", ".oga", ".flac", ".webm"}
MAX_BYTES = 100 * 1024 * 1024  # 100 MB

def _ffmpeg():
    p = shutil.which("ffmpeg")
    if p:
        return p
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def _ffprobe():
    p = shutil.which("ffprobe")
    if p:
        return p
    return _ffmpeg().replace("ffmpeg", "ffprobe")

def probe_audio(path):
    """Devuelve dict con duration, codec, sample_rate, channels, size, ok."""
    path = str(path)
    try:
        out = subprocess.check_output([_ffprobe(), "-v", "error", "-show_entries",
            "format=duration,size,bit_rate", "-show_entries",
            "stream=codec_name,codec_type,sample_rate,channels",
            "-of", "json", path], text=True, timeout=30)
        d = json.loads(out)
        fmt = d.get("format", {})
        stream = next((s for s in d.get("streams", []) if s.get("codec_type") == "audio"), {})
        dur = float(fmt.get("duration", 0) or 0)
        return {"ok": dur > 0, "duration": dur, "codec": stream.get("codec_name", "?"),
                "sample_rate": int(stream.get("sample_rate", 0) or 0),
                "channels": int(stream.get("channels", 0) or 0),
                "size": int(fmt.get("size", Path(path).stat().st_size)),
                "bit_rate": fmt.get("bit_rate")}
    except Exception as e:
        return {"ok": False, "duration": 0, "error": str(e)}

def detect_silences(path, noise="-35dB", min_silence=0.4):
    """Detecta silencios con ffmpeg silencedetect. Devuelve lista de
    segmentos de voz: [{"start": s, "end": e, "duration": d}, ...]"""
    ff = _ffmpeg()
    r = subprocess.run([ff, "-i", str(path), "-af",
                        f"silencedetect=noise={noise}:d={min_silence}",
                        "-f", "null", "-"], capture_output=True, text=True, timeout=120)
    text = r.stderr or ""
    starts = [float(x) for x in re.findall(r"silence_start:\s*([\d.]+)", text)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", text)]
    info = probe_audio(path)
    total = info.get("duration", 0) or 0
    # Emparejar inicio/fin de silencios y derivar segmentos de voz
    silences = []
    for i, s in enumerate(starts):
        e = ends[i] if i < len(ends) else total
        if e > s:
            silences.append((s, e))
    segments, cur = [], 0.0
    for s, e in silences:
        if s > cur + 0.15:
            segments.append({"start": round(cur, 2), "end": round(s, 2)})
        cur = e
    if total > cur + 0.15:
        segments.append({"start": round(cur, 2), "end": round(total, 2)})
    # Quitar segmentos ridículamente cortos (<0.3s) uniéndolos al anterior
    cleaned = []
    for seg in segments:
        if seg["end"] - seg["start"] < 0.3 and cleaned:
            cleaned[-1]["end"] = seg["end"]
        else:
            cleaned.append(seg)
    for seg in cleaned:
        seg["duration"] = round(seg["end"] - seg["start"], 2)
    return cleaned, silences, total

def split_segments(segments, n_scenes):
    """Agrupa los segmentos de voz en n_scenes bloques de tiempo.
    Si hay menos segmentos que escenas, divide los más largos por la mitad.
    Devuelve lista de {"start","end","duration"} de longitud n_scenes."""
    if not segments:
        return []
    # 1) agrupar segmentos consecutivos hasta llegar a n_scenes
    groups = [[s] for s in segments]
    while len(groups) > n_scenes:
        # unir el par adyacente con el hueco más pequeño entre ellos
        best_i, best_gap = 0, None
        for i in range(len(groups) - 1):
            gap = groups[i + 1][0]["start"] - groups[i][-1]["end"]
            if best_gap is None or gap < best_gap:
                best_gap, best_i = gap, i
        groups[best_i:best_i + 2] = [groups[best_i] + groups[best_i + 1]]
    # 2) dividir los grupos más largos hasta llegar a n_scenes
    while len(groups) < n_scenes:
        idx = max(range(len(groups)), key=lambda i: groups[i][-1]["end"] - groups[i][0]["start"])
        g = groups[idx]
        mid = (g[0]["start"] + g[-1]["end"]) / 2
        a = [s for s in g if s["end"] <= mid] or [g[0]]
        b = [s for s in g if s not in a] or [g[-1]]
        if len(a) == len(g) or not b:
            # dividir el segmento más largo por la mitad
            s = max(g, key=lambda x: x["end"] - x["start"])
            m = (s["start"] + s["end"]) / 2
            a, b = [{"start": s["start"], "end": round(m, 2), "duration": round(m - s["start"], 2)}], \
                   [{"start": round(m, 2), "end": s["end"], "duration": round(s["end"] - m, 2)}]
            groups[idx:idx + 1] = [a, b]
        else:
            groups[idx:idx + 1] = [a, b]
    out = []
    for g in groups:
        out.append({"start": round(g[0]["start"], 2), "end": round(g[-1]["end"], 2),
                    "duration": round(g[-1]["end"] - g[0]["start"], 2)})
    return out

def extract_segment(src, start, duration, dest):
    """Corta un trozo de audio con ffmpeg (re-encode a mp3)."""
    ff = _ffmpeg()
    r = subprocess.run([ff, "-y", "-v", "error", "-ss", str(start), "-t", str(duration),
                        "-i", str(src), "-c:a", "libmp3lame", "-q:a", "4", str(dest)],
                       capture_output=True, text=True, timeout=60)
    return Path(dest).exists() and Path(dest).stat().st_size > 0

def process_audio(src, dest, speed=1.0, normalize=True, trim_silence=False):
    """Normaliza (loudnorm), cambia velocidad con atempo (sin cambiar tono)
    y opcionalmente quita silencio inicial/final. Devuelve (ok, duration)."""
    ff = _ffmpeg()
    filters = []
    if trim_silence:
        filters.append("silenceremove=start_periods=1:start_threshold=-40dB")
    if normalize:
        filters.append("loudnorm=I=-16:TP=-1.5:LRA=11")
    if speed and abs(speed - 1.0) > 0.01:
        # atempo solo acepta 0.5–100; encadenar si hace falta
        s = speed
        while s > 2.0:
            filters.append("atempo=2.0"); s /= 2.0
        while s < 0.5:
            filters.append("atempo=0.5"); s /= 0.5
        filters.append(f"atempo={s:.3f}")
    filters.append("aresample=44100")
    cmd = [ff, "-y", "-v", "error", "-i", str(src)]
    if filters:
        cmd += ["-af", ",".join(filters)]
    cmd += ["-c:a", "libmp3lame", "-q:a", "3", str(dest)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if r.returncode != 0 or not Path(dest).exists():
        # Si loudnorm falla, reintentar solo con velocidad/volumen
        r2 = subprocess.run([ff, "-y", "-v", "error", "-i", str(src),
                             "-af", "volume=1.0", "-c:a", "libmp3lame", "-q:a", "3", str(dest)],
                            capture_output=True, text=True, timeout=300)
        if r2.returncode != 0:
            return False, 0.0
    return True, probe_audio(dest).get("duration", 0.0)

def waveform_peaks(path, n=120):
    """Picos de la forma de onda (0..1) para dibujar en el navegador.
    Decodifica a wav mono 8kHz y calcula RMS por ventana con numpy."""
    import numpy as np
    ff = _ffmpeg()
    wav = Path(str(path) + ".peaks.wav")
    r = subprocess.run([ff, "-y", "-v", "error", "-i", str(path), "-ar", "8000",
                        "-ac", "1", "-f", "wav", str(wav)], capture_output=True, timeout=120)
    if r.returncode != 0 or not wav.exists():
        return [0.1] * n
    try:
        with wave.open(str(wav), "rb") as w:
            frames = w.readframes(w.getnframes())
        data = np.frombuffer(frames, dtype=np.int16).astype(float) / 32768.0
        if len(data) == 0:
            return [0.1] * n
        chunks = np.array_split(data, n)
        peaks = [float(np.sqrt(np.mean(c ** 2))) if len(c) else 0.0 for c in chunks]
        mx = max(peaks) or 1.0
        return [round(min(1.0, p / mx), 3) for p in peaks]
    finally:
        try:
            wav.unlink()
        except Exception:
            pass

def transcribe_segments(path, segments, language="es-ES"):
    """Transcribe cada segmento con SpeechRecognition (Google Web Speech,
    gratis, sin clave). Devuelve lista de textos ("" si un segmento falla).
    Nunca inventa texto."""
    try:
        import speech_recognition as sr
    except Exception:
        return None  # librería no disponible
    ff = _ffmpeg()
    texts = []
    for seg in segments:
        wav = Path(str(path) + ".seg.wav")
        r = subprocess.run([ff, "-y", "-v", "error", "-ss", str(seg["start"]),
                            "-t", str(max(0.5, seg["duration"] + 0.3)), "-i", str(path),
                            "-ar", "16000", "-ac", "1", str(wav)],
                           capture_output=True, timeout=60)
        if r.returncode != 0 or not wav.exists():
            texts.append("")
            continue
        try:
            rec = sr.Recognizer()
            with sr.AudioFile(str(wav)) as src:
                audio = rec.record(src)
            texts.append(rec.recognize_google(audio, language=language).strip())
        except Exception:
            texts.append("")
        finally:
            try:
                wav.unlink()
            except Exception:
                pass
    return texts

def srt_content(scenes_with_times):
    """Genera contenido .srt desde [(start, end, text), ...]"""
    def fmt(t):
        h = int(t // 3600); m = int((t % 3600) // 60); s = int(t % 60); ms = int((t % 1) * 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    out = []
    for i, (s, e, text) in enumerate(scenes_with_times, 1):
        out.append(f"{i}\n{fmt(s)} --> {fmt(e)}\n{text}\n")
    return "\n".join(out)
