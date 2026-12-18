"""Placa 1 del carrusel navideño de FRAMI, sobre la foto que pasó la clienta (mano verde con el
sobre cerrado). La foto se amplía x4 con Real-ESRGAN, se recorta del fondo violeta, se pone sobre
el rojo común de las 2 placas, y el texto y el sello verdes del sobre se pasan a los colores de
FRAMI (azul y rojo) manteniendo el entintado original. Logo FRAMI abajo a la izquierda.

Uso: python3 carrusel_grinch_sobre.py <dir_fuentes> <dir_salida> <modelo_x4v3.onnx>
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageFilter

from carrusel_grinch_carta import (AZUL, H, ROJO, W, a_img, fondo_frami, plumear, quitar_violeta,
                                   recorte)

FOTO = "../recursos/grinch/mano_sobre_cerrado.jpg"
LOGO = "../recursos/logo_frami.png"
X = 4                                         # factor de la ampliación
SELLO = (355, 312, 34)                        # centro y radio del sello (px de la foto original)
ZONA_TINTA = [(185, 262), (560, 200), (585, 420), (190, 480)]


def ampliar(modelo):
    sys.path.insert(0, "../../rabbit/historia_picada")
    from historia_picada import esrgan
    return np.asarray(esrgan(Image.open(FOTO), modelo).convert("RGB"))


def recolorear_tinta(a):
    """Pasa la tinta verde del sobre a azul (texto) y rojo (sello), con su misma cantidad."""
    h, w = a.shape[:2]
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    Hh, S = hsv[..., 0].astype(int), hsv[..., 1].astype(int)
    zona = np.zeros((h, w), np.uint8)
    cv2.fillConvexPoly(zona, (np.array(ZONA_TINTA) * X).astype(np.int32), 255)
    tinta = (Hh >= 50) & (Hh <= 95) & (S > 45) & (zona > 0)
    tinta = cv2.dilate(tinta.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    af = a.astype(np.float32)
    # color del papel alrededor (promedio local de lo que no es tinta)
    papel_m = ((zona > 0) & ~tinta).astype(np.float32)
    num = cv2.GaussianBlur(af * papel_m[..., None], (0, 0), 25)
    den = cv2.GaussianBlur(papel_m, (0, 0), 25)[..., None] + 1e-4
    P = num / den
    I = np.array((28, 96, 58), np.float32)                       # verde de la tinta original
    d = P - I
    t = np.clip(((P - af) * d).sum(-1) / ((d * d).sum(-1) + 1e-3), 0, 1)
    t = t * tinta
    sx, sy, sr = [v * X for v in SELLO]
    yy, xx = np.mgrid[0:h, 0:w]
    en_sello = ((xx - sx) ** 2 + (yy - sy) ** 2) < (sr * 1.15) ** 2
    nuevo = np.where(en_sello[..., None], np.array(ROJO, np.float32), np.array(AZUL, np.float32))
    return af * (1 - t[..., None]) + nuevo * t[..., None]


def main():
    fd, salida, modelo = sys.argv[1:4]
    a = ampliar(modelo)
    alfa = recorte(a, sat_min=28)
    # halos grises/lavanda de la foto original: arriba del puño solo queda pelo verde o papel
    hsv = cv2.cvtColor(a, cv2.COLOR_RGB2HSV)
    Hh, S, V = [hsv[..., i].astype(int) for i in range(3)]
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    verde = (Hh >= 18) & (Hh <= 60) & (S > 45)
    papel = (r > 170) & (r >= g) & (g >= b - 4) & (S < 70)
    ok = (verde | papel).astype(np.uint8)
    ok = cv2.morphologyEx(ok, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    ok = cv2.erode(ok, np.ones((3, 3), np.uint8))
    ok[1700:] = 1
    sobre = np.zeros_like(ok)
    cv2.fillConvexPoly(sobre, (np.array([(118, 222), (557, 147), (610, 415), (165, 495)]) * X)
                       .astype(np.int32), 1)
    ok = np.maximum(ok, cv2.erode(sobre, np.ones((9, 9), np.uint8)))
    alfa = alfa * plumear(ok.astype(np.float32), 1.5)
    col = recolorear_tinta(a)
    col = quitar_violeta(col, alfa)
    # encuadre: el puño sale por el borde de abajo
    s = 1.9 / X
    fw, fh = int(a.shape[1] * s), int(a.shape[0] * s)
    fig = a_img(col).resize((fw, fh), Image.LANCZOS).convert("RGBA")
    al = a_img(alfa * 255).resize((fw, fh), Image.LANCZOS)
    fig.putalpha(al)
    dx, dy = -161, H - fh
    img = fondo_frami()
    m = Image.new("L", (W, H), 0)
    m.paste(al, (dx, dy))
    sh = Image.new("RGBA", (W, H), (40, 0, 5, 0))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(26)).point(lambda v: v * 110 // 255))
    img.alpha_composite(sh, (12, 22))
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    capa.paste(fig, (dx, dy))
    img.alpha_composite(capa)
    # logo abajo a la izquierda
    lg = Image.open(LOGO).convert("RGBA")
    lh = 118
    lg = lg.resize((int(lg.width * lh / lg.height), lh), Image.LANCZOS)
    s2 = Image.new("RGBA", lg.size, (60, 0, 0, 0))
    s2.putalpha(lg.split()[3].filter(ImageFilter.GaussianBlur(8)).point(lambda v: v * 90 // 255))
    img.alpha_composite(s2, (66, 72))
    img.alpha_composite(lg, (64, 64))
    arr = np.asarray(img.convert("RGB"), np.float32)
    arr = arr + np.random.default_rng(4).normal(0, 1.4, arr.shape[:2])[..., None]
    a_img(arr).save(f"{salida}/frami_navidad_grinch_1.png")


if __name__ == "__main__":
    main()
