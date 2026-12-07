"""Saludo de cumpleaños de FRAMI (1920x1080), versión 4: ramo de 7 globos, confeti en capas
(fondo, nítido y desenfocado en primer plano) y serpentinas; base de la pieza original.

Se conserva la estructura (texto a la izquierda, círculo amarillo con globos a la derecha),
la paleta institucional, el logo y los textos. Cambios de criterio:
- globos con volumen (degradé + brillo), forma de gota con nudo, tamaños y profundidades
  distintas; el blanco rompe el borde del círculo;
- sombra de los globos proyectada sobre el círculo (solo dentro del círculo);
- hilos en curvas suaves que convergen en un moño;
- un arco fino en lugar del anillo completo y 4 acentos ubicados con intención (sin confeti
  disperso);
- más aire y jerarquía en el bloque de texto, alineado ópticamente con la ilustración.

Todo se dibuja al doble de tamaño y se reduce (bordes limpios).
Uso: python3 cumple_frami.py <logo_frami.png> <dir_fuentes> <salida.png>
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

K = 2                                   # supermuestreo
W, H = 1920 * K, 1080 * K
AZUL = (44, 58, 140)
AZUL_OSC = (30, 38, 104)
AZUL_GLOBO = (40, 56, 150)
AMARILLO = (247, 205, 32)
ROJO = (222, 10, 48)
BLANCO = (255, 255, 255)
LAVANDA = (214, 221, 255)

# círculo y globos (coordenadas a 1x)
CX, CY, CR = 1520, 540, 315
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


def k(*v):
    return [x * K for x in v]


def fuente(d, nombre, tam):
    return ImageFont.truetype(f"{d}/{nombre}.ttf", int(tam * K))


# ----------------------------------------------------------------- fondo
def fondo():
    t = YY / H
    base = np.array(AZUL, np.float32) * (1 - t[..., None] * 0.45) + \
        np.array(AZUL_OSC, np.float32) * (t[..., None] * 0.45)
    # luz suave detrás del texto y del círculo
    for cx, cy, r, a in ((560, 470, 900, 0.10), (CX, CY, 700, 0.06)):
        g = np.exp(-(((XX - cx * K) ** 2 + (YY - cy * K) ** 2) / (r * K) ** 2))[..., None]
        base = base + (np.array((90, 110, 220), np.float32) - base) * g * a * 3
    # viñeta
    r = np.sqrt(((XX - W / 2) / (W * 0.62)) ** 2 + ((YY - H / 2) / (H * 0.62)) ** 2)
    base *= (1 - 0.22 * np.clip(r - 0.45, 0, 1) ** 1.4)[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")


# ----------------------------------------------------------------- globos
def forma_globo(cx, cy, rx, ry):
    """Polígono en forma de gota (más ancho arriba, se afina hacia el nudo)."""
    pts = []
    for i in range(160):
        a = 2 * math.pi * i / 160
        x, y = math.cos(a), math.sin(a)
        if y > 0:                           # mitad de abajo: se afina
            x *= 1 - 0.22 * y ** 1.6
        pts.append(((cx + rx * x) * K, (cy + ry * y * (1.08 if y > 0 else 1)) * K))
    return pts


def globo(capa, cx, cy, rx, ry, color, claro, oscuro):
    """Globo con degradé radial (luz arriba a la izquierda), brillo y nudo."""
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(forma_globo(cx, cy, rx, ry), fill=255)
    lx, ly = (cx - rx * 0.38) * K, (cy - ry * 0.45) * K
    d = np.sqrt((XX - lx) ** 2 + (YY - ly) ** 2) / (max(rx, ry) * 2.0 * K)
    d = np.clip(d, 0, 1)[..., None]
    c0, c1, c2 = (np.array(c, np.float32) for c in (claro, color, oscuro))
    col = np.where(d < 0.45, c0 + (c1 - c0) * (d / 0.45), c1 + (c2 - c1) * ((d - 0.45) / 0.55))
    g = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).convert("RGBA")
    g.putalpha(m)
    capa.alpha_composite(g)
    # brillo especular suave (elipse inclinada desenfocada, recortada al globo)
    b = Image.new("L", (W, H), 0)
    ImageDraw.Draw(b).ellipse(k(cx - rx * 0.62, cy - ry * 0.68, cx - rx * 0.18, cy - ry * 0.28),
                              fill=150)
    b = b.filter(ImageFilter.GaussianBlur(9 * K))
    b = Image.fromarray((np.asarray(b, np.float32) * np.asarray(m, np.float32) / 255).astype(np.uint8))
    bl = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    bl.putalpha(b)
    capa.alpha_composite(bl)
    dr = ImageDraw.Draw(capa)
    # nudo
    ny = cy + ry * 1.08
    dr.polygon(k(cx - 11, ny + 16, cx + 11, ny + 16, cx, ny - 2), fill=oscuro)
    return cx, ny + 16


def hilo(dr, p0, p1, curva):
    """Curva cúbica suave de p0 (nudo) a p1 (moño)."""
    (x0, y0), (x1, y1) = p0, p1
    c1 = (x0 + curva, y0 + (y1 - y0) * 0.35)
    c2 = (x1 - curva * 0.4, y0 + (y1 - y0) * 0.75)
    pts = []
    for i in range(80):
        t = i / 79
        x = (1 - t) ** 3 * x0 + 3 * (1 - t) ** 2 * t * c1[0] + 3 * (1 - t) * t ** 2 * c2[0] + t ** 3 * x1
        y = (1 - t) ** 3 * y0 + 3 * (1 - t) ** 2 * t * c1[1] + 3 * (1 - t) * t ** 2 * c2[1] + t ** 3 * y1
        pts.append((x * K, y * K))
    dr.line(pts, fill=(255, 255, 255, 235), width=int(2.6 * K), joint="curve")


def moño(dr, x, y):
    for lado in (-1, 1):
        dr.ellipse(k(x + lado * 34 - 26, y - 15, x + lado * 34 + 26, y + 15), fill=ROJO)
        dr.ellipse(k(x + lado * 34 - 12, y - 5, x + lado * 34 + 12, y + 5), fill=(170, 0, 35))
    for lado in (-1, 1):                     # colitas
        dr.polygon(k(x, y, x + lado * 22, y + 42, x + lado * 8, y + 46), fill=ROJO)
    dr.ellipse(k(x - 11, y - 11, x + 11, y + 11), fill=(196, 0, 40))


def confeti_pieza(dr, x, y, tam, ang, color, forma, alfa=255):
    c = color + (alfa,)
    if forma == "rect":
        w, h = tam, tam * 0.45
        pts = []
        for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h)):
            ca, sa = math.cos(ang), math.sin(ang)
            pts.append(((x + (dx * ca - dy * sa) / 2) * K, (y + (dx * sa + dy * ca) / 2) * K))
        dr.polygon(pts, fill=c)
    elif forma == "circ":
        r = tam * 0.32
        dr.ellipse(k(x - r, y - r, x + r, y + r), fill=c)
    else:                                   # triángulo
        pts = [((x + tam * 0.5 * math.cos(ang + i * 2.094)) * K,
                (y + tam * 0.5 * math.sin(ang + i * 2.094)) * K) for i in range(3)]
        dr.polygon(pts, fill=c)


def serpentina(dr, x0, y0, ang, largo, color, amp=13, periodo=46, ancho=5):
    """Serpentina enrulada: recorrido recto con oscilación perpendicular que se atenúa."""
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    pts = []
    for i in range(int(largo)):
        t = i / largo
        o = amp * math.sin(2 * math.pi * i / periodo) * (1 - 0.4 * t)
        x = x0 + ca * i - sa * o
        y = y0 + sa * i + ca * o
        pts.append((x * K, y * K))
    dr.line(pts, fill=color, width=int(ancho * K), joint="curve")


COLORES_CONFETI = [AMARILLO, ROJO, BLANCO, (150, 172, 255), AMARILLO, ROJO]


def zona_texto(x, y):
    return (110 < x < 1080 and 150 < y < 760) or (110 < x < 700 and 780 < y < 980)


def confeti(img, semilla, n, tam_rng, alfa_rng, desenfoque=0, sesgo=0.75):
    rng = np.random.default_rng(semilla)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(capa)
    puestos = 0
    while puestos < n:
        # más densidad alrededor del ramo; algo de lluvia por arriba de todo el ancho
        if rng.random() < sesgo:
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(CR * 0.9, CR * 1.9)
            x, y = CX + r * math.cos(a), CY + r * math.sin(a) * 0.95
        else:
            x, y = rng.uniform(20, 1900), rng.uniform(20, 300)
        if not (10 < x < 1910 and 10 < y < 1070) or zona_texto(x, y):
            continue
        confeti_pieza(dr, x, y, rng.uniform(*tam_rng), rng.uniform(0, math.pi),
                      COLORES_CONFETI[rng.integers(len(COLORES_CONFETI))],
                      ("rect", "rect", "circ", "tri")[rng.integers(4)],
                      int(rng.uniform(*alfa_rng)))
        puestos += 1
    if desenfoque:
        capa = capa.filter(ImageFilter.GaussianBlur(desenfoque * K))
    img.alpha_composite(capa)


def ilustracion(img):
    # halo cálido detrás del círculo
    g = np.exp(-(((XX - CX * K) ** 2 + (YY - CY * K) ** 2) / ((CR * 1.45) * K) ** 2)) * 0.32
    halo = np.zeros((H, W, 4), np.uint8)
    halo[..., :3] = (255, 200, 60)
    halo[..., 3] = (g * 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(halo, "RGBA"))
    # círculo con leve degradé
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse(k(CX - CR, CY - CR, CX + CR, CY + CR), fill=255)
    d = np.sqrt((XX - (CX - CR * 0.3) * K) ** 2 + (YY - (CY - CR * 0.35) * K) ** 2) / (CR * 2.2 * K)
    d = np.clip(d, 0, 1)[..., None]
    col = np.array((255, 222, 80), np.float32) * (1 - d) + np.array((236, 176, 10), np.float32) * d
    circ = Image.fromarray(col.astype(np.uint8)).convert("RGBA")
    circ.putalpha(m)
    s = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(s).ellipse(k(CX - CR, CY - CR + 26, CX + CR, CY + CR + 26), fill=(10, 14, 50, 110))
    img.alpha_composite(s.filter(ImageFilter.GaussianBlur(30 * K)))
    img.alpha_composite(circ)

    # serpentinas detrás del ramo
    dr = ImageDraw.Draw(img)
    serpentina(dr, CX + 250, CY - 390, 60, 230, (255, 255, 255, 200))
    serpentina(dr, CX - 420, CY + 250, -20, 200, AMARILLO + (230,))
    serpentina(dr, CX + 300, CY + 300, 110, 180, ROJO + (230,))
    serpentina(dr, 1180, 70, 25, 170, ROJO + (210,), amp=10, periodo=40, ancho=4)

    # confeti de fondo (detrás de los globos)
    confeti(img, 3, 70, (12, 22), (170, 240))

    # ramo: (cx, cy, rx, ry, color, claro, oscuro), de atrás hacia adelante
    ORO = ((240, 178, 0), (255, 226, 110), (176, 112, 0))
    BL = ((245, 246, 252), BLANCO, (190, 196, 224))
    RJ = (ROJO, (255, 92, 110), (150, 0, 30))
    AZ = (AZUL_GLOBO, (96, 116, 220), (22, 30, 90))
    AZC = ((70, 110, 230), (140, 170, 255), (30, 50, 140))
    globos = [
        (CX + 190, CY - 230, 92, 108) + AZC,
        (CX - 250, CY - 250, 86, 100) + ORO,
        (CX + 300, CY - 40, 64, 76) + RJ,
        (CX - 10, CY - 200, 126, 148) + BL,
        (CX - 180, CY + 0, 104, 122) + RJ,
        (CX + 165, CY + 50, 100, 118) + AZ,
        (CX + 30, CY + 105, 66, 78) + ORO,
    ]
    # sombra sobre el círculo
    sg = Image.new("L", (W, H), 0)
    ds = ImageDraw.Draw(sg)
    for cx, cy, rx, ry, *_ in globos:
        ds.polygon([(x + 32 * K, y + 38 * K) for x, y in forma_globo(cx, cy, rx, ry)], fill=95)
    sg = sg.filter(ImageFilter.GaussianBlur(24 * K))
    sg = Image.fromarray((np.asarray(sg, np.float32) * np.asarray(m, np.float32) / 255).astype(np.uint8))
    capa_s = Image.new("RGBA", (W, H), (150, 95, 0, 0))
    capa_s.putalpha(sg)
    img.alpha_composite(capa_s)

    # hilos y moño
    mx, my = CX - 10, CY + 345
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dh = ImageDraw.Draw(capa)
    curvas = (60, -50, 70, 20, -40, 50, 10)
    for (cx, cy, rx, ry, *_), c in zip(globos, curvas):
        hilo(dh, (cx, cy + ry * 1.08 + 16), (mx, my), c)
    hilo(dh, (mx, my), (mx - 40, 1090), 50)
    img.alpha_composite(capa)
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for gl in globos:
        globo(capa, *gl)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sh.putalpha(capa.getchannel("A").filter(ImageFilter.GaussianBlur(10 * K)).point(lambda v: v * 60 // 255))
    img.alpha_composite(sh, (0, 8 * K))
    img.alpha_composite(capa)
    moño(ImageDraw.Draw(img), mx, my)

    # confeti nítido delante y piezas grandes desenfocadas (profundidad)
    confeti(img, 11, 38, (10, 18), (220, 255), sesgo=0.85)
    confeti(img, 29, 9, (34, 54), (200, 235), desenfoque=5, sesgo=0.9)


# ----------------------------------------------------------------- texto
def textos(img, logo, fd):
    d = ImageDraw.Draw(img)
    x0 = 160
    f_feliz = fuente(fd, "PlayfairDisplay-ExtraBoldItalic", 168)
    f_cumple = fuente(fd, "Poppins-ExtraBold", 146)
    d.text(k(x0 - 6, 322), "¡Feliz", font=f_feliz, fill=BLANCO, anchor="ls")
    d.text(k(x0, 470), "cumpleaños", font=f_cumple, fill=BLANCO, anchor="ls")
    wc = f_cumple.getlength("cumpleaños") / K
    d.text(k(x0 + wc + 4, 470), "!", font=f_cumple, fill=AMARILLO, anchor="ls")
    # filete y bajada
    d.rounded_rectangle(k(x0, 548, x0 + 96, 555), radius=4 * K, fill=ROJO)
    f_b = fuente(fd, "Poppins-Regular", 38)
    for i, linea in enumerate(("Deseamos que tengas un día muy especial,",
                               "lleno de alegría y lindos momentos.")):
        d.text(k(x0, 628 + i * 58), linea, font=f_b, fill=LAVANDA, anchor="ls")
    # firma: logo + separador + "Con cariño, FRAMI"
    lh = 128
    lg = logo.resize((round(logo.width * lh * K / logo.height), lh * K), Image.LANCZOS)
    sm = Image.new("RGBA", lg.size, (0, 0, 0, 0))
    sm.putalpha(lg.getchannel("A").filter(ImageFilter.GaussianBlur(10 * K)).point(lambda v: v * 90 // 255))
    yl = 818
    img.alpha_composite(sm, (x0 * K, (yl + 10) * K))
    img.alpha_composite(lg, (x0 * K, yl * K))
    xs = x0 + lg.width / K + 40
    d.line(k(xs, yl + 22, xs, yl + lh - 22), fill=(255, 255, 255, 70), width=int(2 * K))
    d.text(k(xs + 36, yl + 58), "Con cariño,", font=fuente(fd, "Poppins-Regular", 32),
           fill=LAVANDA, anchor="ls")
    f_fr = fuente(fd, "Poppins-ExtraBold", 44)
    x = xs + 36
    for c in "FRAMI":                       # leve espaciado
        d.text(k(x, yl + 108), c, font=f_fr, fill=BLANCO, anchor="ls")
        x += f_fr.getlength(c) / K + 4


def main():
    logo_p, fd, salida = sys.argv[1:4]
    logo = Image.open(logo_p).convert("RGBA")
    logo = logo.crop(logo.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox())
    img = fondo()
    ilustracion(img)
    textos(img, logo, fd)
    out = img.convert("RGB").resize((1920, 1080), Image.LANCZOS)
    # grano muy sutil (evita bandas en los degradés)
    a = np.asarray(out, np.float32) + np.random.default_rng(1).normal(0, 1.4, (1080, 1920, 1))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(salida)


if __name__ == "__main__":
    main()
