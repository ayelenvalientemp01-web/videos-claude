"""Tres direcciones de diseño para el saludo de cumpleaños de FRAMI (1920x1080).

  A. Geométrica (Bauhaus): fondo claro, texto azul, globos y formas planas geométricas.
  B. Tarjeta de vidrio: fondo azul, globos grandes desenfocados, tarjeta translúcida centrada.
  C. Amarilla audaz: fondo amarillo, texto azul, ramo de globos con confeti, franja azul con firma.

Reutiliza los dibujos de globos, hilos, moño y confeti de cumple_frami.py.
Uso: python3 cumple_opciones.py <logo_frami.png> <dir_fuentes> <dir_salida>
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import cumple_frami as cf
from cumple_frami import (AMARILLO, AZUL, AZUL_GLOBO, AZUL_OSC, BLANCO, H, K, LAVANDA, ROJO, W,
                          XX, YY, confeti_pieza, forma_globo, fuente, globo, hilo, k, moño,
                          serpentina)

NAVY = (24, 32, 96)
CREMA = (247, 244, 236)
GRIS_AZ = (84, 92, 140)
TEXTO_1 = "Deseamos que tengas un día muy especial,"
TEXTO_2 = "lleno de alegría y lindos momentos."

RJ = (ROJO, (255, 92, 110), (150, 0, 30))
BL = ((245, 246, 252), BLANCO, (190, 196, 224))
AZ = (AZUL_GLOBO, (96, 116, 220), (22, 30, 90))
AZC = ((70, 110, 230), (140, 170, 255), (30, 50, 140))
ORO = ((240, 178, 0), (255, 226, 110), (176, 112, 0))


def cortar_logo(logo):
    return logo.crop(logo.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())


def logo_alto(logo, alto):
    return logo.resize((round(logo.width * alto * K / logo.height), int(alto * K)), Image.LANCZOS)


def grano(img, sigma=1.4):
    out = img.convert("RGB").resize((1920, 1080), Image.LANCZOS)
    a = np.asarray(out, np.float32) + np.random.default_rng(1).normal(0, sigma, (1080, 1920, 1))
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def titulo(d, fd, x0, y_feliz, y_cumple, color, color_excl, tam1=168, tam2=146, anchor="ls"):
    f1 = fuente(fd, "PlayfairDisplay-ExtraBoldItalic", tam1)
    f2 = fuente(fd, "Poppins-ExtraBold", tam2)
    if anchor == "ms":                       # centrado
        wc = (f2.getlength("cumpleaños") + f2.getlength("!") + 4 * K) / K
        d.text(k(x0, y_feliz), "¡Feliz", font=f1, fill=color, anchor="ms")
        xc = x0 - wc / 2
        d.text(k(xc, y_cumple), "cumpleaños", font=f2, fill=color, anchor="ls")
        d.text(k(xc + f2.getlength("cumpleaños") / K + 4, y_cumple), "!", font=f2,
               fill=color_excl, anchor="ls")
        return
    d.text(k(x0 - 6, y_feliz), "¡Feliz", font=f1, fill=color, anchor="ls")
    d.text(k(x0, y_cumple), "cumpleaños", font=f2, fill=color, anchor="ls")
    d.text(k(x0 + f2.getlength("cumpleaños") / K + 4, y_cumple), "!", font=f2,
           fill=color_excl, anchor="ls")


def firma(img, logo, fd, x0, y, color_txt, color_sub, color_sep, alto=118):
    d = ImageDraw.Draw(img)
    lg = logo_alto(logo, alto)
    img.alpha_composite(lg, (int(x0 * K), int(y * K)))
    xs = x0 + lg.width / K + 38
    d.line(k(xs, y + 20, xs, y + alto - 20), fill=color_sep, width=int(2 * K))
    d.text(k(xs + 34, y + alto * 0.45), "Con cariño,", font=fuente(fd, "Poppins-Regular", 30),
           fill=color_sub, anchor="ls")
    f = fuente(fd, "Poppins-ExtraBold", 42)
    x = xs + 34
    for c in "FRAMI":
        d.text(k(x, y + alto * 0.85), c, font=f, fill=color_txt, anchor="ls")
        x += f.getlength(c) / K + 4


# ===================================================================== A. geométrica
def opcion_a(logo, fd, salida):
    img = Image.new("RGBA", (W, H), CREMA + (255,))
    d = ImageDraw.Draw(img)
    # bloques geométricos a la derecha
    d.ellipse(k(1920 - 620, 1080 - 560, 1920 + 620, 1080 + 680), fill=NAVY)          # cuarto azul
    d.pieslice(k(1180, -300, 1700, 220), 0, 180, fill=AMARILLO)                       # medio sol
    d.ellipse(k(1700, 120, 1850, 270), outline=ROJO, width=int(10 * K))               # aro rojo
    # grilla de puntos
    for i in range(6):
        for j in range(5):
            x, y = 1185 + i * 30, 560 + j * 30
            d.ellipse(k(x - 4, y - 4, x + 4, y + 4), fill=NAVY + (150,))
    # globos planos: círculo + nudo + hilo recto que converge
    base = (1560, 980)
    globos = [((1370, 410), 104, ROJO, None), ((1600, 300), 96, AZUL_GLOBO, None),
              ((1530, 560), 86, BLANCO, NAVY), ((1760, 520), 70, AMARILLO, None)]
    for (x, y), r, col, borde in globos:
        d.line(k(x, y + r + 12, *base), fill=NAVY if (x, y) != (1760, 520) else BLANCO,
               width=int(2.4 * K))
    for (x, y), r, col, borde in globos:
        d.ellipse(k(x - r, y - r, x + r, y + r), fill=col,
                  outline=borde, width=int(5 * K) if borde else 0)
        d.polygon(k(x - 10, y + r + 14, x + 10, y + r + 14, x, y + r - 2),
                  fill=borde or col)
        # reflejo geométrico (cuarto de aro)
        d.arc(k(x - r * 0.68, y - r * 0.68, x + r * 0.68, y + r * 0.68), 195, 255,
              fill=(255, 255, 255, 170) if col != BLANCO else NAVY + (90,), width=int(7 * K))
    # confeti plano y controlado
    for (x, y, tam, ang, col, forma) in [(1220, 300, 26, 0.5, ROJO, "tri"),
                                         (1840, 400, 22, 1.2, NAVY, "rect"),
                                         (1290, 760, 20, 0.3, AMARILLO, "rect"),
                                         (1700, 80, 16, 0, NAVY, "circ"),
                                         (1150, 980, 22, 2.0, ROJO, "rect")]:
        confeti_pieza(d, x, y, tam, ang, col, forma)
    # texto
    titulo(d, fd, 160, 322, 470, NAVY, ROJO)
    d.rounded_rectangle(k(160, 548, 256, 555), radius=4 * K, fill=ROJO)
    fb = fuente(fd, "Poppins-Regular", 38)
    d.text(k(160, 628), TEXTO_1, font=fb, fill=GRIS_AZ, anchor="ls")
    d.text(k(160, 686), TEXTO_2, font=fb, fill=GRIS_AZ, anchor="ls")
    firma(img, logo, fd, 160, 818, NAVY, GRIS_AZ, NAVY + (60,))
    grano(img, 1.0).save(f"{salida}/cumple_frami_opcion_A_geometrica.png")


# ===================================================================== B. vidrio
def opcion_b(logo, fd, salida):
    img = cf.fondo()
    # globos grandes alrededor, desenfocados (profundidad)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for g in [(170, 170, 190, 224) + RJ, (1770, 250, 210, 248) + BL, (1700, 930, 180, 212) + AZC,
              (260, 940, 160, 190) + ORO, (1000, -40, 120, 140) + AZC]:
        globo(capa, *g)
    img.alpha_composite(capa.filter(ImageFilter.GaussianBlur(14 * K)))
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dh = ImageDraw.Draw(capa)
    for (x, y), dest, c in [((1560, 430), (1500, 1090), 40), ((430, 330), (470, 1090), -40)]:
        hilo(dh, (x, y), dest, c)
    img.alpha_composite(capa)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for g in [(1560, 300, 84, 100) + RJ, (430, 210, 76, 90) + BL, (1440, 860, 62, 74) + ORO]:
        globo(capa, *g)
    img.alpha_composite(capa)
    rng = np.random.default_rng(5)
    d = ImageDraw.Draw(img)
    for _ in range(70):
        x, y = rng.uniform(30, 1890), rng.uniform(30, 1050)
        if 380 < x < 1540 and 150 < y < 930:
            continue
        confeti_pieza(d, x, y, rng.uniform(10, 18), rng.uniform(0, 3),
                      (AMARILLO, ROJO, BLANCO, (150, 172, 255))[rng.integers(4)],
                      ("rect", "rect", "circ", "tri")[rng.integers(4)], 230)
    # tarjeta de vidrio
    x0, y0, x1, y1 = 420, 150, 1500, 930
    caja = tuple(int(v * K) for v in (x0, y0, x1, y1))
    sombra = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle(k(x0, y0 + 24, x1, y1 + 24), radius=56 * K,
                                             fill=(8, 10, 40, 120))
    img.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(30 * K)))
    fondo_ = img.crop(caja).filter(ImageFilter.GaussianBlur(26 * K))
    m = Image.new("L", fondo_.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, fondo_.width - 1, fondo_.height - 1],
                                        radius=56 * K, fill=255)
    img.paste(fondo_, caja[:2], m)
    tinte = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(tinte).rounded_rectangle(k(x0, y0, x1, y1), radius=56 * K,
                                            fill=(255, 255, 255, 26),
                                            outline=(255, 255, 255, 110), width=int(2 * K))
    img.alpha_composite(tinte)
    d = ImageDraw.Draw(img)
    cx = (x0 + x1) / 2
    lg = logo_alto(logo, 96)
    img.alpha_composite(lg, (int(cx * K - lg.width / 2), int(205 * K)))
    titulo(d, fd, cx, 468, 600, BLANCO, AMARILLO, 150, 128, anchor="ms")
    d.rounded_rectangle(k(cx - 48, 650, cx + 48, 657), radius=4 * K, fill=ROJO)
    fb = fuente(fd, "Poppins-Regular", 34)
    d.text(k(cx, 724), TEXTO_1, font=fb, fill=LAVANDA, anchor="ms")
    d.text(k(cx, 774), TEXTO_2, font=fb, fill=LAVANDA, anchor="ms")
    d.text(k(cx, 862), "Con cariño,  FRAMI", font=fuente(fd, "Poppins-SemiBold", 32),
           fill=BLANCO, anchor="ms")
    grano(img).save(f"{salida}/cumple_frami_opcion_B_vidrio.png")


# ===================================================================== C. amarilla
def opcion_c(logo, fd, salida):
    t = YY / H
    base = np.array((252, 214, 52), np.float32) * (1 - t[..., None]) + \
        np.array((240, 190, 20), np.float32) * t[..., None]
    img = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    # círculo blanco suave detrás del ramo
    halo = np.exp(-(((XX - 1480 * K) ** 2 + (YY - 430 * K) ** 2) / (420 * K) ** 2)) * 0.45
    capa = np.zeros((H, W, 4), np.uint8)
    capa[..., :3] = 255
    capa[..., 3] = (halo * 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(capa, "RGBA"))
    serpentina(d, 1060, 120, 15, 220, NAVY + (220,), amp=12)
    serpentina(d, 1800, 640, 120, 200, ROJO + (230,))
    # ramo
    globos = [(1640, 200, 92, 108) + AZC, (1290, 230, 86, 100) + RJ, (1470, 200, 120, 142) + BL,
              (1330, 440, 104, 122) + AZ, (1620, 440, 100, 118) + RJ, (1490, 560, 70, 82) + BL]
    mx, my = 1470, 900
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dh = ImageDraw.Draw(capa)
    for (cx, cy, rx, ry, *_), c in zip(globos, (40, -60, 10, -40, 50, 5)):
        hilo(dh, (cx, cy + ry * 1.08 + 16), (mx, my), c)
    # en fondo amarillo los hilos van en azul
    a = np.asarray(capa).copy()
    a[..., :3] = NAVY
    img.alpha_composite(Image.fromarray(a, "RGBA"))
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for g in globos:
        globo(capa, *g)
    sh = Image.new("RGBA", (W, H), (120, 70, 0, 0))
    sh.putalpha(capa.getchannel("A").filter(ImageFilter.GaussianBlur(18 * K)).point(
        lambda v: v * 90 // 255))
    img.alpha_composite(sh, (int(24 * K), int(30 * K)))
    img.alpha_composite(capa)
    moño(ImageDraw.Draw(img), mx, my - 30)
    rng = np.random.default_rng(8)
    d = ImageDraw.Draw(img)
    for _ in range(90):
        x, y = rng.uniform(1000, 1900), rng.uniform(20, 860)
        if rng.random() < 0.25:
            x = rng.uniform(40, 1000)
            y = rng.uniform(20, 140)
        confeti_pieza(d, x, y, rng.uniform(10, 20), rng.uniform(0, 3),
                      (NAVY, ROJO, BLANCO, NAVY)[rng.integers(4)],
                      ("rect", "rect", "circ", "tri")[rng.integers(4)], 235)
    # franja azul con firma
    d.rectangle(k(0, 905, 1920, 1080), fill=NAVY)
    d.rectangle(k(0, 905, 1920, 911), fill=ROJO)
    titulo(d, fd, 160, 330, 478, NAVY, ROJO)
    d.rounded_rectangle(k(160, 552, 256, 559), radius=4 * K, fill=ROJO)
    fb = fuente(fd, "Poppins-Medium", 38)
    d.text(k(160, 632), TEXTO_1, font=fb, fill=(60, 52, 40), anchor="ls")
    d.text(k(160, 690), TEXTO_2, font=fb, fill=(60, 52, 40), anchor="ls")
    firma(img, logo, fd, 160, 934, BLANCO, LAVANDA, (255, 255, 255, 80), alto=118)
    grano(img, 1.0).save(f"{salida}/cumple_frami_opcion_C_amarilla.png")


def main():
    logo_p, fd, salida = sys.argv[1:4]
    logo = cortar_logo(Image.open(logo_p).convert("RGBA"))
    opcion_a(logo, fd, salida)
    opcion_b(logo, fd, salida)
    opcion_c(logo, fd, salida)


if __name__ == "__main__":
    main()
