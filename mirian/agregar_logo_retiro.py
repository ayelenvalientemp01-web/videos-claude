"""Reemplaza el texto "San Cristóbal Retiro" del flyer de Mirian por el logo real.

El logo viene sobre fondo azul: se separa en sus tintas (blanco y celeste) y se
vuelve a pintar para fondo blanco (blanco -> azul de la marca, celeste igual),
como la versión "San Cristóbal Seguros" que ya está en el flyer.
Uso: python3 agregar_logo_retiro.py
"""
import os

import numpy as np
from PIL import Image, ImageFilter

AQUI = os.path.dirname(os.path.abspath(__file__))
FONDO = np.array((24, 25, 105), np.float32)
BLANCO = np.array((255, 255, 255), np.float32)
CELESTE = np.array((20, 150, 222), np.float32)
AZUL_TXT = np.array((23, 22, 107), np.float32)


def logo_para_blanco():
    a = np.asarray(Image.open(os.path.join(AQUI, "logo_san_cristobal_retiro_original.jpg")).convert("RGB"), np.float32)
    A = np.stack([BLANCO - FONDO, CELESTE - FONDO], axis=1)  # 3x2
    pinv = np.linalg.pinv(A)
    pesos = (a - FONDO) @ pinv.T
    pesos = np.clip(pesos, 0, 1)
    s = pesos.sum(axis=2, keepdims=True)
    pesos = np.where(s > 1, pesos / s, pesos)
    alfa = pesos.sum(axis=2)
    alfa[alfa < 0.06] = 0
    col = (pesos[..., 0:1] * AZUL_TXT + pesos[..., 1:2] * CELESTE) / np.maximum(alfa[..., None], 1e-3)
    rgba = np.dstack([np.clip(col, 0, 255), alfa * 255]).astype(np.uint8)
    im = Image.fromarray(rgba, "RGBA")
    return im.crop(im.getbbox())


def main():
    flyer = Image.open(os.path.join(AQUI, "flyer_mirian_original.png")).convert("RGBA")
    # borra el texto provisorio
    blanco = Image.new("RGBA", (200, 84), (255, 255, 255, 255))
    flyer.paste(blanco, (832, 1230))
    lg = logo_para_blanco()
    w = 206
    lg = lg.resize((w, round(lg.height * w / lg.width)), Image.LANCZOS)
    flyer.alpha_composite(lg, (1016 - w, round(1271 - lg.height / 2)))
    lg.save(os.path.join(AQUI, "logo_san_cristobal_retiro_fondo_blanco.png"))
    ruta = os.path.join(AQUI, "flyer_mirian_con_retiro.png")
    flyer.convert("RGB").save(ruta)
    print(ruta, lg.size)


if __name__ == "__main__":
    main()
