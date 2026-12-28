"""Historia FRAMI: feliz inicio de semana / última semana del año + horario (1080x1920).

Fondo: foto del frente de la oficina (recursos/oficina_frami.jpg), desenfocada.
Uso: python3 historia_inicio_semana.py <dir_fuentes> [salida]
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
W, H = 1080 * K, 1920 * K
CX = W / 2
AZUL = (10, 12, 82)
AZUL_OSC = (5, 7, 44)
ROJO = (226, 12, 52)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)


def f(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), int(tam * K))


def fondo():
    im = Image.open(os.path.join(AQUI, "..", "recursos", "oficina_frami.jpg")).convert("RGB")
    if H > W:
        w = int(im.height * 9 / 16)
        x0 = (im.width - w) // 2 - 60
        im = im.crop((x0, 0, x0 + w, im.height))
    else:
        im = im.crop((0, 300, im.width, 300 + im.width))
    im = im.resize((W, H), Image.LANCZOS)
    im = im.filter(ImageFilter.GaussianBlur(16 * K))
    a = np.asarray(im, np.float32)
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    v = 0.46 + 0.14 * np.clip((y / H - 0.5) * 2, 0, 1)
    out = a * (1 - v[..., None]) + np.array(AZUL_OSC, np.float32) * v[..., None]
    r = np.sqrt(((x - CX) / (W * 0.7)) ** 2 + ((y - H * 0.48) / (H * 0.62)) ** 2)
    vg = np.clip((r - 0.6) / 0.5, 0, 1)[..., None] * 0.5
    out = out * (1 - vg) + np.array((2, 3, 20), np.float32) * vg
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")


def espaciado(d, cx, y, txt, fn, col, track):
    anchos = [d.textlength(c, font=fn) for c in txt]
    total = sum(anchos) + track * (len(txt) - 1)
    x = cx - total / 2
    for c, w in zip(txt, anchos):
        d.text((x, y), c, font=fn, fill=col, anchor="ls")
        x += w + track
    return total


def destello(d, cx, cy, r, col):
    a = r * 0.15
    pts = []
    for k in range(8):
        ang = math.pi / 4 * k - math.pi / 2
        rr = r if k % 2 == 0 else a
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=col)


def tarjeta(im, caja, radio):
    x0, y0, x1, y1 = [int(v) for v in caja]
    zona = im.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(20 * K))
    zona = Image.blend(zona.convert("RGB"), Image.new("RGB", zona.size, (255, 255, 255)), 0.12).convert("RGBA")
    m = Image.new("L", zona.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, zona.width - 1, zona.height - 1), radio, fill=255)
    im.paste(zona, (x0, y0), m)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x1, y1), radio, outline=(255, 255, 255, 110), width=2 * K)


def reloj(d, cx, cy, r, col):
    w = int(4 * K)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=w)
    d.line([(cx, cy), (cx, cy - r * 0.55)], fill=col, width=w)
    d.line([(cx, cy), (cx + r * 0.42, cy + r * 0.2)], fill=col, width=w)


def main():
    im = fondo()
    d = ImageDraw.Draw(im)

    # destellos
    for (x, y, r, a, col) in [(200, 380, 26, 230, BLANCO), (246, 450, 10, 180, AMARILLO),
                              (880, 400, 18, 220, AMARILLO), (924, 480, 8, 170, BLANCO),
                              (110, 1170, 9, 150, AMARILLO), (970, 1180, 14, 190, BLANCO)]:
        capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
        destello(ImageDraw.Draw(capa), x * K, y * K, r * K, col + (a,))
        im.alpha_composite(capa)
    d = ImageDraw.Draw(im)

    DY = 90
    # logo navideño arriba
    lg = Image.open(os.path.join(AQUI, "..", "recursos", "fiestas", "logo_frami_navidad.png")).convert("RGBA")
    alto = 290 * K
    lg = lg.resize((round(lg.width * alto / lg.height), alto), Image.LANCZOS)
    im.alpha_composite(lg, (int(CX - lg.width / 2), 270 * K))
    d = ImageDraw.Draw(im)

    # etiqueta destacada en franja amarilla
    fe = f("Poppins-ExtraBold.ttf", 40)
    t = "ÚLTIMA SEMANA DEL AÑO"
    track = 3 * K
    tw = sum(d.textlength(c, font=fe) for c in t) + track * (len(t) - 1)
    py = (600 + DY) * K
    d.rounded_rectangle((CX - tw / 2 - 40 * K, py - 40 * K, CX + tw / 2 + 40 * K, py + 40 * K), 40 * K,
                        fill=AMARILLO)
    espaciado(d, CX, py + 15 * K, t, fe, AZUL, track)

    # titular
    d.text((CX, (790 + DY) * K), "Feliz inicio de", font=f("Poppins-Medium.ttf", 80), fill=BLANCO, anchor="ms")
    espaciado(d, CX, (960 + DY) * K, "SEMANA", f("Poppins-ExtraBold.ttf", 168), BLANCO, 6 * K)
    d.rounded_rectangle((CX - 44 * K, (1000 + DY) * K, CX + 44 * K, (1008 + DY) * K), 4 * K, fill=ROJO)

    # horario
    cx0, cx1 = 150 * K, W - 150 * K
    cy0, cy1 = (1075 + DY) * K, (1430 + DY) * K
    tarjeta(im, (cx0, cy0, cx1, cy1), 34 * K)
    d = ImageDraw.Draw(im)
    d.text((CX, cy0 + 72 * K), "¡Ya estamos atendiendo!", font=f("Poppins-SemiBold.ttf", 34),
           fill=BLANCO, anchor="mm")
    fh = f("Poppins-Bold.ttf", 52)
    for k, hs in enumerate(("9:00 a 12:00 hs", "18:00 a 21:00 hs")):
        yy = cy0 + (170 + k * 108) * K
        px0, px1 = cx0 + 44 * K, cx1 - 44 * K
        d.rounded_rectangle((px0, yy - 44 * K, px1, yy + 44 * K), 44 * K, fill=BLANCO)
        d.text((CX, yy + 2 * K), hs, font=fh, fill=AZUL, anchor="mm")

    # frase promocional
    fy = cy1 + 92 * K
    d.text((CX, fy), "Cerrá el año con tu seguro al día", font=f("Poppins-Bold.ttf", 38),
           fill=BLANCO, anchor="ms")
    d.text((CX, fy + 54 * K), "y empezá el 2027 tranquilo.", font=f("Poppins-Bold.ttf", 38),
           fill=AMARILLO, anchor="ms")

    out = im.convert("RGB").resize((1080, 1920), Image.LANCZOS)
    ruta = os.path.join(SALIDA, "frami_inicio_semana_historia.png")
    out.save(ruta)
    print(ruta)


def cuadrado():
    global H
    H = W
    im = fondo()
    for (x, y, r, a, col) in [(250, 110, 22, 230, BLANCO), (290, 170, 8, 180, AMARILLO),
                              (830, 120, 16, 220, AMARILLO), (868, 190, 7, 170, BLANCO),
                              (80, 640, 8, 150, AMARILLO), (1000, 650, 12, 190, BLANCO)]:
        capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
        destello(ImageDraw.Draw(capa), x * K, y * K, r * K, col + (a,))
        im.alpha_composite(capa)

    lg = Image.open(os.path.join(AQUI, "..", "recursos", "fiestas", "logo_frami_navidad.png")).convert("RGBA")
    alto = 190 * K
    lg = lg.resize((round(lg.width * alto / lg.height), alto), Image.LANCZOS)
    im.alpha_composite(lg, (int(CX - lg.width / 2), 44 * K))
    d = ImageDraw.Draw(im)

    fe = f("Poppins-ExtraBold.ttf", 30)
    t = "ÚLTIMA SEMANA DEL AÑO"
    track = 2 * K
    tw = sum(d.textlength(c, font=fe) for c in t) + track * (len(t) - 1)
    py = 290 * K
    d.rounded_rectangle((CX - tw / 2 - 32 * K, py - 31 * K, CX + tw / 2 + 32 * K, py + 31 * K), 31 * K,
                        fill=AMARILLO)
    espaciado(d, CX, py + 11 * K, t, fe, AZUL, track)

    d.text((CX, 396 * K), "Feliz inicio de", font=f("Poppins-Medium.ttf", 58), fill=BLANCO, anchor="ms")
    espaciado(d, CX, 520 * K, "SEMANA", f("Poppins-ExtraBold.ttf", 124), BLANCO, 5 * K)
    d.rounded_rectangle((CX - 36 * K, 546 * K, CX + 36 * K, 552 * K), 3 * K, fill=ROJO)

    cx0, cx1 = 90 * K, W - 90 * K
    cy0, cy1 = 588 * K, 800 * K
    tarjeta(im, (cx0, cy0, cx1, cy1), 30 * K)
    d = ImageDraw.Draw(im)
    d.text((CX, cy0 + 54 * K), "¡Ya estamos atendiendo!", font=f("Poppins-SemiBold.ttf", 30),
           fill=BLANCO, anchor="mm")
    fh = f("Poppins-Bold.ttf", 38)
    gap = 20 * K
    pw = (cx1 - cx0 - 2 * 36 * K - gap) / 2
    yy = cy0 + 140 * K
    for k, hs in enumerate(("9:00 a 12:00 hs", "18:00 a 21:00 hs")):
        px0 = cx0 + 36 * K + k * (pw + gap)
        d.rounded_rectangle((px0, yy - 38 * K, px0 + pw, yy + 38 * K), 38 * K, fill=BLANCO)
        d.text((px0 + pw / 2, yy + 2 * K), hs, font=fh, fill=AZUL, anchor="mm")

    fy = cy1 + 78 * K
    d.text((CX, fy), "Cerrá el año con tu seguro al día", font=f("Poppins-Bold.ttf", 32),
           fill=BLANCO, anchor="ms")
    d.text((CX, fy + 46 * K), "y empezá el 2027 tranquilo.", font=f("Poppins-Bold.ttf", 32),
           fill=AMARILLO, anchor="ms")

    out = im.convert("RGB").resize((1080, 1080), Image.LANCZOS)
    ruta = os.path.join(SALIDA, "frami_inicio_semana_post.png")
    out.save(ruta)
    print(ruta)


if __name__ == "__main__":
    main()
    cuadrado()
