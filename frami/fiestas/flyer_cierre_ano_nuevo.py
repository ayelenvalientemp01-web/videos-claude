"""Flyer FRAMI: aviso de cierre por Año Nuevo (1080x1350).

Uso: python3 flyer_cierre_ano_nuevo.py <dir_fuentes> [salida]
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = sys.argv[1] if len(sys.argv) > 1 else "fonts"
SALIDA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, "entrega")
os.makedirs(SALIDA, exist_ok=True)

K = 2
W, H = 1080 * K, 1350 * K
CX = W / 2
AZUL = (10, 12, 82)
AZUL_OSC = (5, 7, 44)
ROJO = (226, 12, 52)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)
GRIS = (120, 124, 160)
M = 90 * K


def f(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), int(tam * K))


def fondo():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip(y / H, 0, 1)[..., None]
    base = np.array(AZUL, np.float32) * (1 - t) + np.array(AZUL_OSC, np.float32) * t
    d = np.sqrt((x - CX) ** 2 + (y - H * 0.08) ** 2) / (W * 0.75)
    g = np.clip(1 - d, 0, 1) ** 2 * 0.38
    base = base * (1 - g[..., None]) + np.array((60, 66, 170), np.float32) * g[..., None]
    return Image.fromarray(base.astype(np.uint8)).convert("RGBA")


def destello(d, cx, cy, r, col):
    a = r * 0.15
    pts = []
    for k in range(8):
        ang = math.pi / 4 * k - math.pi / 2
        rr = r if k % 2 == 0 else a
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=col)


def fuego(d, cx, cy, r, col, n=18, alpha=150):
    """Fuego artificial lineal y sutil."""
    for k in range(n):
        ang = 2 * math.pi * k / n + 0.1
        r0, r1 = r * 0.32, r * (0.86 if k % 2 else 1.0)
        p0 = (cx + r0 * math.cos(ang), cy + r0 * math.sin(ang))
        p1 = (cx + r1 * math.cos(ang), cy + r1 * math.sin(ang))
        d.line([p0, p1], fill=col + (alpha,), width=int(2.6 * K))
        e = 3.2 * K
        p2 = (cx + (r1 + 12 * K) * math.cos(ang), cy + (r1 + 12 * K) * math.sin(ang))
        d.ellipse((p2[0] - e, p2[1] - e, p2[0] + e, p2[1] + e), fill=col + (alpha,))


def decoracion(im):
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    fuego(d, 150 * K, 175 * K, 92 * K, AMARILLO, alpha=150)
    fuego(d, 938 * K, 140 * K, 112 * K, AMARILLO, n=22, alpha=130)
    fuego(d, 900 * K, 1262 * K, 62 * K, ROJO, n=14, alpha=150)
    fuego(d, 120 * K, 1215 * K, 46 * K, AMARILLO, n=12, alpha=120)
    for (x, y, r, a, col) in [(262, 92, 18, 230, BLANCO), (812, 262, 12, 200, AMARILLO),
                              (70, 330, 8, 160, BLANCO), (1012, 420, 9, 170, BLANCO),
                              (60, 860, 10, 160, AMARILLO), (1020, 960, 12, 180, BLANCO)]:
        destello(d, x * K, y * K, r * K, col + (a,))
    random.seed(11)
    for _ in range(40):
        x = random.choice([random.uniform(20, 240), random.uniform(840, 1060)]) * K
        y = random.uniform(30, 1330) * K
        rr = random.uniform(1.2, 2.6) * K
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 255, 255, random.randint(40, 110)))
    im.alpha_composite(capa)


def logo(alto):
    lg = Image.open(os.path.join(AQUI, "..", "recursos", "logo_frami.png")).convert("RGBA")
    r = alto / lg.height
    return lg.resize((round(lg.width * r), round(alto)), Image.LANCZOS)


def sombra(im, caja, radio, alpha=120):
    s = Image.new("L", im.size, 0)
    x0, y0, x1, y1 = caja
    ImageDraw.Draw(s).rounded_rectangle((x0, y0 + 16 * K, x1, y1 + 16 * K), radio, fill=alpha)
    s = s.filter(ImageFilter.GaussianBlur(28 * K))
    capa = Image.new("RGBA", im.size, (0, 0, 18, 255))
    capa.putalpha(s)
    im.alpha_composite(capa)


def espaciado(d, cx, y, txt, fn, col, track):
    anchos = [d.textlength(c, font=fn) for c in txt]
    total = sum(anchos) + track * (len(txt) - 1)
    x = cx - total / 2
    for c, w in zip(txt, anchos):
        d.text((x, y), c, font=fn, fill=col, anchor="ls")
        x += w + track
    return total


def tarjeta_dia(im, x0, y0, x1, y1, dia, num, mes):
    r = 30 * K
    sombra(im, (x0, y0, x1, y1), r)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x1, y1), r, fill=BLANCO)
    cx = (x0 + x1) / 2
    # franja superior roja con el día de la semana
    d.rounded_rectangle((x0, y0, x1, y0 + 70 * K), r, fill=ROJO)
    d.rectangle((x0, y0 + 40 * K, x1, y0 + 70 * K), fill=ROJO)
    espaciado(d, cx, y0 + 47 * K, dia, f("Poppins-Bold.ttf", 26), BLANCO, 4 * K)
    d.text((cx, y0 + 210 * K), num, font=f("Poppins-ExtraBold.ttf", 140), fill=AZUL, anchor="ms")
    espaciado(d, cx, y0 + 262 * K, mes, f("Poppins-SemiBold.ttf", 24), GRIS, 3 * K)


def main():
    im = fondo()
    decoracion(im)
    d = ImageDraw.Draw(im)

    lg = logo(150 * K)
    im.alpha_composite(lg, (int(CX - lg.width / 2), 64 * K))
    d = ImageDraw.Draw(im)

    # AVISO IMPORTANTE
    fa = f("Poppins-ExtraBold.ttf", 28)
    t = "AVISO IMPORTANTE"
    track = 5 * K
    tw = sum(d.textlength(c, font=fa) for c in t) + track * (len(t) - 1)
    py = 292 * K
    d.rounded_rectangle((CX - tw / 2 - 34 * K, py - 30 * K, CX + tw / 2 + 34 * K, py + 30 * K), 30 * K,
                        fill=ROJO)
    espaciado(d, CX, py + 10 * K, t, fa, BLANCO, track)

    d.text((CX, 390 * K), "Les informamos que los días:", font=f("Poppins-Regular.ttf", 32),
           fill=(214, 218, 245), anchor="ms")

    # días de cierre
    gap = 30 * K
    cw = (W - 2 * M - gap) / 2
    y0, y1 = 424 * K, 718 * K
    tarjeta_dia(im, M, y0, M + cw, y1, "JUEVES", "31", "DE DICIEMBRE")
    tarjeta_dia(im, M + cw + gap, y0, W - M, y1, "VIERNES", "1", "DE ENERO")

    d = ImageDraw.Draw(im)
    d.text((CX, 806 * K), "Permaneceremos cerrados.", font=f("Poppins-Bold.ttf", 44),
           fill=BLANCO, anchor="ms")

    # regreso
    d.text((CX, 900 * K), "Nos reencontramos el", font=f("Poppins-Regular.ttf", 32),
           fill=(214, 218, 245), anchor="ms")
    ry0, ry1 = 930 * K, 1140 * K
    sombra(im, (M, ry0, W - M, ry1), 34 * K, alpha=140)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((M, ry0, W - M, ry1), 34 * K, fill=AMARILLO)
    espaciado(d, CX, ry0 + 66 * K, "LUNES", f("Poppins-Bold.ttf", 32), AZUL, 8 * K)
    d.text((CX, ry0 + 170 * K), "4 DE ENERO", font=f("Poppins-ExtraBold.ttf", 98), fill=AZUL, anchor="ms")
    d.text((CX, 1208 * K), "en nuestro horario habitual.", font=f("Poppins-Regular.ttf", 32),
           fill=(214, 218, 245), anchor="ms")

    out = im.convert("RGB").resize((1080, 1350), Image.LANCZOS)
    ruta = os.path.join(SALIDA, "frami_cierre_ano_nuevo.png")
    out.save(ruta)
    print(ruta)


if __name__ == "__main__":
    main()
