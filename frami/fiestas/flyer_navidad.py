"""Flyer FRAMI: saludo de Navidad (post 1080x1080 e historia 1080x1920).

Fondo: foto generada con Canva IA (fotos/navidad_cuad.jpg, navidad_hist.jpg).
Uso: python3 flyer_navidad.py <dir_fuentes> [salida]
"""
import math
import os
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = sys.argv[1] if len(sys.argv) > 1 else "fonts"
SALIDA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, "entrega")
os.makedirs(SALIDA, exist_ok=True)

K = 2
W = 1080 * K
AZUL_OSC = (5, 7, 44)
ROJO = (226, 12, 52)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)

FRASE = ["Que la luz de la Navidad ilumine tu camino",
         "y te guíe hacia un año nuevo lleno",
         "de éxitos y alegrías."]


def f(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), int(tam * K))


def espaciado(d, cx, y, txt, fn, col, track):
    """Texto centrado con espaciado entre letras."""
    anchos = [d.textlength(c, font=fn) for c in txt]
    total = sum(anchos) + track * (len(txt) - 1)
    x = cx - total / 2
    for c, w in zip(txt, anchos):
        d.text((x, y), c, font=fn, fill=col, anchor="ls")
        x += w + track


def destello(d, cx, cy, r, col):
    a = r * 0.14
    pts = []
    for k in range(8):
        ang = math.pi / 4 * k - math.pi / 2
        rr = r if k % 2 == 0 else a
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=col)


def preparar_fondo(foto, H, corte0, corte1, centro_txt, alto_txt):
    """Desenfoca la parte alta (bokeh) y oscurece en azul para el texto."""
    im = Image.open(foto).convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(im, np.float32)
    y = np.arange(H, dtype=np.float32)[:, None, None]
    m = np.clip((corte1 - y) / (corte1 - corte0), 0, 1)
    m = m * m * (3 - 2 * m)
    # bokeh: base muy desenfocada + discos a partir de los puntos de luz
    base = cv2.GaussianBlur(a, (0, 0), 22 * K)
    lum = a.mean(axis=2)
    luz = np.clip((lum - 150) / 105, 0, 1)
    rr = 26 * K
    ker = np.zeros((2 * rr + 1, 2 * rr + 1), np.float32)
    cv2.circle(ker, (rr, rr), rr, 1.0, -1, lineType=cv2.LINE_AA)
    ker = cv2.GaussianBlur(ker, (0, 0), 2.2 * K)
    ker /= ker.sum() / 26.0
    disco = cv2.filter2D(luz, -1, ker)
    disco = np.clip(disco, 0, 1.4)[..., None]
    col = cv2.GaussianBlur(a, (0, 0), 6 * K)
    col = col / np.maximum(col.max(axis=2, keepdims=True), 1) * 255
    bok = base * 0.75 + disco * (col * 0.55 + np.array((255, 205, 130), np.float32) * 0.45) * 0.62
    out = a * (1 - m) + np.clip(bok, 0, 255) * m
    # velo azul noche suave, más fuerte en el centro donde va el texto
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    rc = np.sqrt(((xx - W / 2) / (W * 0.42)) ** 2 + ((yy - centro_txt) / (alto_txt)) ** 2)
    v = (0.22 + 0.42 * np.clip(1 - rc, 0, 1)[..., None]) * m + 0.18
    out = out * (1 - v) + np.array(AZUL_OSC, np.float32) * v
    # viñeta
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.45) / (H * 0.75)) ** 2)
    vg = np.clip((r - 0.55) / 0.6, 0, 1)[..., None] * 0.55
    out = out * (1 - vg) + np.array((2, 3, 20), np.float32) * vg
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")


def logo(alto):
    lg = Image.open(os.path.join(AQUI, "..", "recursos", "fiestas", "logo_frami_navidad.png")).convert("RGBA")
    r = alto / lg.height
    return lg.resize((round(lg.width * r), round(alto)), Image.LANCZOS)


def flyer(H_px, foto, nombre, lay):
    H = H_px * K
    im = preparar_fondo(foto, H, lay["c0"] * K, lay["c1"] * K, lay["ctxt"] * K, lay["htxt"] * K)

    # marco fino tipo vidrio
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    ins = lay["marco"] * K
    d.rounded_rectangle((ins, lay["marco_top"] * K, W - ins, H - lay["marco_bot"] * K),
                        26 * K, outline=(255, 255, 255, 90), width=2 * K)
    for (x, y, r, a, col) in lay["destellos"]:
        destello(d, x * K, y * K, r * K, col + (a,))
    im.alpha_composite(capa)
    d = ImageDraw.Draw(im)
    cx = W / 2

    lg = logo(lay["logo_h"] * K)
    im.alpha_composite(lg, (int(cx - lg.width / 2), lay["logo_y"] * K))

    y = lay["y"] * K
    espaciado(d, cx, y, "DESDE FRAMI TE DESEAMOS UNA", f("Poppins-SemiBold.ttf", lay["t1"]), AMARILLO, 7 * K)
    y += lay["t2"] * 1.12 * K
    fn = f("Poppins-Bold.ttf", lay["t2"])
    fn2 = f("Poppins-ExtraBold.ttf", lay["t2"])
    w1 = d.textlength("Feliz ", font=fn)
    w2 = d.textlength("Navidad", font=fn2)
    x0 = cx - (w1 + w2) / 2
    d.text((x0, y), "Feliz ", font=fn, fill=BLANCO, anchor="ls")
    d.text((x0 + w1, y), "Navidad", font=fn2, fill=AMARILLO, anchor="ls")
    y += lay["t3"] * 2.4 * K
    espaciado(d, cx, y, "Y PRÓSPERO AÑO NUEVO", f("Poppins-SemiBold.ttf", lay["t3"]), BLANCO, 6 * K)
    y += 34 * K
    d.rounded_rectangle((cx - 28 * K, y, cx + 28 * K, y + 5 * K), 3 * K, fill=ROJO)
    y += lay["t4"] * 2.3 * K
    fr = f("Poppins-Regular.ttf", lay["t4"])
    for ln in FRASE:
        d.text((cx, y), ln, font=fr, fill=(232, 234, 248), anchor="ms")
        y += lay["t4"] * 1.55 * K

    espaciado(d, cx, lay["firma_y"] * K, "FRAMI PRODUCTORES ASESORES",
              f("Poppins-SemiBold.ttf", lay["t5"]), BLANCO, 4 * K)

    out = im.convert("RGB").resize((1080, H_px), Image.LANCZOS)
    ruta = os.path.join(SALIDA, nombre)
    out.save(ruta)
    print(ruta)


CUAD = dict(ctxt=300, htxt=260, c0=560, c1=700, marco=40, marco_top=40, marco_bot=40, logo_h=205, logo_y=34,
            y=292, t1=22, t2=96, t3=24, t4=24, t5=19, firma_y=1012,
            destellos=[(150, 150, 26, 230, BLANCO), (196, 214, 10, 180, AMARILLO),
                       (930, 176, 20, 220, AMARILLO), (884, 236, 8, 170, BLANCO),
                       (968, 560, 12, 160, BLANCO)])
HIST = dict(ctxt=640, htxt=420, c0=1080, c1=1240, marco=44, marco_top=200, marco_bot=200, logo_h=280, logo_y=250,
            y=650, t1=26, t2=110, t3=28, t4=28, t5=21, firma_y=1640,
            destellos=[(170, 380, 30, 230, BLANCO), (220, 456, 11, 180, AMARILLO),
                       (910, 420, 22, 220, AMARILLO), (862, 486, 9, 170, BLANCO),
                       (940, 1100, 14, 160, BLANCO), (140, 1060, 10, 150, AMARILLO)])

if __name__ == "__main__":
    flyer(1080, os.path.join(AQUI, "fotos", "navidad_cuad.jpg"), "frami_navidad_post.png", CUAD)
    flyer(1920, os.path.join(AQUI, "fotos", "navidad_hist.jpg"), "frami_navidad_historia.png", HIST)
