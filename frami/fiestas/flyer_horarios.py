"""Flyer FRAMI: horarios de atención en las fiestas (1080x1080).

Uso: python3 flyer_horarios.py <dir_fuentes> [salida]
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
AZUL_MED = (26, 30, 110)
ROJO = (226, 12, 52)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)
GRIS = (120, 124, 160)
M = 72 * K


def f(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), int(tam * K))


def fondo():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip(y / H, 0, 1)[..., None]
    base = np.array(AZUL, np.float32) * (1 - t) + np.array(AZUL_OSC, np.float32) * t
    # resplandor cálido arriba a la derecha
    d = np.sqrt((x - W * 0.86) ** 2 + (y - H * 0.10) ** 2) / (W * 0.62)
    g = np.clip(1 - d, 0, 1) ** 2.2 * 0.35
    base = base * (1 - g[..., None]) + np.array((60, 66, 170), np.float32) * g[..., None]
    return Image.fromarray(base.astype(np.uint8)).convert("RGBA")


def destello(d, cx, cy, r, col, ancho=None):
    """Estrella de 4 puntas fina."""
    a = r * 0.16
    pts = []
    for k in range(8):
        ang = math.pi / 4 * k - math.pi / 2
        rr = r if k % 2 == 0 else a
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    d.polygon(pts, fill=col)


def decoracion(im):
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    # arcos concéntricos finos (guiño a fuegos artificiales), muy sutiles
    cx, cy = W + 40 * K, -60 * K
    for i, r in enumerate((330, 410, 490)):
        d.ellipse((cx - r * K, cy - r * K, cx + r * K, cy + r * K),
                  outline=(255, 255, 255, 22 - i * 5), width=2 * K)
    # destellos dorados
    for (x, y, r, a) in [(905, 150, 26, 255), (968, 236, 12, 200), (842, 262, 9, 170),
                         (1010, 120, 7, 150), (760, 120, 6, 120)]:
        destello(d, x * K, y * K, r * K, AMARILLO + (a,))
    # puntitos
    random.seed(4)
    for _ in range(34):
        x = random.uniform(560, 1060) * K
        y = random.uniform(30, 420) * K
        rr = random.uniform(1.2, 2.6) * K
        d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=(255, 255, 255, random.randint(40, 110)))
    im.alpha_composite(capa)


def logo(alto):
    lg = Image.open(os.path.join(AQUI, "..", "recursos", "logo_frami.png")).convert("RGBA")
    r = alto / lg.height
    return lg.resize((round(lg.width * r), round(alto)), Image.LANCZOS)


def sombra(im, caja, radio, alpha=110, blur=30, dy=18):
    s = Image.new("L", im.size, 0)
    x0, y0, x1, y1 = caja
    ImageDraw.Draw(s).rounded_rectangle((x0, y0 + dy * K, x1, y1 + dy * K), radio, fill=alpha)
    s = s.filter(ImageFilter.GaussianBlur(blur * K))
    negro = Image.new("RGBA", im.size, (0, 0, 18, 255))
    negro.putalpha(s)
    im.alpha_composite(negro)


def icono_bola(d, cx, cy, r, col):
    """Bola de Navidad en línea."""
    w = int(3.2 * K)
    d.ellipse((cx - r, cy - r * 0.7, cx + r, cy + r * 1.3), outline=col, width=w)
    d.rounded_rectangle((cx - r * 0.32, cy - r * 1.0, cx + r * 0.32, cy - r * 0.68),
                        radius=int(r * 0.08), fill=col)
    d.arc((cx - r * 0.18, cy - r * 1.36, cx + r * 0.18, cy - r * 0.98), 180, 360, fill=col, width=w)
    d.arc((cx - r * 1.1, cy - r * 0.1, cx + r * 1.1, cy + r * 0.9), 200, 340, fill=col, width=w)


def icono_copas(d, cx, cy, r, col):
    """Dos copas brindando, en línea."""
    w = int(3.2 * K)
    for s in (-1, 1):
        ox = cx + s * r * 0.42
        ang = s * 0.28
        def rot(px, py):
            return (ox + px * math.cos(ang) - py * math.sin(ang),
                    cy + px * math.sin(ang) + py * math.cos(ang))
        copa = [rot(-r * 0.34, -r * 0.9), rot(r * 0.34, -r * 0.9), rot(r * 0.24, -r * 0.1),
                rot(0, r * 0.05), rot(-r * 0.24, -r * 0.1)]
        d.line(copa + [copa[0]], fill=col, width=w, joint="curve")
        d.line([rot(0, r * 0.05), rot(0, r * 0.8)], fill=col, width=w)
        d.line([rot(-r * 0.22, r * 0.8), rot(r * 0.22, r * 0.8)], fill=col, width=w)
    destello(d, cx, cy - r * 1.35, r * 0.32, col)


def tarjeta(im, x0, y0, x1, y1, titulo, icono, filas):
    radio = 30 * K
    sombra(im, (x0, y0, x1, y1), radio)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((x0, y0, x1, y1), radio, fill=BLANCO)
    # cabecera
    pad = 36 * K
    hy = y0 + 58 * K
    icono(d, x0 + pad + 18 * K, hy - 2 * K, 21 * K, ROJO)
    d.text((x0 + pad + 54 * K, hy), titulo, font=f("Poppins-Bold.ttf", 25), fill=AZUL, anchor="lm")
    d.line((x0 + pad, y0 + 104 * K, x1 - pad, y0 + 104 * K), fill=(226, 228, 238), width=2 * K)
    # filas
    fy = y0 + 104 * K
    alto = (y1 - fy) / len(filas)
    for k, (num, mes, dia) in enumerate(filas):
        cy = fy + alto * (k + 0.5)
        d.text((x0 + pad - 4 * K, cy + 4 * K), num, font=f("Poppins-ExtraBold.ttf", 82),
               fill=AZUL, anchor="lm")
        nx = x0 + pad + d.textlength(num, font=f("Poppins-ExtraBold.ttf", 82)) + 12 * K
        d.text((nx, cy - 16 * K), mes, font=f("Poppins-Bold.ttf", 21), fill=AZUL, anchor="lm")
        d.text((nx, cy + 14 * K), dia, font=f("Poppins-Medium.ttf", 19), fill=GRIS, anchor="lm")
        # píldora CERRADO
        fp = f("Poppins-Bold.ttf", 19)
        tw = d.textlength("CERRADO", font=fp)
        px1 = x1 - pad
        px0 = px1 - tw - 40 * K
        d.rounded_rectangle((px0, cy - 22 * K, px1, cy + 22 * K), 22 * K, fill=ROJO)
        d.text(((px0 + px1) / 2, cy + 1 * K), "CERRADO", font=fp, fill=BLANCO, anchor="mm")
        if k < len(filas) - 1:
            ly = fy + alto * (k + 1)
            for xx in range(int(x0 + pad), int(x1 - pad), 12 * K):
                d.line((xx, ly, xx + 5 * K, ly), fill=(214, 216, 230), width=2 * K)


def main(alto, nombre):
    global H
    H = alto * K
    historia = alto > 1080
    im = fondo()
    decoracion(im)
    d = ImageDraw.Draw(im)
    if historia:
        # eco de la decoración abajo a la izquierda
        capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
        dc = ImageDraw.Draw(capa)
        cx, cy = -60 * K, H + 60 * K
        for j, r in enumerate((330, 410, 490)):
            dc.ellipse((cx - r * K, cy - r * K, cx + r * K, cy + r * K),
                       outline=(255, 255, 255, 22 - j * 5), width=2 * K)
        for (x, y, r, a) in [(150, 1720, 22, 255), (92, 1640, 9, 170), (236, 1792, 7, 150)]:
            destello(dc, x * K, y * K, r * K, AMARILLO + (a,))
        im.alpha_composite(capa)
        d = ImageDraw.Draw(im)

    top = 270 if historia else 72
    # logo original, sin alterar proporciones
    lg = logo((170 if historia else 150) * K)
    im.alpha_composite(lg, (M, top * K))

    # etiqueta
    et = f("Poppins-SemiBold.ttf", 27 if historia else 25)
    ex = M + lg.width + 34 * K
    ey = top + (lg.height / K) / 2
    d.text((ex, (ey - 8) * K), "FIESTAS DE FIN DE AÑO", font=et, fill=AMARILLO, anchor="ls")
    d.text((ex, (ey + 34) * K), "Días sin atención en oficina",
           font=f("Poppins-Regular.ttf", 28 if historia else 26), fill=(214, 218, 245), anchor="ls")

    # título
    tam = 92 if historia else 80
    ty = (640 if historia else 370) * K
    d.text((M - 4 * K, ty), "Horarios de", font=f("Poppins-Bold.ttf", tam), fill=BLANCO, anchor="ls")
    fa = f("Poppins-ExtraBold.ttf", tam)
    d.text((M - 4 * K, ty + tam * 1.12 * K), "las fiestas", font=fa, fill=AMARILLO, anchor="ls")
    tw = d.textlength("las fiestas", font=fa)
    q = tam / 78
    yb = ty + tam * 1.12 * K
    d.rounded_rectangle((M + tw + 4 * K, yb - 20 * q * K, M + tw + (4 + 18 * q) * K, yb - 2 * q * K),
                        4 * K, fill=ROJO)

    nav = [("24", "DICIEMBRE", "Jueves"), ("25", "DICIEMBRE", "Viernes")]
    ano = [("31", "DICIEMBRE", "Jueves"), ("01", "ENERO", "Viernes")]
    if historia:
        tarjeta(im, M, 830 * K, W - M, 1220 * K, "NAVIDAD", icono_bola, nav)
        tarjeta(im, M, 1264 * K, W - M, 1654 * K, "AÑO NUEVO", icono_copas, ano)
    else:
        gap = 28 * K
        cw = (W - 2 * M - gap) / 2
        y0, y1 = 528 * K, 990 * K
        tarjeta(im, M, y0, M + cw, y1, "NAVIDAD", icono_bola, nav)
        tarjeta(im, M + cw + gap, y0, W - M, y1, "AÑO NUEVO", icono_copas, ano)

    out = im.convert("RGB").resize((1080, alto), Image.LANCZOS)
    ruta = os.path.join(SALIDA, nombre)
    out.save(ruta)
    print(ruta)


if __name__ == "__main__":
    main(1080, "frami_horarios_fiestas.png")
    main(1920, "frami_horarios_fiestas_historia.png")
