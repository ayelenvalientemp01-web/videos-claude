"""Flyer FRAMI: aviso de cierre por Año Nuevo con foto de brindis desenfocada (1080x1350).

Uso: python3 flyer_cierre_brindis.py <dir_fuentes> [salida]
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
CREMA = (251, 248, 242)
GRIS = (92, 96, 130)
DORADO = (201, 160, 72)


def f(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), int(tam * K))


def fondo(alto=None):
    alto = alto or H
    im = Image.open(os.path.join(AQUI, "fotos", "brindis_usuario.jpg")).convert("RGB")
    if alto / W <= im.height / im.width:
        h = int(im.width * alto / W)
        y0 = (im.height - h) // 2
        im = im.crop((0, y0, im.width, y0 + h))
    else:
        w = int(im.height * W / alto)
        x0 = (im.width - w) // 2
        im = im.crop((x0, 0, x0 + w, im.height))
    im = im.resize((W, alto), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(6 * K))
    a = np.asarray(im, np.float32)
    out = a * 0.74 + np.array(AZUL_OSC, np.float32) * 0.26
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")


def espaciado(d, cx, y, txt, fn, col, track):
    anchos = [d.textlength(c, font=fn) for c in txt]
    total = sum(anchos) + track * (len(txt) - 1)
    x = cx - total / 2
    for c, w in zip(txt, anchos):
        d.text((x, y), c, font=fn, fill=col, anchor="ls")
        x += w + track
    return total


def ancho_esp(d, txt, fn, track):
    return sum(d.textlength(c, font=fn) for c in txt) + track * (len(txt) - 1)


def destello(d, cx, cy, r, col):
    a = r * 0.15
    pts = []
    for k in range(8):
        ang = math.pi / 4 * k - math.pi / 2
        rr = r if k % 2 == 0 else a
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=col)


def tarjeta(im, caja):
    x0, y0, x1, y1 = caja
    s = Image.new("L", im.size, 0)
    ImageDraw.Draw(s).rectangle((x0 + 6 * K, y0 + 22 * K, x1 + 6 * K, y1 + 22 * K), fill=150)
    s = s.filter(ImageFilter.GaussianBlur(26 * K))
    capa = Image.new("RGBA", im.size, (0, 0, 10, 255))
    capa.putalpha(s)
    im.alpha_composite(capa)
    # papel con textura suave
    w, h = int(x1 - x0), int(y1 - y0)
    rng = np.random.default_rng(3)
    ruido = rng.normal(0, 3.2, (h, w)).astype(np.float32)
    ruido = np.asarray(Image.fromarray(ruido + 128).convert("L").filter(ImageFilter.GaussianBlur(1.2)), np.float32) - 128
    papel = np.clip(np.array(CREMA, np.float32)[None, None, :] + ruido[..., None], 0, 255).astype(np.uint8)
    im.paste(Image.fromarray(papel).convert("RGBA"), (int(x0), int(y0)))


def cinta(im, cx, cy, w, h, ang):
    c = Image.new("RGBA", (int(w), int(h)), AMARILLO + (215,))
    d = ImageDraw.Draw(c)
    # bordes dentados como cinta cortada
    paso = 7 * K
    for x in (0, int(w) - 1):
        for y in range(0, int(h), paso):
            dx = 5 * K if x == 0 else -5 * K
            d.polygon([(x, y), (x + dx, y + paso / 2), (x, y + paso)], fill=(0, 0, 0, 0))
    c = c.rotate(ang, resample=Image.BICUBIC, expand=True)
    s = Image.new("RGBA", c.size, (0, 0, 0, 0))
    s.putalpha(c.getchannel("A").point(lambda v: v * 0.25).filter(ImageFilter.GaussianBlur(4 * K)))
    im.alpha_composite(s, (int(cx - c.width / 2), int(cy - c.height / 2 + 4 * K)))
    im.alpha_composite(c, (int(cx - c.width / 2), int(cy - c.height / 2)))


def pastilla(d, cy, txt, fn, fondo_col, texto_col, alto, ancho):
    d.rounded_rectangle((CX - ancho / 2, cy - alto / 2, CX + ancho / 2, cy + alto / 2), alto / 2, fill=fondo_col)
    d.text((CX, cy + 2 * K), txt, font=fn, fill=texto_col, anchor="mm")


def main(capa_sola=False):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)) if capa_sola else fondo()

    # destellos sobre la foto
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    for (x, y, r, a, col) in [(70, 120, 20, 230, BLANCO), (1010, 90, 14, 210, AMARILLO),
                              (1028, 1270, 18, 220, BLANCO), (52, 1240, 11, 200, AMARILLO),
                              (1040, 640, 9, 180, BLANCO), (40, 700, 8, 170, AMARILLO)]:
        destello(dc, x * K, y * K, r * K, col + (a,))
    im.alpha_composite(capa)

    x0, x1 = 120 * K, W - 120 * K
    y0, y1 = 150 * K, 1240 * K
    tarjeta(im, (x0, y0, x1, y1))
    cinta(im, CX, y0, 250 * K, 66 * K, 3)
    d = ImageDraw.Draw(im)

    # detalles dorados finos en el papel
    for (x, y, r) in [(190, 230, 13), (222, 270, 6), (890, 250, 10), (866, 290, 5),
                      (186, 1110, 7), (896, 1100, 11)]:
        destello(d, x * K, y * K, r * K, DORADO)

    # logo
    lg = Image.open(os.path.join(AQUI, "..", "recursos", "fiestas", "logo_frami_navidad.png")).convert("RGBA")
    alto = 170 * K
    lg = lg.resize((round(lg.width * alto / lg.height), alto), Image.LANCZOS)
    im.alpha_composite(lg, (int(CX - lg.width / 2), 186 * K))
    d = ImageDraw.Draw(im)

    # AVISO IMPORTANTE
    fa = f("Poppins-ExtraBold.ttf", 27)
    t = "AVISO IMPORTANTE"
    tr = 5 * K
    tw = ancho_esp(d, t, fa, tr)
    py = 410 * K
    d.rounded_rectangle((CX - tw / 2 - 32 * K, py - 29 * K, CX + tw / 2 + 32 * K, py + 29 * K), 29 * K, fill=ROJO)
    espaciado(d, CX, py + 10 * K, t, fa, BLANCO, tr)

    d.text((CX, 500 * K), "Les informamos que los días:", font=f("Poppins-Regular.ttf", 30), fill=GRIS, anchor="ms")

    fp = f("Poppins-Bold.ttf", 34)
    pastilla(d, 568 * K, "JUEVES 31 DE DICIEMBRE", fp, AZUL, BLANCO, 78 * K, 640 * K)
    pastilla(d, 664 * K, "VIERNES 1 DE ENERO", fp, AZUL, BLANCO, 78 * K, 640 * K)

    d.text((CX, 772 * K), "Permaneceremos cerrados.", font=f("Poppins-Bold.ttf", 40), fill=AZUL, anchor="ms")

    d.line((CX - 60 * K, 818 * K, CX + 60 * K, 818 * K), fill=DORADO, width=2 * K)
    destello(d, CX, 818 * K, 9 * K, DORADO)

    d.text((CX, 880 * K), "Nos reencontramos el", font=f("Poppins-Regular.ttf", 30), fill=GRIS, anchor="ms")
    espaciado(d, CX, 948 * K, "LUNES", f("Poppins-Bold.ttf", 34), ROJO, 8 * K)
    d.text((CX, 1050 * K), "4 DE ENERO", font=f("Poppins-ExtraBold.ttf", 96), fill=AZUL, anchor="ms")
    d.text((CX, 1124 * K), "en nuestro horario habitual.", font=f("Poppins-Regular.ttf", 30), fill=GRIS, anchor="ms")

    espaciado(d, CX, 1192 * K, "FRAMI PRODUCTORES ASESORES", f("Poppins-SemiBold.ttf", 19), AZUL, 5 * K)

    if capa_sola:
        return im
    out = im.convert("RGB").resize((1080, 1350), Image.LANCZOS)
    ruta = os.path.join(SALIDA, "frami_cierre_ano_nuevo_brindis.png")
    out.save(ruta)
    print(ruta)


def historia():
    HH = 1920 * K
    bg = fondo(HH)
    bg.alpha_composite(main(capa_sola=True), (0, 285 * K))
    capa = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    dc = ImageDraw.Draw(capa)
    for (x, y, r, a, col) in [(150, 210, 24, 230, BLANCO), (200, 270, 9, 190, AMARILLO),
                              (900, 250, 18, 220, AMARILLO), (950, 320, 8, 180, BLANCO),
                              (170, 1690, 14, 210, AMARILLO), (920, 1700, 22, 230, BLANCO)]:
        destello(dc, x * K, y * K, r * K, col + (a,))
    bg.alpha_composite(capa)
    out = bg.convert("RGB").resize((1080, 1920), Image.LANCZOS)
    ruta = os.path.join(SALIDA, "frami_cierre_ano_nuevo_brindis_historia.png")
    out.save(ruta)
    print(ruta)


if __name__ == "__main__":
    main()
    historia()
