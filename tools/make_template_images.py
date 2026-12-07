"""Genera las imágenes de muestra de las 12 plantillas en
static/img/templates/<id>.jpg con Pillow (gradiente + título, sin internet).

Se ejecuta al arrancar la app si falta alguna imagen (ver config.py) y
también se puede lanzar a mano:  python3 tools/make_template_images.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

W, H = 640, 360
# id -> (color1, color2, letra grande, subtítulo)
PALETTE = {
    "devocional": ((30, 27, 75), (124, 58, 237), "D", "Devocional diario"),
    "noticia": ((8, 51, 68), (6, 182, 212), "N", "Noticia rápida"),
    "promo": ((12, 74, 110), (245, 197, 66), "P", "Promo de negocio"),
    "historia": ((69, 26, 3), (234, 88, 12), "H", "Historia bíblica"),
    "motivacional": ((69, 10, 10), (239, 68, 68), "M", "Motivacional"),
    "tutorial": ((19, 78, 74), (45, 212, 191), "T", "Tutorial paso a paso"),
    "musica": ((24, 24, 27), (168, 85, 247), "♪", "Video musical"),
    "cumpleanos": ((76, 29, 149), (236, 72, 153), "C", "Cumpleaños"),
    "negocio": ((15, 23, 42), (59, 130, 246), "N", "Negocio / Ventas"),
    "educativo": ((20, 83, 45), (34, 197, 94), "E", "Educativo"),
    "deportes": ((30, 58, 138), (34, 211, 238), "D", "Deportes"),
    "cocina": ((120, 53, 15), (251, 146, 60), "C", "Receta de cocina"),
}


def _font(size, bold=True):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    for p in (f"/usr/share/fonts/truetype/dejavu/{name}",
              f"/usr/share/fonts/TTF/{name}"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def make_one(tid, c1, c2, letter, title, out):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):  # gradiente vertical
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3)))
    # círculos decorativos
    for (x, y, r, a) in ((520, 60, 130, 40), (60, 300, 110, 30), (560, 300, 80, 25)):
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(ov).ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, a))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        d = ImageDraw.Draw(img)
    d.text((36, 36), letter, font=_font(150), fill=(255, 255, 255))
    d.text((36, 216), title, font=_font(44), fill=(255, 255, 255))
    d.text((38, 272), "Motion Graphics Studio", font=_font(22, bold=False), fill=(255, 255, 255))
    d.rectangle([36, 310, 220, 314], fill=(255, 255, 255))
    img.save(out, "JPEG", quality=88)
    return out


def main():
    outdir = Path(__file__).resolve().parent.parent / "static" / "img" / "templates"
    outdir.mkdir(parents=True, exist_ok=True)
    made = []
    for tid, (c1, c2, letter, title) in PALETTE.items():
        p = outdir / f"{tid}.jpg"
        make_one(tid, c1, c2, letter, title, p)
        made.append(str(p))
    print(f"Generadas {len(made)} imágenes en {outdir}")
    return made


if __name__ == "__main__":
    main()
