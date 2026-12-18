"""Carrusel navideño de FRAMI (2 placas 1080x1350): "Carta a Papá Noel", versión moderna.

Diseño editorial y limpio: fondo azul con una sola luz cálida, títulos grandes alineados a
la izquierda (Playfair Display itálica + Poppins), la lista de deseos en tarjetas con tildes
amarillas y un único elemento decorativo: la esfera dorada del logo navideño.
Placa 1: la carta. Placa 2: la respuesta (regalo "Para: tu familia · De: FRAMI" + contacto).

Uso: python3 carrusel_navidad.py <dir_fuentes> <dir_salida>
(dir_fuentes: Poppins-*.ttf y PlayfairDisplay-ExtraBoldItalic.ttf)
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
K = 2                                  # supermuestreo
AZUL = (10, 12, 82)
AZUL_2 = (30, 40, 140)
ROJO = (226, 12, 52)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)
CELESTE = (176, 190, 240)
M = 96                                 # margen izquierdo


class F:
    def __init__(self, d):
        self.d, self.c = d, {}

    def __call__(self, nombre, tam):
        k = (nombre, int(tam * K))
        if k not in self.c:
            archivo = ("PlayfairDisplay-ExtraBoldItalic.ttf" if nombre == "Serif"
                       else f"Poppins-{nombre}.ttf")
            self.c[k] = ImageFont.truetype(f"{self.d}/{archivo}", int(tam * K))
        return self.c[k]


def k(*v):
    return [x * K for x in v]


YY, XX = np.mgrid[0:H * K, 0:W * K].astype(np.float32)


def fondo(luz_x, luz_y):
    t = YY / (H * K)
    base = np.array(AZUL_2, np.float32) * (1 - t[..., None]) * 0.35 + \
        np.array(AZUL, np.float32) * (0.65 + 0.35 * t[..., None])
    g = np.exp(-(((XX - luz_x * K) / (W * K * 0.55)) ** 2 + ((YY - luz_y * K) / (H * K * 0.4)) ** 2))
    base = base + (np.array((255, 170, 70), np.float32) - base) * (g * 0.16)[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")


def esfera(img, cx, cy, r):
    """Esfera dorada grande con brillo y capuchón, colgando de un hilo fino."""
    d = ImageDraw.Draw(img)
    d.line(k(cx, 0, cx, cy - r - 70), fill=(255, 226, 150, 210), width=int(3 * K))
    dist = np.sqrt((XX - (cx - r * 0.35) * K) ** 2 + (YY - (cy - r * 0.42) * K) ** 2) / (r * 2.1 * K)
    kk = np.clip(dist, 0, 1)[..., None]
    col = np.array((255, 228, 130), np.float32) * (1 - kk) + np.array((160, 104, 0), np.float32) * kk
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse(k(cx - r, cy - r, cx + r, cy + r), fill=255)
    bola = Image.fromarray(col.astype(np.uint8)).convert("RGBA")
    bola.putalpha(m)
    sh = Image.new("RGBA", img.size, (0, 0, 20, 0))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(30 * K)).point(lambda v: v * 120 // 255))
    img.alpha_composite(sh, (0, int(24 * K)))
    img.alpha_composite(bola)
    b = Image.new("L", img.size, 0)
    ImageDraw.Draw(b).ellipse(k(cx - r * 0.62, cy - r * 0.72, cx - r * 0.1, cy - r * 0.26), fill=165)
    brillo = Image.new("RGBA", img.size, (255, 255, 255, 0))
    brillo.putalpha(b.filter(ImageFilter.GaussianBlur(14 * K)))
    img.alpha_composite(brillo)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(k(cx - r * 0.22, cy - r - 40, cx + r * 0.22, cy - r + 6), radius=8 * K,
                        fill=(214, 166, 50))
    d.ellipse(k(cx - 14, cy - r - 72, cx + 14, cy - r - 44), outline=(255, 226, 150), width=int(5 * K))


def etiqueta(d, f, x, y, t, color=AMARILLO):
    d.line(k(x, y, x + 44, y), fill=color, width=int(3 * K))
    fn = f("SemiBold", 26)
    xx = x + 60
    for c in t:                         # espaciado entre letras
        d.text(k(xx, y), c, font=fn, fill=color, anchor="lm")
        xx += fn.getlength(c) / K + 3.5


def deseo(img, f, x, y, w, texto, n):
    h = 112
    capa = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    d.rounded_rectangle(k(x, y, x + w, y + h), radius=28 * K, fill=(255, 255, 255, 22),
                        outline=(255, 255, 255, 60), width=int(1.5 * K))
    img.alpha_composite(capa)
    d = ImageDraw.Draw(img)
    cx, cy, r = x + 60, y + h / 2, 26
    d.ellipse(k(cx - r, cy - r, cx + r, cy + r), fill=AMARILLO)
    d.line(k(cx - 12, cy + 1, cx - 3, cy + 10, cx + 13, cy - 9), fill=AZUL, width=int(5 * K),
           joint="curve")
    d.text(k(x + 112, cy), texto, font=f("SemiBold", 35), fill=BLANCO, anchor="lm")


def flecha(d, f, x, y):
    d.text(k(x, y), "Deslizá", font=f("Medium", 30), fill=CELESTE, anchor="rm")
    cx, r = x + 50, 28
    d.ellipse(k(cx - r, y - r, cx + r, y + r), outline=CELESTE, width=int(2 * K))
    d.line(k(cx - 11, y, cx + 10, y), fill=CELESTE, width=int(3 * K))
    d.line(k(cx + 2, y - 8, cx + 11, y, cx + 2, y + 8), fill=CELESTE, width=int(3 * K), joint="curve")


def salvar(img, ruta):
    out = img.convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(out, np.float32) + np.random.default_rng(3).normal(0, 1.3, (H, W, 1))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(ruta)


# ----------------------------------------------------------------- placa 1
def placa1(f, salida):
    img = fondo(880, 260)
    esfera(img, 870, 300, 118)
    d = ImageDraw.Draw(img)
    etiqueta(d, f, M, 150, "MI CARTA DE NAVIDAD")
    d.text(k(M - 4, 330), "Querido", font=f("Serif", 132), fill=BLANCO, anchor="ls")
    d.text(k(M, 470), "Papá Noel:", font=f("ExtraBold", 118), fill=BLANCO, anchor="ls")
    d.text(k(M, 590), "Este año no te pido mucho.", font=f("Medium", 40), fill=CELESTE, anchor="ls")
    d.text(k(M, 645), "Solo esto:", font=f("Medium", 40), fill=CELESTE, anchor="ls")
    w = W - 2 * M
    for i, t in enumerate(("Que mi familia esté protegida.", "Viajar tranquilo en las fiestas.",
                           "Que ningún imprevisto me arruine el año.")):
        deseo(img, f, M, 720 + i * 136, w, t, i + 1)
    d = ImageDraw.Draw(img)
    flecha(d, f, W - M - 56, 1240)
    salvar(img, f"{salida}/frami_navidad_carrusel_1.png")


# ----------------------------------------------------------------- placa 2
def regalo(img, cx, by, s=1.0):
    """Regalo plano y limpio: caja roja, cinta y moño amarillos (by = base de la caja)."""
    d = ImageDraw.Draw(img)
    w, h = 330 * s, 260 * s
    x0, x1, y0 = cx - w / 2, cx + w / 2, by - h
    sh = Image.new("RGBA", img.size, (0, 0, 20, 0))
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).ellipse(k(x0 - 10, by - 20, x1 + 10, by + 30), fill=140)
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(20 * K)))
    img.alpha_composite(sh)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(k(x0, y0, x1, by), radius=14 * K, fill=ROJO)
    d.rectangle(k(x0, y0, x1, y0 + 26 * s), fill=(176, 0, 36))
    d.rounded_rectangle(k(x0 - 18 * s, y0 - 62 * s, x1 + 18 * s, y0 + 4 * s), radius=12 * K,
                        fill=(240, 30, 70))
    d.rectangle(k(cx - 26 * s, y0 - 62 * s, cx + 26 * s, by), fill=AMARILLO)
    for lado in (-1, 1):
        bx = cx + lado * 62 * s
        d.ellipse(k(bx - 64 * s, y0 - 150 * s, bx + 64 * s, y0 - 64 * s), fill=AMARILLO)
        d.ellipse(k(bx - 32 * s, y0 - 124 * s, bx + 32 * s, y0 - 90 * s), fill=(214, 162, 0))
    d.ellipse(k(cx - 28 * s, y0 - 120 * s, cx + 28 * s, y0 - 64 * s), fill=(255, 214, 60))


def placa2(f, salida):
    img = fondo(820, 720)
    d = ImageDraw.Draw(img)
    etiqueta(d, f, M, 150, "LA RESPUESTA")
    d.text(k(M, 300), "Ese deseo", font=f("ExtraBold", 112), fill=BLANCO, anchor="ls")
    d.text(k(M - 4, 430), "te lo cumplimos", font=f("Serif", 110), fill=AMARILLO, anchor="ls")
    d.text(k(M, 550), "nosotros.", font=f("ExtraBold", 112), fill=BLANCO, anchor="ls")
    regalo(img, 800, 940, 1.0)
    # tarjeta "Para / De"
    d = ImageDraw.Draw(img)
    tx, ty = M, 700
    d.rounded_rectangle(k(tx, ty, tx + 400, ty + 170), radius=24 * K, fill=(255, 255, 255, 235))
    d.text(k(tx + 34, ty + 62), "Para:", font=f("Medium", 28), fill=(110, 116, 160), anchor="ls")
    d.text(k(tx + 128, ty + 62), "tu familia", font=f("Bold", 30), fill=AZUL, anchor="ls")
    d.line(k(tx + 34, ty + 88, tx + 366, ty + 88), fill=(220, 224, 240), width=int(2 * K))
    d.text(k(tx + 34, ty + 135), "De:", font=f("Medium", 28), fill=(110, 116, 160), anchor="ls")
    d.text(k(tx + 128, ty + 135), "FRAMI", font=f("ExtraBold", 32), fill=ROJO, anchor="ls")
    # cierre
    d.line(k(M, 1035, M + 80, 1035), fill=AMARILLO, width=int(4 * K))
    d.text(k(M, 1110), "¿Tenés dudas sobre tu seguro?", font=f("Bold", 46), fill=BLANCO, anchor="ls")
    d.text(k(M, 1164), "Estamos para asesorarte.", font=f("Medium", 36), fill=CELESTE, anchor="ls")
    # botón WhatsApp
    fn = f("Bold", 34)
    t = "3764 886646"
    bw, bh = fn.getlength(t) / K + 118, 84
    by = 1206
    d.rounded_rectangle(k(M, by, M + bw, by + bh), radius=bh / 2 * K, fill=AMARILLO)
    cx, cy, r = M + 44, by + bh / 2, 20
    d.ellipse(k(cx - r, cy - r, cx + r, cy + r), fill=AZUL)
    d.arc(k(cx - 10, cy - 10, cx + 10, cy + 10), 100, 260, fill=AMARILLO, width=int(4 * K))
    d.text(k(M + 80, cy + 1), t, font=fn, fill=AZUL, anchor="lm")
    salvar(img, f"{salida}/frami_navidad_carrusel_2.png")


def main():
    fuentes, salida = sys.argv[1:3]
    f = F(fuentes)
    placa1(f, salida)
    placa2(f, salida)


if __name__ == "__main__":
    main()
