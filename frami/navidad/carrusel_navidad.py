"""Carrusel navideño de FRAMI (2 placas 1080x1350): "Carta a Papá Noel".

Idea propia (inspirada en el formato de carrusel con giro hacia el seguro, sin personajes
con derechos): placa 1, una carta con la lista de deseos tildada; placa 2, el regalo con la
tarjeta "Para: tu familia · De: FRAMI" y el llamado a consultar. Paleta de FRAMI y la esfera
dorada del logo navideño.

Uso: python3 carrusel_navidad.py <dir_fuentes> <dir_salida>
(dir_fuentes: Poppins-*.ttf y DancingScript-Bold.ttf)
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
AZUL = (8, 8, 96)
AZUL_2 = (34, 46, 150)
ROJO = (222, 10, 48)
ROJO_OSC = (150, 0, 30)
AMARILLO = (245, 196, 0)
ORO = (226, 178, 60)
ORO_CLARO = (255, 232, 160)
ORO_OSC = (150, 108, 20)
BLANCO = (255, 255, 255)
PAPEL = (251, 247, 237)
TINTA = (20, 26, 90)
CELESTE = (190, 205, 255)
SS = 2


class F:
    def __init__(self, d):
        self.d, self.c = d, {}

    def __call__(self, nombre, tam):
        k = (nombre, int(tam))
        if k not in self.c:
            archivo = "DancingScript-Bold.ttf" if nombre == "Script" else f"Poppins-{nombre}.ttf"
            self.c[k] = ImageFont.truetype(f"{self.d}/{archivo}", int(tam))
        return self.c[k]


def sombra(capa, radio=18, alfa=150, offset=(0, 16)):
    pad = radio * 3
    out = Image.new("RGBA", (capa.width + 2 * pad, capa.height + 2 * pad), (0, 0, 0, 0))
    s = Image.new("RGBA", capa.size, (0, 0, 30, 0))
    s.putalpha(capa.getchannel("A").point(lambda v: v * alfa // 255))
    out.alpha_composite(s, (pad + offset[0], pad + offset[1]))
    out = out.filter(ImageFilter.GaussianBlur(radio))
    out.alpha_composite(capa, (pad, pad))
    return out


def centrar(base, capa, cx, cy):
    base.alpha_composite(capa, (int(cx - capa.width / 2), int(cy - capa.height / 2)))


# ----------------------------------------------------------------- fondo
def fondo(semilla):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W * 0.5) / W) ** 2 + ((yy - H * 0.42) / H) ** 2)
    k = np.clip(r / 0.75, 0, 1)[..., None]
    base = np.array(AZUL_2, np.float32) * (1 - k) + np.array(AZUL, np.float32) * k
    img = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
    # la casita de FRAMI como marca de agua (contorno)
    c = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(c)
    cx, top, w, h = W / 2, 250, 760, 900
    casa = [(cx, top), (cx + w / 2, top + w / 2 * 0.85), (cx + w / 2, top + h),
            (cx - w / 2, top + h), (cx - w / 2, top + w / 2 * 0.85)]
    d.line([(x * SS, y * SS) for x, y in casa + [casa[0]]], fill=(255, 255, 255, 26),
           width=14 * SS, joint="curve")
    img.alpha_composite(c.resize((W, H), Image.LANCZOS))
    # nieve suave
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(semilla)
    for _ in range(110):
        x, y = rng.uniform(0, W), rng.uniform(0, H)
        rr = rng.uniform(2, 6.5)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 255, 255, int(rng.uniform(40, 140))))
    return img


def esfera(img, cx, cy, r, hilo_desde=0):
    """Esfera navideña dorada colgando de un hilo (la del logo navideño)."""
    d = ImageDraw.Draw(img)
    d.line([(cx, hilo_desde), (cx, cy - r - 34)], fill=ORO_CLARO + (200,), width=3)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    dist = np.sqrt((xx - (cx - r * 0.35)) ** 2 + (yy - (cy - r * 0.4)) ** 2) / (r * 2.1)
    kk = np.clip(dist, 0, 1)[..., None]
    col = np.array((255, 225, 120), np.float32) * (1 - kk) + np.array((176, 120, 0), np.float32) * kk
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    bola = Image.fromarray(col.astype(np.uint8)).convert("RGBA")
    bola.putalpha(m)
    img.alpha_composite(sombra(bola, 16, 110, (0, 12)).crop((54, 54, 54 + W, 54 + H)))
    b = Image.new("L", (W, H), 0)
    ImageDraw.Draw(b).ellipse([cx - r * 0.62, cy - r * 0.7, cx - r * 0.1, cy - r * 0.25], fill=170)
    brillo = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    brillo.putalpha(b.filter(ImageFilter.GaussianBlur(10)))
    img.alpha_composite(brillo)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([cx - r * 0.24, cy - r - 30, cx + r * 0.24, cy - r + 4], radius=6, fill=ORO)
    for i in range(1, 4):
        x = cx - r * 0.24 + r * 0.48 * i / 4
        d.line([(x, cy - r - 26), (x, cy - r)], fill=ORO_OSC, width=3)
    d.ellipse([cx - 12, cy - r - 52, cx + 12, cy - r - 28], outline=ORO_CLARO, width=4)


def destello(d, x, y, r, color=AMARILLO):
    p = [(x, y - r), (x + r * 0.18, y - r * 0.18), (x + r, y), (x + r * 0.18, y + r * 0.18),
         (x, y + r), (x - r * 0.18, y + r * 0.18), (x - r, y), (x - r * 0.18, y - r * 0.18)]
    d.polygon(p, fill=color)


def pildora(f, t, tam, relleno, color):
    fn = f("Bold", tam)
    w, h = int(fn.getlength(t)) + 70, int(tam * 2.1)
    im = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * 3 - 1, h * 3 - 1], radius=h * 3 // 2, fill=relleno)
    im = im.resize((w, h), Image.LANCZOS)
    ImageDraw.Draw(im).text((w / 2, h / 2), t, font=fn, fill=color, anchor="mm")
    return im


# ----------------------------------------------------------------- placa 1: la carta
def carta(f):
    w, h = 790, 880
    im = Image.new("RGBA", (w, h), PAPEL + (255,))
    d = ImageDraw.Draw(im)
    # renglones y margen
    for y in range(190, h - 40, 62):
        d.line([(40, y), (w - 40, y)], fill=(190, 205, 235), width=2)
    d.line([(108, 30), (108, h - 30)], fill=(240, 150, 160), width=2)
    # encabezado y texto
    d.text((130, 120), "Querido Papá Noel:", font=f("Script", 78), fill=TINTA, anchor="ls")
    d.text((130, 238), "Este año no te pido mucho…", font=f("Medium", 34), fill=TINTA, anchor="ls")
    deseos = ["Que mi familia esté protegida", "Viajar tranquilo en las fiestas",
              "Que ningún imprevisto me", "arruine el año"]
    y = 362
    for i, t in enumerate(deseos):
        if i != 3:
            d.rounded_rectangle([130, y - 36, 168, y + 2], radius=6, outline=TINTA, width=3)
            d.line([(136, y - 18), (148, y - 4), (178, y - 46)], fill=ROJO, width=7, joint="curve")
        d.text((194, y), t, font=f("SemiBold", 34), fill=TINTA, anchor="ls")
        y += 62 if i != 2 else 62
        if i == 2:
            continue
        if i < 2:
            y += 62
    d.text((w - 70, h - 120), "¡Gracias!", font=f("Script", 64), fill=ROJO, anchor="rs")
    # leve textura de papel
    a = np.asarray(im, np.float32)
    a[..., :3] += np.random.default_rng(2).normal(0, 2.2, (h, w, 1))
    im = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), "RGBA")
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=18, fill=255)
    im.putalpha(m)
    return sombra(im.rotate(-3, resample=Image.BICUBIC, expand=True), 24, 170, (0, 20))


def placa1(f, salida):
    img = fondo(5)
    esfera(img, 905, 255, 62)
    centrar(img, pildora(f, "MI CARTA A PAPÁ NOEL", 30, AMARILLO, AZUL), W / 2, 118)
    centrar(img, carta(f), W / 2 - 10, 700)
    d = ImageDraw.Draw(img)
    destello(d, 140, 300, 30)
    destello(d, 975, 470, 18, BLANCO)
    destello(d, 110, 1120, 20, BLANCO)
    fn = f("SemiBold", 32)
    t = "Deslizá para ver la respuesta"
    tw = fn.getlength(t) + 56
    x0 = W / 2 - tw / 2
    d.text((x0, 1288), t, font=fn, fill=CELESTE, anchor="ls")
    xa, ya = x0 + tw - 34, 1277                     # flecha dibujada
    d.line([(xa, ya), (xa + 34, ya)], fill=CELESTE, width=4)
    d.polygon([(xa + 40, ya), (xa + 26, ya - 10), (xa + 26, ya + 10)], fill=CELESTE)
    img.convert("RGB").save(f"{salida}/frami_navidad_carrusel_1.png")


# ----------------------------------------------------------------- placa 2: el regalo
def regalo(f):
    s = SS
    w, h = 620, 600
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    bx0, by0, bx1, by1 = 70, 250, 550, 590            # caja
    d.rounded_rectangle([bx0 * s, by0 * s, bx1 * s, by1 * s], radius=18 * s, fill=ROJO)
    d.rectangle([bx0 * s, by0 * s, bx1 * s, (by0 + 36) * s], fill=ROJO_OSC)  # sombra de la tapa
    d.rounded_rectangle([50 * s, 170 * s, 570 * s, 262 * s], radius=16 * s, fill=(238, 24, 62))  # tapa
    d.rectangle([272 * s, 170 * s, 348 * s, by1 * s], fill=AMARILLO)                            # cinta
    d.rectangle([272 * s, 230 * s, 348 * s, 262 * s], fill=(220, 168, 0))
    # moño
    for lado in (-1, 1):
        d.ellipse([(310 + lado * 95 - 92) * s, 70 * s, (310 + lado * 95 + 92) * s, 176 * s], fill=AMARILLO)
        d.ellipse([(310 + lado * 95 - 52) * s, 100 * s, (310 + lado * 95 + 52) * s, 150 * s], fill=(220, 168, 0))
    d.ellipse([272 * s, 112 * s, 348 * s, 184 * s], fill=(255, 210, 40))
    im = im.resize((w, h), Image.LANCZOS)
    # brillo suave de la caja
    b = Image.new("L", (w, h), 0)
    ImageDraw.Draw(b).rectangle([90, 280, 200, 570], fill=40)
    brillo = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    brillo.putalpha(b.filter(ImageFilter.GaussianBlur(20)))
    im.alpha_composite(brillo)
    return im


def tarjeta(f):
    w, h = 330, 190
    im = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(0, 30 * SS), (40 * SS, 0), (w * SS, 0), (w * SS, h * SS), (40 * SS, h * SS),
               (0, (h - 30) * SS)], fill=PAPEL)
    d.ellipse([16 * SS, (h / 2 - 12) * SS, 40 * SS, (h / 2 + 12) * SS], fill=(210, 200, 180))
    im = im.resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(im)
    d.text((70, 72), "Para: tu familia", font=f("Script", 40), fill=TINTA, anchor="ls")
    d.text((70, 140), "De: FRAMI", font=f("Script", 40), fill=ROJO, anchor="ls")
    return im.rotate(-12, resample=Image.BICUBIC, expand=True)


def placa2(f, salida):
    img = fondo(9)
    esfera(img, 140, 210, 50)
    d = ImageDraw.Draw(img)
    d.text((W / 2, 180), "Ese deseo", font=f("ExtraBold", 92), fill=BLANCO, anchor="ms")
    d.text((W / 2 + 10, 300), "te lo cumplimos nosotros", font=f("Script", 92), fill=AMARILLO,
           anchor="ms")
    rg = regalo(f)
    img.alpha_composite(sombra(rg, 24, 160, (0, 22)), (int(W / 2 - rg.width / 2) - 72 - 40,
                                                      385 - 72))
    tg = tarjeta(f)
    img.alpha_composite(sombra(tg, 14, 140, (0, 10)), (640 - 42, 640 - 42))
    d = ImageDraw.Draw(img)
    # cordón de la tarjeta al moño
    d.line([(W / 2 - 40, 500), (668, 690)], fill=PAPEL, width=3)
    destello(d, 940, 400, 30)
    destello(d, 110, 640, 20, BLANCO)
    d.text((W / 2, 1060), "¿Tenés dudas sobre tu seguro?", font=f("Bold", 50), fill=BLANCO,
           anchor="ms")
    d.text((W / 2, 1118), "Estamos para asesorarte.", font=f("Medium", 38), fill=CELESTE,
           anchor="ms")
    p = pildora(f, "Escribinos  ·  3764 886646", 36, ROJO, BLANCO)
    img.alpha_composite(sombra(p, 12, 140, (0, 8)), (int(W / 2 - p.width / 2) - 36, 1180 - 36))
    img.convert("RGB").save(f"{salida}/frami_navidad_carrusel_2.png")


def main():
    fuentes, salida = sys.argv[1:3]
    f = F(fuentes)
    placa1(f, salida)
    placa2(f, salida)


if __name__ == "__main__":
    main()
