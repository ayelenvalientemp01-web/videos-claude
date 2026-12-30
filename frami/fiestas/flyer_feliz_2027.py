"""Flyer FRAMI: saludo ¡Feliz Año Nuevo! sobre la plantilla 2027 dorada (1080x1350).

Requiere recursos/anio_nuevo/plantilla_2027_limpia.png (ver preparar_plantilla_2027.py).
Uso: python3 flyer_feliz_2027.py <dir_fuentes> [salida]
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
W, H = 1080 * K, 1350 * K
NAVY = np.array((9, 11, 52), np.float32)
CREMA = (238, 228, 206)
ORO = (222, 184, 108)
X0 = 72

P1 = ("De parte de todo el equipo de FRAMI, queremos agradecerles por "
      "acompañarnos y confiar en nosotros durante este año.")
P2 = ("Que este nuevo comienzo llegue lleno de oportunidades, nuevos proyectos, "
      "tranquilidad y momentos felices.")
P3 = "¡Gracias por permitirnos ser parte de su camino!"


def f(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), int(tam * K))


def fondo():
    im = Image.open(os.path.join(AQUI, "..", "recursos", "anio_nuevo", "plantilla_2027_limpia.png")).convert("RGB")
    alto = round(im.height * W / im.width)
    im = im.resize((W, alto), Image.LANCZOS)
    arriba = 120
    im = im.crop((0, arriba, W, arriba + H))
    a = np.asarray(im, np.float32)
    # negro de la plantilla -> azul FRAMI muy oscuro, sin tocar el dorado
    base = np.array((29, 29, 29), np.float32)
    w = np.clip(1 - (a.max(axis=2) - 34) / 70, 0, 1)[..., None]
    a = a + w * (NAVY - base) * np.clip(a / 29, 0, 1.2)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


def texto_oro(im, xy, txt, fn):
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).text(xy, txt, font=fn, fill=255, anchor="ls")
    caja = m.getbbox()
    sombra = Image.new("RGBA", im.size, (0, 0, 10, 255))
    sombra.putalpha(m.filter(ImageFilter.GaussianBlur(8 * K)).point(lambda v: int(v * 0.6)))
    im.alpha_composite(sombra, (0, 4 * K))
    y0, y1 = caja[1], caja[3]
    grad = np.zeros((H, W, 3), np.float32)
    t = np.clip((np.arange(H) - y0) / max(y1 - y0, 1), 0, 1)[:, None]
    c0, c1, c2 = np.array((248, 224, 160)), np.array((214, 170, 92)), np.array((176, 128, 58))
    col = np.where(t < 0.5, c0 + (c1 - c0) * (t / 0.5), c1 + (c2 - c1) * ((t - 0.5) / 0.5))
    grad[:] = col[:, None, :]
    capa = Image.fromarray(grad.astype(np.uint8)).convert("RGBA")
    capa.putalpha(m)
    im.alpha_composite(capa)


def limite(y):
    """Borde derecho libre a la altura y (coordenadas finales, sin K)."""
    if y < 990:
        return 470
    return min(700, 963 - (y - 858) * 0.5675 - 50)


def parrafo(d, txt, y, fn, col, lh):
    palabras = txt.split()
    linea = ""
    for p in palabras:
        prueba = (linea + " " + p).strip()
        if d.textlength(prueba, font=fn) / K > limite(y) - X0 and linea:
            d.text((X0 * K, y * K), linea, font=fn, fill=col, anchor="ls")
            y += lh
            linea = p
        else:
            linea = prueba
    d.text((X0 * K, y * K), linea, font=fn, fill=col, anchor="ls")
    return y


def main():
    im = fondo()
    ft = f("Poppins-ExtraBold.ttf", 76)
    texto_oro(im, (X0 * K, 784 * K), "¡FELIZ AÑO", ft)
    texto_oro(im, (X0 * K, 872 * K), "NUEVO!", ft)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((X0 * K, 904 * K, (X0 + 70) * K, 909 * K), 3 * K, fill=(226, 12, 52))

    fp = f("Poppins-Regular.ttf", 22)
    y = parrafo(d, P1, 1020, fp, CREMA, 33)
    y = parrafo(d, P2, y + 46, fp, CREMA, 33)
    y = parrafo(d, P3, y + 46, f("Poppins-SemiBold.ttf", 23), ORO, 33)
    print("fin texto", y)

    lg = Image.open(os.path.join(AQUI, "..", "recursos", "fiestas", "logo_frami_navidad.png")).convert("RGBA")
    alto = 165 * K
    lg = lg.resize((round(lg.width * alto / lg.height), alto), Image.LANCZOS)
    im.alpha_composite(lg, (W - 66 * K - lg.width, 1150 * K))

    out = im.convert("RGB").resize((1080, 1350), Image.LANCZOS)
    ruta = os.path.join(SALIDA, "frami_feliz_2027.png")
    out.save(ruta)
    print(ruta)


if __name__ == "__main__":
    main()
