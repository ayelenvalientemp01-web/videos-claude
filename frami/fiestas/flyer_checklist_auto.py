"""Flyer FRAMI: checklist del seguro antes de usar el auto en las fiestas (1080x1080).

Fondo: foto provista por la clienta (recursos/fiestas/familia_auto.jpg), desenfocada.
Uso: python3 flyer_checklist_auto.py <dir_fuentes> [salida]
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = sys.argv[1] if len(sys.argv) > 1 else "fonts"
SALIDA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, "entrega")
os.makedirs(SALIDA, exist_ok=True)

K = 2
W = H = 1080 * K
AZUL = (10, 12, 82)
AZUL_OSC = (5, 7, 44)
ROJO = (226, 12, 52)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)
M = 56 * K

ITEMS = [
    ("01", [("Verificá que tengas el", 0), ("seguro pago.", 1)], True, "pago"),
    ("02", [("Comprobá que tu", 0), ("póliza esté vigente.", 1)], True, "escudo"),
    ("03", [("Tené a mano tu", 0), ("tarjeta del seguro.", 1)], False, "tarjeta"),
    ("04", [("Asegurate de contar con la", 0), ("información necesaria", 1),
            ("ante cualquier eventualidad.", 0)], False, "info"),
]


def f(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), int(tam * K))


def fondo():
    im = Image.open(os.path.join(AQUI, "..", "recursos", "fiestas", "familia_auto.jpg")).convert("RGB")
    # recorte cuadrado centrado en la familia y los regalos
    im = im.crop((70, 0, 470, 400)).resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(5 * K))
    a = np.asarray(im, np.float32)
    y = np.arange(H, dtype=np.float32)[:, None, None] / H
    # velo azul: suave arriba, fuerte abajo donde va la info
    v = 0.30 + 0.62 * np.clip((y - 0.18) / 0.45, 0, 1) ** 1.2
    out = a * (1 - v) + np.array(AZUL_OSC, np.float32) * v
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")


def logo(alto):
    lg = Image.open(os.path.join(AQUI, "..", "recursos", "logo_frami.png")).convert("RGBA")
    r = alto / lg.height
    return lg.resize((round(lg.width * r), round(alto)), Image.LANCZOS)


def sombra_texto(im, xy, txt, fn, anchor="ls", blur=10, alpha=150):
    s = Image.new("L", im.size, 0)
    ImageDraw.Draw(s).text((xy[0], xy[1] + 4 * K), txt, font=fn, fill=alpha, anchor=anchor)
    s = s.filter(ImageFilter.GaussianBlur(blur * K))
    capa = Image.new("RGBA", im.size, (0, 0, 20, 255))
    capa.putalpha(s)
    im.alpha_composite(capa)


def sticker(im, cx, cy, r):
    capa = Image.new("RGBA", (int(r * 2.6), int(r * 2.6)), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    c = capa.width / 2
    # borde dentado tipo sello
    pts = []
    n = 28
    for k in range(n * 2):
        ang = math.pi * k / n
        rr = r if k % 2 == 0 else r * 0.93
        pts.append((c + rr * math.cos(ang), c + rr * math.sin(ang)))
    d.polygon(pts, fill=ROJO)
    d.ellipse((c - r * 0.80, c - r * 0.80, c + r * 0.80, c + r * 0.80),
              outline=(255, 255, 255, 170), width=int(2 * K))
    d.text((c, c - r * 0.30), "ANTES DE", font=f("Poppins-SemiBold.ttf", 17), fill=BLANCO, anchor="mm")
    d.text((c, c - r * 0.02), "SALIR", font=f("Poppins-SemiBold.ttf", 17), fill=BLANCO, anchor="mm")
    d.text((c, c + r * 0.36), "¡REVISÁ!", font=f("Poppins-ExtraBold.ttf", 30), fill=AMARILLO, anchor="mm")
    capa = capa.rotate(12, resample=Image.BICUBIC)
    s = Image.new("RGBA", capa.size, (0, 0, 20, 0))
    s.putalpha(capa.split()[3].point(lambda v: v * 0.5).filter(ImageFilter.GaussianBlur(10 * K)))
    im.alpha_composite(s, (int(cx - c), int(cy - c + 10 * K)))
    im.alpha_composite(capa, (int(cx - c), int(cy - c)))


def icono(d, kind, cx, cy, r, col):
    w = int(3.4 * K)
    if kind == "pago":  # comprobante con tilde
        d.rounded_rectangle((cx - r * 0.5, cy - r * 0.62, cx + r * 0.5, cy + r * 0.62),
                            int(r * 0.12), outline=col, width=w)
        d.line((cx - r * 0.28, cy - r * 0.3, cx + r * 0.28, cy - r * 0.3), fill=col, width=w)
        d.line([(cx - r * 0.24, cy + r * 0.12), (cx - r * 0.05, cy + r * 0.32),
                (cx + r * 0.28, cy - r * 0.04)], fill=col, width=w, joint="curve")
    elif kind == "escudo":
        pts = [(cx, cy - r * 0.66), (cx + r * 0.55, cy - r * 0.42), (cx + r * 0.5, cy + r * 0.1),
               (cx, cy + r * 0.68), (cx - r * 0.5, cy + r * 0.1), (cx - r * 0.55, cy - r * 0.42)]
        d.line(pts + [pts[0]], fill=col, width=w, joint="curve")
        d.line([(cx - r * 0.22, cy), (cx - r * 0.04, cy + r * 0.2), (cx + r * 0.26, cy - r * 0.16)],
               fill=col, width=w, joint="curve")
    elif kind == "tarjeta":
        d.rounded_rectangle((cx - r * 0.66, cy - r * 0.44, cx + r * 0.66, cy + r * 0.44),
                            int(r * 0.12), outline=col, width=w)
        d.line((cx - r * 0.66, cy - r * 0.16, cx + r * 0.66, cy - r * 0.16), fill=col, width=w)
        d.line((cx - r * 0.42, cy + r * 0.18, cx - r * 0.04, cy + r * 0.18), fill=col, width=w)
    else:  # info
        d.ellipse((cx - r * 0.6, cy - r * 0.6, cx + r * 0.6, cy + r * 0.6), outline=col, width=w)
        d.ellipse((cx - r * 0.07, cy - r * 0.36, cx + r * 0.07, cy - r * 0.22), fill=col)
        d.line((cx, cy - r * 0.08, cx, cy + r * 0.34), fill=col, width=int(w * 1.1))


def envolver(d, partes, ancho, tam):
    """Arma líneas con palabras normales y en negrita."""
    fr = f("Poppins-Regular.ttf", tam)
    fb = f("Poppins-Bold.ttf", tam)
    lineas, actual, x = [], [], 0
    esp = d.textlength(" ", font=fr)
    for txt, b in partes:
        for pal in txt.split(" "):
            fn = fb if b else fr
            w = d.textlength(pal, font=fn)
            if actual and x + esp + w > ancho:
                lineas.append(actual)
                actual, x = [], 0
            if actual:
                x += esp
            actual.append((pal, fn))
            x += w
    lineas.append(actual)
    return lineas, esp


def tile(im, x0, y0, x1, y1, num, partes, clave, kind):
    s = Image.new("L", im.size, 0)
    ImageDraw.Draw(s).rounded_rectangle((x0, y0 + 10 * K, x1, y1 + 10 * K), 22 * K, fill=120)
    s = s.filter(ImageFilter.GaussianBlur(16 * K))
    capa = Image.new("RGBA", im.size, (0, 0, 20, 255))
    capa.putalpha(s)
    im.alpha_composite(capa)
    d = ImageDraw.Draw(im)
    fondo_t = ROJO if clave else BLANCO
    tinta = BLANCO if clave else AZUL
    d.rounded_rectangle((x0, y0, x1, y1), 22 * K, fill=fondo_t)
    cy = (y0 + y1) / 2
    r = 32 * K
    icx = x0 + 22 * K + r
    d.ellipse((icx - r, cy - r, icx + r, cy + r), fill=BLANCO if clave else (233, 235, 248))
    icono(d, kind, icx, cy, r, ROJO if clave else AZUL)
    tx = icx + r + 20 * K
    tam = 23
    lh = tam * 1.38 * K
    y = cy - lh * (len(partes) - 1) / 2 + 9 * K
    for txt, bold in partes:
        fn = f("Poppins-Bold.ttf" if bold else "Poppins-Regular.ttf", tam)
        d.text((tx, y), txt, font=fn, fill=tinta, anchor="ls")
        y += lh


def main():
    im = fondo()

    lg = logo(118 * K)
    im.alpha_composite(lg, (M, 48 * K))
    sticker(im, 930 * K, 150 * K, 104 * K)

    # titular grande
    fh = f("Poppins-ExtraBold.ttf", 66)
    y1, y2 = 432 * K, 506 * K
    for (txt, y) in (("¿Vas a ocupar el auto", y1), ("estas fiestas?", y2)):
        sombra_texto(im, (M - 3 * K, y), txt, fh)
    d = ImageDraw.Draw(im)
    d.text((M - 3 * K, y1), "¿Vas a ocupar el auto", font=fh, fill=BLANCO, anchor="ls")
    d.text((M - 3 * K, y2), "estas fiestas?", font=fh, fill=AMARILLO, anchor="ls")

    # bajada en franja amarilla
    fs = f("Poppins-Bold.ttf", 25)
    t = "¡Antes de salir, revisá que tengas todo en orden!"
    tw = d.textlength(t, font=fs)
    py = 552 * K
    d.rounded_rectangle((M, py, M + tw + 44 * K, py + 52 * K), 26 * K, fill=AMARILLO)
    d.text((M + 22 * K, py + 27 * K), t, font=fs, fill=AZUL, anchor="lm")

    # checklist 2x2
    gap = 18 * K
    tw2 = (W - 2 * M - gap) / 2
    th = 132 * K
    gy = 636 * K
    pos = [(0, 0), (1, 0), (0, 1), (1, 1)]
    for (num, partes, clave, kind), (cx, cy) in zip(ITEMS, pos):
        x0 = M + cx * (tw2 + gap)
        y0 = gy + cy * (th + gap)
        tile(im, x0, y0, x0 + tw2, y0 + th, num, partes, clave, kind)

    # cierre
    d = ImageDraw.Draw(im)
    cy = 966 * K
    d.text((W / 2, cy), "En estas fiestas, viajá tranquilo y disfrutá de cada momento.",
           font=f("Poppins-Regular.ttf", 24), fill=(226, 230, 250), anchor="ms")
    fb = f("Poppins-Bold.ttf", 28)
    a, b = "¡Desde FRAMI te deseamos ", "felices fiestas!"
    wa, wb = d.textlength(a, font=fb), d.textlength(b, font=fb)
    x = W / 2 - (wa + wb) / 2
    d.text((x, cy + 44 * K), a, font=fb, fill=BLANCO, anchor="ls")
    d.text((x + wa, cy + 44 * K), b, font=fb, fill=AMARILLO, anchor="ls")

    out = im.convert("RGB").resize((1080, 1080), Image.LANCZOS)
    ruta_out = os.path.join(SALIDA, "frami_checklist_auto_fiestas.png")
    out.save(ruta_out)
    print(ruta_out)


if __name__ == "__main__":
    main()
