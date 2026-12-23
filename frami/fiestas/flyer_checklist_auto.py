"""Flyer FRAMI: checklist del seguro antes de usar el auto en las fiestas (1080x1080).

Uso: python3 flyer_checklist_auto.py <dir_fuentes> [salida]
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
W = H = 1080 * K
AZUL = (10, 12, 82)
AZUL_OSC = (5, 7, 44)
ROJO = (226, 12, 52)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)
TINTA = (28, 32, 86)
M = 64 * K

ITEMS = [
    ([("Verificá que tengas el ", 0), ("seguro pago", 1), (".", 0)], True),
    ([("Comprobá que tu ", 0), ("póliza esté vigente", 1), (".", 0)], True),
    ([("Tené a mano tu ", 0), ("tarjeta del seguro", 1), (".", 0)], False),
    ([("Asegurate de contar con la ", 0), ("información necesaria", 1),
      ("\n", 0), ("ante cualquier eventualidad.", 0)], False),
]


def f(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), int(tam * K))


def fondo():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip(y / H, 0, 1)[..., None]
    base = np.array(AZUL, np.float32) * (1 - t) + np.array(AZUL_OSC, np.float32) * t
    d = np.sqrt((x - W * 0.85) ** 2 + (y - H * 0.08) ** 2) / (W * 0.6)
    g = np.clip(1 - d, 0, 1) ** 2.2 * 0.32
    base = base * (1 - g[..., None]) + np.array((60, 66, 170), np.float32) * g[..., None]
    return Image.fromarray(base.astype(np.uint8)).convert("RGBA")


def destello(d, cx, cy, r, col):
    a = r * 0.16
    pts = []
    for k in range(8):
        ang = math.pi / 4 * k - math.pi / 2
        rr = r if k % 2 == 0 else a
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=col)


def ruta(im):
    """Ruta en perspectiva, sutil, arriba a la derecha."""
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    fx, fy = 860 * K, 40 * K          # punto de fuga
    bx, by = 1080 * K, 470 * K        # centro de la ruta en el borde
    ancho = 300 * K
    izq = (bx - ancho / 2, by)
    der = (bx + ancho / 2, by)
    d.polygon([(fx - 4 * K, fy), (fx + 4 * K, fy), der, izq], fill=(255, 255, 255, 16))
    d.line([(fx - 4 * K, fy), izq], fill=(255, 255, 255, 60), width=3 * K)
    d.line([(fx + 4 * K, fy), der], fill=(255, 255, 255, 60), width=3 * K)
    # líneas centrales discontinuas, más grandes al acercarse
    n = 9
    for i in range(n):
        t0 = (i / n) ** 1.7
        t1 = ((i + 0.55) / n) ** 1.7
        p0 = (fx + (bx - fx) * t0, fy + (by - fy) * t0)
        p1 = (fx + (bx - fx) * t1, fy + (by - fy) * t1)
        w = max(2, int((2 + 12 * t1) * K))
        d.line([p0, p1], fill=AMARILLO + (int(90 + 140 * t1),), width=w)
    # degradado para que la ruta se funda con el fondo
    capa = capa.filter(ImageFilter.GaussianBlur(0.6 * K))
    y = np.arange(H, dtype=np.float32)[:, None]
    fade = np.clip(1 - (y - 330 * K) / (140 * K), 0, 1) * np.clip((y - 20 * K) / (80 * K), 0, 1)
    a = np.asarray(capa.split()[3], np.float32) * fade
    capa.putalpha(Image.fromarray(a.astype(np.uint8)))
    im.alpha_composite(capa)
    # destellos festivos
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    for (x, y0, r, al, col) in [(985, 96, 22, 240, AMARILLO), (1030, 170, 9, 190, BLANCO),
                                (760, 128, 8, 160, BLANCO), (930, 300, 7, 150, AMARILLO)]:
        destello(d, x * K, y0 * K, r * K, col + (al,))
    random.seed(7)
    for _ in range(26):
        x = random.uniform(700, 1060) * K
        yy = random.uniform(20, 400) * K
        rr = random.uniform(1.2, 2.4) * K
        d.ellipse((x - rr, yy - rr, x + rr, yy + rr), fill=(255, 255, 255, random.randint(40, 100)))
    im.alpha_composite(capa)


def logo(alto):
    lg = Image.open(os.path.join(AQUI, "..", "recursos", "logo_frami.png")).convert("RGBA")
    r = alto / lg.height
    return lg.resize((round(lg.width * r), round(alto)), Image.LANCZOS)


def check(d, cx, cy, r, relleno):
    if relleno:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ROJO)
        col = BLANCO
    else:
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=AZUL, width=3 * K)
        col = AZUL
    w = int(4.2 * K)
    d.line([(cx - r * 0.42, cy + r * 0.02), (cx - r * 0.1, cy + r * 0.34),
            (cx + r * 0.46, cy - r * 0.32)], fill=col, width=w, joint="curve")


def texto_mixto(d, x, y, partes, tam, col):
    fr = f("Poppins-Regular.ttf", tam)
    fb = f("Poppins-Bold.ttf", tam)
    x0 = x
    for txt, b in partes:
        if txt == "\n":
            x = x0
            y += tam * 1.42 * K
            continue
        fn = fb if b else fr
        d.text((x, y), txt, font=fn, fill=col, anchor="ls")
        x += d.textlength(txt, font=fn)


def tarjeta(im, x0, y0, x1, y1):
    radio = 30 * K
    s = Image.new("L", im.size, 0)
    ImageDraw.Draw(s).rounded_rectangle((x0, y0 + 18 * K, x1, y1 + 18 * K), radio, fill=110)
    s = s.filter(ImageFilter.GaussianBlur(30 * K))
    sombra = Image.new("RGBA", im.size, (0, 0, 18, 255))
    sombra.putalpha(s)
    im.alpha_composite(sombra)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x1, y1), radio, fill=BLANCO)

    pad = 30 * K
    # encabezado de la tarjeta
    hy = y0 + 54 * K
    d.text((x0 + pad + 6 * K, hy), "CHECKLIST ANTES DE SALIR", font=f("Poppins-Bold.ttf", 21),
           fill=AZUL, anchor="lm")
    d.text((x1 - pad - 6 * K, hy), "4 pasos", font=f("Poppins-Medium.ttf", 19),
           fill=(130, 134, 170), anchor="rm")
    d.line((x0 + pad, y0 + 96 * K, x1 - pad, y0 + 96 * K), fill=(228, 230, 240), width=2 * K)

    fy = y0 + 112 * K
    altos = [80, 80, 80, 104]
    for (partes, clave), h in zip(ITEMS, altos):
        h *= K
        if clave:
            d.rounded_rectangle((x0 + 16 * K, fy, x1 - 16 * K, fy + h - 10 * K), 18 * K,
                                fill=(253, 237, 241))
        cy = fy + (h - 10 * K) / 2
        check(d, x0 + pad + 30 * K, cy, 21 * K, clave)
        lineas = 2 if any(t == "\n" for t, _ in partes) else 1
        ty = cy + 10 * K - (lineas - 1) * 19 * K
        texto_mixto(d, x0 + pad + 74 * K, ty, partes, 27, TINTA)
        if clave:
            fp = f("Poppins-Bold.ttf", 16)
            tw = d.textlength("CLAVE", font=fp)
            px1 = x1 - pad - 6 * K
            px0 = px1 - tw - 30 * K
            d.rounded_rectangle((px0, cy - 17 * K, px1, cy + 17 * K), 17 * K, fill=ROJO)
            d.text(((px0 + px1) / 2, cy + 1 * K), "CLAVE", font=fp, fill=BLANCO, anchor="mm")
        fy += h


def main():
    im = fondo()
    ruta(im)
    d = ImageDraw.Draw(im)

    lg = logo(128 * K)
    im.alpha_composite(lg, (M, 54 * K))
    ex = M + lg.width + 30 * K
    ey = 54 + 128 / 2
    d.text((ex, (ey - 8) * K), "RECORDATORIO DE FIESTAS", font=f("Poppins-SemiBold.ttf", 24),
           fill=AMARILLO, anchor="ls")
    d.text((ex, (ey + 30) * K), "Antes de salir a la ruta", font=f("Poppins-Regular.ttf", 25),
           fill=(214, 218, 245), anchor="ls")

    ft = f("Poppins-Bold.ttf", 56)
    ty = 290 * K
    d.text((M - 3 * K, ty), "¿Vas a ocupar el auto", font=ft, fill=BLANCO, anchor="ls")
    d.text((M - 3 * K, ty + 64 * K), "estas fiestas?", font=ft, fill=BLANCO, anchor="ls")
    d.text((M - 1 * K, ty + 118 * K), "¡Antes de salir, revisá que tengas todo en orden!",
           font=f("Poppins-SemiBold.ttf", 29), fill=AMARILLO, anchor="ls")

    tarjeta(im, M, 440 * K, W - M, 912 * K)

    d = ImageDraw.Draw(im)
    cy = 966 * K
    d.rounded_rectangle((M, cy - 26 * K, M + 6 * K, cy + 54 * K), 3 * K, fill=AMARILLO)
    d.text((M + 26 * K, cy), "En estas fiestas, viajá tranquilo y disfrutá de cada momento.",
           font=f("Poppins-Regular.ttf", 25), fill=(222, 226, 248), anchor="lm")
    fb = f("Poppins-Bold.ttf", 27)
    t1 = "¡Desde FRAMI te deseamos "
    d.text((M + 26 * K, cy + 40 * K), t1, font=fb, fill=BLANCO, anchor="lm")
    d.text((M + 26 * K + d.textlength(t1, font=fb), cy + 40 * K), "felices fiestas!", font=fb,
           fill=AMARILLO, anchor="lm")

    out = im.convert("RGB").resize((1080, 1080), Image.LANCZOS)
    ruta_out = os.path.join(SALIDA, "frami_checklist_auto_fiestas.png")
    out.save(ruta_out)
    print(ruta_out)


if __name__ == "__main__":
    main()
