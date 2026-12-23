"""Portadas de historias destacadas FRAMI (1080x1920, ícono centrado para el recorte circular).

Uso: python3 portadas_destacadas.py <dir_fuentes> [salida]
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
CX, CY = W / 2, H / 2
AZUL = (10, 12, 82)
AZUL_OSC = (5, 7, 44)
ROJO = (226, 12, 52)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)
LW = int(26 * K)  # grosor de línea de los íconos


def fondo():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t = np.clip((x / W) * 0.35 + (y / H) * 0.65, 0, 1)[..., None]
    base = np.array((24, 28, 118), np.float32) * (1 - t) + np.array(AZUL_OSC, np.float32) * t
    d = np.sqrt((x - CX) ** 2 + (y - CY) ** 2) / (W * 0.55)
    g = np.clip(1 - d, 0, 1) ** 1.8 * 0.45
    base = base * (1 - g[..., None]) + np.array((56, 64, 176), np.float32) * g[..., None]
    im = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
    capa = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    for r, a in ((430, 34), (500, 20)):
        d.ellipse((CX - r * K, CY - r * K, CX + r * K, CY + r * K), outline=(255, 255, 255, a), width=3 * K)
    im.alpha_composite(capa)
    return im


def sombra(im, dibujar):
    s = Image.new("L", im.size, 0)
    dibujar(ImageDraw.Draw(s), 255)
    s = s.filter(ImageFilter.GaussianBlur(26 * K)).point(lambda v: v * 0.45)
    capa = Image.new("RGBA", im.size, (0, 0, 20, 255))
    capa.putalpha(s)
    im.alpha_composite(capa, (0, 18 * K))


def reloj(d, col, acento):
    r = 230 * K
    d.ellipse((CX - r, CY - r, CX + r, CY + r), outline=col, width=LW)
    for k in range(4):
        a = math.pi / 2 * k
        p0 = (CX + math.cos(a) * r * 0.72, CY + math.sin(a) * r * 0.72)
        p1 = (CX + math.cos(a) * r * 0.82, CY + math.sin(a) * r * 0.82)
        d.line([p0, p1], fill=col, width=int(LW * 0.7))
    d.line([(CX, CY), (CX, CY - r * 0.55)], fill=col, width=LW)
    d.line([(CX, CY), (CX + r * 0.40, CY + r * 0.22)], fill=col, width=LW)
    rr = 30 * K
    d.ellipse((CX - rr, CY - rr, CX + rr, CY + rr), fill=acento)


def pagos(d, col, acento):
    # comprobante con borde inferior dentado + moneda con $
    x0, x1 = CX - 170 * K, CX + 150 * K
    y0, y1 = CY - 230 * K, CY + 200 * K
    dientes = 6
    ancho = (x1 - x0) / dientes
    pts = [(x0, y0), (x1, y0), (x1, y1)]
    for k in range(dientes):
        xa = x1 - ancho * k
        pts += [(xa - ancho / 2, y1 - 30 * K), (xa - ancho, y1)]
    d.line(pts + [(x0, y0)], fill=col, width=LW, joint="curve")
    for i, w in enumerate((200, 150, 180)):
        yy = y0 + (90 + i * 70) * K
        d.line([(x0 + 60 * K, yy), (x0 + (60 + w) * K, yy)], fill=col, width=int(LW * 0.8))
    r = 120 * K
    mx, my = x1 + 10 * K, y1 - 40 * K
    if acento is not None:
        d.ellipse((mx - r, my - r, mx + r, my + r), fill=acento)
        s = AZUL
    else:
        d.ellipse((mx - r, my - r, mx + r, my + r), fill=col)
        s = col
    # signo $
    fn = ImageFont.truetype(os.path.join(FUENTES, "Poppins-ExtraBold.ttf"), int(150 * K))
    d.text((mx, my + 6 * K), "$", font=fn, fill=s, anchor="mm")


def escudo(d, col, acento):
    pts = [(CX, CY - 250 * K), (CX + 205 * K, CY - 170 * K), (CX + 190 * K, CY + 30 * K),
           (CX, CY + 250 * K), (CX - 190 * K, CY + 30 * K), (CX - 205 * K, CY - 170 * K)]
    d.line(pts + [pts[0], pts[1]], fill=col, width=LW, joint="curve")
    d.line([(CX - 85 * K, CY + 5 * K), (CX - 20 * K, CY + 70 * K), (CX + 100 * K, CY - 60 * K)],
           fill=acento, width=int(LW * 1.15), joint="curve")


def ubicacion(d, col, acento):
    # pin: cabeza circular + punta, con círculo interior amarillo y sombra en el piso
    r = 165 * K
    cx, cy = CX, CY - 70 * K
    tip = (CX, CY + 250 * K)
    dist = tip[1] - cy
    ang = math.asin(r / dist)  # tangentes desde la punta
    a0 = math.degrees(math.pi / 2 - ang)
    pts = []
    for k in range(61):
        a = math.radians(a0 + (360 - 2 * a0) * k / 60 + 90)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    d.line([tip] + pts + [tip, pts[0]], fill=col, width=LW, joint="curve")
    ri = 64 * K
    d.ellipse((cx - ri, cy - ri, cx + ri, cy + ri), fill=acento)
    d.arc((CX - 150 * K, CY + 210 * K, CX + 150 * K, CY + 300 * K), 20, 160, fill=col, width=int(LW * 0.7))


def portada_logo(nombre, archivo, ancho):
    im = fondo()
    lg = Image.open(os.path.join(AQUI, "..", "recursos", "destacadas", archivo)).convert("RGBA")
    w = int(ancho * K)
    lg = lg.resize((w, round(lg.height * w / lg.width)), Image.LANCZOS)
    s = Image.new("RGBA", im.size, (0, 0, 20, 0))
    a = Image.new("L", im.size, 0)
    a.paste(lg.getchannel("A"), (int(CX - lg.width / 2), int(CY - lg.height / 2)))
    s.putalpha(a.filter(ImageFilter.GaussianBlur(22 * K)).point(lambda v: v * 0.45))
    im.alpha_composite(s, (0, 14 * K))
    im.alpha_composite(lg, (int(CX - lg.width / 2), int(CY - lg.height / 2)))
    ruta = os.path.join(SALIDA, f"destacada_{nombre}.png")
    im.convert("RGB").resize((1080, 1920), Image.LANCZOS).save(ruta)
    print(ruta)
    return ruta


def portada(nombre, icono):
    im = fondo()
    sombra(im, lambda d, c: icono(d, c, c) if icono is not pagos else icono(d, c, None))
    d = ImageDraw.Draw(im)
    icono(d, BLANCO, AMARILLO)
    ruta = os.path.join(SALIDA, f"destacada_{nombre}.png")
    im.convert("RGB").resize((1080, 1920), Image.LANCZOS).save(ruta)
    print(ruta)
    return ruta


def vista_previa(rutas, nombres):
    """Simula cómo se ven en el perfil (círculos)."""
    ancho = 300 * len(rutas)
    lienzo = Image.new("RGB", (ancho, 330), (18, 18, 24))
    d = ImageDraw.Draw(lienzo)
    for i, (r, n) in enumerate(zip(rutas, nombres)):
        im = Image.open(r).crop((0, 420, 1080, 1500)).resize((220, 220), Image.LANCZOS)
        m = Image.new("L", (220, 220), 0)
        ImageDraw.Draw(m).ellipse((0, 0, 219, 219), fill=255)
        x = i * 300 + 40
        d.ellipse((x - 8, 22, x + 228, 258), outline=(90, 90, 100), width=3)
        lienzo.paste(im, (x, 30), m)
        d.text((x + 110, 290), n, fill=(240, 240, 240), anchor="mm",
               font=ImageFont.truetype(os.path.join(FUENTES, "Poppins-Medium.ttf"), 20))
    p = os.path.join(SALIDA, "vista_previa.png")
    lienzo.save(p)
    print(p)


if __name__ == "__main__":
    rutas = [portada("horarios", reloj), portada_logo("rapipago", "logo_rapipago.png", 620), portada("seguros", escudo),
             portada("ubicacion", ubicacion)]
    vista_previa(rutas, ["Horarios", "Rapipago", "Seguros", "Ubicación"])
