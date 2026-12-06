"""Render MP4 real con Pillow + ffmpeg (sin MoviePy). v2: 14 estilos, 6 personajes."""
import math, os, shutil, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

def ffmpeg_exe():
    p = shutil.which("ffmpeg")
    if p:
        return p
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def ffprobe_exe():
    p = shutil.which("ffprobe")
    if p:
        return p
    ff = ffmpeg_exe()
    return ff.replace("ffmpeg", "ffprobe")

def dimensions(orientation, resolution):
    base = {"480p": (854, 480), "720p": (1280, 720), "1080p": (1920, 1080)}[resolution]
    if orientation == "vertical":
        return (base[1], base[0]) if base[0] > base[1] else (480, 854) if resolution == "480p" else (720, 1280) if resolution == "720p" else (1080, 1920)
    if orientation == "cuadrado":
        return (base[1], base[1])
    return base

PALETTES = {
    "Neón": [(10, 10, 30), (255, 0, 180), (0, 255, 255), (255, 220, 0)],
    "Minimal": [(250, 250, 250), (20, 20, 20), (100, 100, 100), (0, 120, 255)],
    "Cinematográfico": [(12, 12, 18), (200, 170, 90), (120, 40, 40), (240, 240, 240)],
    "Dibujos": [(255, 240, 180), (255, 120, 80), (80, 180, 255), (60, 60, 60)],
    "Templo / Devocional": [(20, 30, 50), (212, 175, 55), (240, 230, 200), (255, 255, 255)],
    "Corporativo": [(10, 40, 80), (0, 150, 200), (255, 255, 255), (200, 200, 200)],
    "Motivacional": [(30, 10, 50), (255, 80, 0), (255, 200, 0), (255, 255, 255)],
    "Infantil": [(255, 220, 240), (255, 100, 150), (100, 200, 255), (60, 60, 60)],
    "Retro": [(40, 20, 10), (255, 180, 60), (120, 200, 90), (250, 240, 220)],
    "Cyberpunk": [(8, 8, 24), (255, 0, 110), (0, 245, 255), (255, 255, 0)],
    "Acuarela": [(235, 245, 250), (90, 160, 200), (240, 150, 170), (40, 60, 80)],
    "Pizarra": [(30, 45, 40), (255, 255, 255), (120, 220, 160), (255, 220, 90)],
    "3D": [(15, 15, 35), (90, 140, 255), (180, 90, 255), (255, 255, 255)],
    "Papel": [(245, 235, 210), (180, 60, 40), (60, 90, 60), (50, 40, 30)],
}

def _font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()

def _wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines

def _draw_character(d, cx, cy, hr, character, accent, fg):
    """Dibuja el personaje elegido. character: predicador/maestro/nino/robot/mujer/anciano/ninguno."""
    if character == "ninguno":
        return
    skin = (255, 210, 170)
    if character == "robot":
        d.rectangle([cx - hr, cy - hr, cx + hr, cy + hr], fill=(180, 190, 200), outline=fg, width=3)
        d.ellipse([cx - hr // 3, cy - hr // 4, cx - hr // 8, cy], fill=(0, 255, 255))
        d.ellipse([cx + hr // 8, cy - hr // 4, cx + hr // 3, cy], fill=(0, 255, 255))
        d.line([cx, cy - hr, cx, cy - int(hr * 1.5)], fill=fg, width=3)
        d.ellipse([cx - 6, cy - int(hr * 1.6), cx + 6, cy - int(hr * 1.4)], fill=(255, 0, 100))
        d.rounded_rectangle([cx - int(hr * 1.1), cy + hr, cx + int(hr * 1.1), cy + int(hr * 3.0)],
                            radius=16, fill=(120, 130, 145))
        return
    # cabeza
    d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=skin)
    d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], outline=fg, width=3)
    d.arc([cx - hr // 2, cy, cx + hr // 2, cy + hr // 2], 0, 180, fill=fg, width=3)
    if character == "predicador":
        d.ellipse([cx - hr, cy + hr // 3, cx + hr, cy + int(hr * 1.4)], fill=(220, 220, 220))
        d.arc([cx - hr, cy - hr, cx + hr, cy], 0, 180, fill=(80, 160, 60), width=6)
        robe = (70, 90, 160)
    elif character == "anciano":
        d.ellipse([cx - int(hr * 0.9), cy + hr // 2, cx + int(hr * 0.9), cy + int(hr * 1.7)], fill=(240, 240, 240))
        d.line([cx + int(hr * 1.3), cy + hr, cx + int(hr * 1.3), cy + int(hr * 3.2)], fill=(150, 100, 50), width=5)
        robe = (120, 90, 60)
    elif character == "maestro":
        d.ellipse([cx - hr // 2, cy - hr // 4, cx - hr // 8, cy + hr // 8], outline=fg, width=3)
        d.ellipse([cx + hr // 8, cy - hr // 4, cx + hr // 2, cy + hr // 8], outline=fg, width=3)
        d.line([cx - hr // 8, cy, cx + hr // 8, cy], fill=fg, width=3)
        robe = (40, 90, 60)
    elif character == "nino":
        d.pieslice([cx - hr, cy - hr, cx + hr, cy + hr // 2], 180, 360, fill=(255, 80, 80))
        d.rectangle([cx - hr, cy - hr // 3, cx + hr, cy - hr // 6], fill=(255, 80, 80))
        robe = (255, 160, 40)
    elif character == "mujer":
        d.ellipse([cx - int(hr * 1.15), cy - hr, cx - hr, cy + int(hr * 1.8)], fill=(90, 50, 20))
        d.ellipse([cx + hr, cy - hr, cx + int(hr * 1.15), cy + int(hr * 1.8)], fill=(90, 50, 20))
        robe = (180, 60, 120)
    else:
        robe = accent
    d.rounded_rectangle([cx - int(hr * 1.1), cy + hr, cx + int(hr * 1.1), cy + int(hr * 3.2)],
                        radius=20, fill=robe)

def draw_frame(W, H, scene, t, dur, style, title, character="predicador", logo_path=None):
    pal = PALETTES.get(style, PALETTES["Neón"])
    bg, accent, accent2, fg = pal
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img, "RGBA")
    prog = t / dur if dur else 0
    cx, cy = W // 2, int(H * 0.38)
    r = int(min(W, H) * 0.28 * (1 + 0.15 * prog))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=accent + (60,))
    d.ellipse([cx - int(r * 0.6), cy - int(r * 0.6), cx + int(r * 0.6), cy + int(r * 0.6)], fill=accent2 + (70,))
    hr = int(min(W, H) * 0.09)
    _draw_character(d, cx, cy, hr, character, accent, fg)
    if "mesa" in scene.get("narration", "").lower() or "mesa" in scene.get("visual", "").lower():
        my = cy + int(hr * 3.4)
        d.rectangle([W * 0.2, my, W * 0.8, my + 18], fill=(150, 100, 50))
        d.ellipse([W * 0.3, my - 30, W * 0.38, my], fill=(255, 200, 80))
        d.ellipse([W * 0.62, my - 30, W * 0.70, my], fill=(255, 100, 100))
    f_big = _font(max(28, W // 22))
    f_mid = _font(max(22, W // 32))
    f_small = _font(max(18, W // 48))
    d.text((W // 2, int(H * 0.08)), scene.get("heading", ""), font=f_big, fill=fg, anchor="mm")
    words = scene.get("narration", "").split()
    if words:
        idx = min(len(words) - 1, int(prog * len(words)))
        lines = _wrap(d, scene.get("narration", ""), f_mid, W * 0.86)
        y = int(H * 0.72)
        wi = 0
        for line in lines:
            x = W // 2 - d.textlength(line, font=f_mid) // 2
            for w in line.split():
                col = (255, 215, 0) if wi == idx else fg
                f = f_big if wi == idx else f_mid
                d.text((x, y), w + " ", font=f, fill=col)
                x += d.textlength(w + " ", font=f_mid)
                wi += 1
            y += int(f_mid.size * 1.6)
    d.text((W // 2, H - 30), title, font=f_small, fill=accent2, anchor="mm")
    if logo_path and Path(logo_path).exists():
        try:
            logo = Image.open(logo_path).convert("RGBA")
            lw = max(48, W // 10)
            logo.thumbnail((lw, lw))
            img.paste(logo, (W - logo.width - 16, 16), logo)
        except Exception:
            pass
    d.rectangle([0, H - 8, int(W * prog), H], fill=accent)
    return img

def concat_audio(scene_audios, out_audio, pause=0.5):
    ff = ffmpeg_exe()
    tmp = Path(out_audio).parent / "silence.mp3"
    subprocess.run([ff, "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(pause),
                    "-c:a", "libmp3lame", "-q:a", "4", str(tmp)], capture_output=True, check=False)
    lst = Path(out_audio).parent / "concat.txt"
    with open(lst, "w") as f:
        for i, a in enumerate(scene_audios):
            f.write(f"file '{Path(a).resolve()}'\n")
            if i < len(scene_audios) - 1:
                f.write(f"file '{tmp.resolve()}'\n")
    r = subprocess.run([ff, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out_audio)],
                       capture_output=True, text=True)
    if r.returncode != 0 or not Path(out_audio).exists():
        shutil.copy(scene_audios[0], out_audio)
    return str(out_audio)

def _mix_music(narration_audio, total, out_audio):
    """Mezcla música ambiental suave (dos tonos) con la narración, volumen bajo."""
    ff = ffmpeg_exe()
    music = Path(out_audio).parent / "music.mp3"
    subprocess.run([ff, "-y", "-f", "lavfi", "-i", f"sine=frequency=196:duration={total}",
                    "-f", "lavfi", "-i", f"sine=frequency=294:duration={total}",
                    "-filter_complex", "[0:a][1:a]amix=inputs=2,volume=0.12",
                    "-c:a", "libmp3lame", "-q:a", "5", str(music)], capture_output=True, check=False)
    if not music.exists():
        return str(narration_audio)
    r = subprocess.run([ff, "-y", "-i", str(narration_audio), "-i", str(music),
                        "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first",
                        "-c:a", "libmp3lame", "-q:a", "4", str(out_audio)],
                       capture_output=True, text=True)
    return str(out_audio) if r.returncode == 0 and Path(out_audio).exists() else str(narration_audio)

def render_video(job_dir, script, scene_audios, durations, orientation="vertical",
                 resolution="480p", style="Neón", fps=24, character="predicador",
                 music=False, logo_path=None):
    job_dir = Path(job_dir)
    job_dir.mkdir(parents=True, exist_ok=True)
    W, H = dimensions(orientation, resolution)
    out_mp4 = job_dir / "video.mp4"
    audio = job_dir / "audio.mp3"
    concat_audio(scene_audios, audio, pause=0.5)
    if music:
        total_pre = sum(durations) + 0.5 * (len(durations) - 1)
        audio = Path(_mix_music(audio, total_pre, job_dir / "audio_mix.mp3"))
    ff = ffmpeg_exe()
    total = sum(durations) + 0.5 * (len(durations) - 1)
    cmd = [ff, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps),
           "-i", "-", "-i", str(audio), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "veryfast",
           "-crf", "23", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart", str(out_mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    title = script.get("title", "Video")
    scenes = script["scenes"]
    offsets = []
    acc = 0.0
    for dur in durations:
        offsets.append(acc)
        acc += dur + 0.5
    nframes = int(total * fps)
    for fi in range(nframes):
        t = fi / fps
        si = 0
        for i, off in enumerate(offsets):
            if t >= off:
                si = i
        frame = draw_frame(W, H, scenes[si], t - offsets[si], durations[si], style, title,
                           character=character, logo_path=logo_path)
        try:
            proc.stdin.write(frame.tobytes())
        except BrokenPipeError:
            break
    try:
        proc.stdin.close()
    except Exception:
        pass
    err = proc.stderr.read() if proc.stderr else b""
    rc = proc.wait(timeout=600)
    if rc != 0:
        raise RuntimeError(f"ffmpeg falló: {err.decode(errors='ignore')[-2000:]}")
    return str(out_mp4), total

def probe(path):
    try:
        out = subprocess.check_output([ffprobe_exe(), "-v", "error", "-show_entries",
                                       "format=duration,size", "-show_entries", "stream=codec_type,width,height",
                                       "-of", "json", str(path)], text=True, timeout=20)
        return out
    except Exception as e:
        return str(e)
