"""Carrusel navideño de FRAMI (2 placas 1080x1350) con la estructura de la referencia que pasó
la dueña: una mano sosteniendo un sobre sobre fondo de color con la forma de la marca detrás.

La mano es la de Papá Noel (guante blanco, manga roja con puño de piel), dibujada acá; no se
usa ningún personaje con derechos.
Placa 1: sobre cerrado con sello "Polo Norte" y el texto del Grinch + logo FRAMI.
Placa 2: sobre abierto con la tarjeta "¡Que no te agarre ningún imprevisto!" + cierre.

Uso: python3 carrusel_sobre_noel.py <dir_fuentes> <dir_salida>
"""
import math
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
K = 2
AZUL = (12, 14, 92)
AZUL_2 = (40, 52, 170)
ROJO = (226, 12, 52)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)
PAPEL = (246, 238, 216)
PAPEL_SOM = (226, 214, 186)
GUANTE = (250, 250, 252)
GUANTE_SOM = (224, 227, 238)
LOGO = "../recursos/logo_frami.png"


class F:
    def __init__(self, d):
        self.d, self.c = d, {}

    def __call__(self, nombre, tam):
        key = (nombre, int(tam * K))
        if key not in self.c:
            self.c[key] = ImageFont.truetype(f"{self.d}/Poppins-{nombre}.ttf", int(tam * K))
        return self.c[key]


def k(*v):
    return [x * K for x in v]


def capa(w=W, h=H):
    return Image.new("RGBA", (int(w * K), int(h * K)), (0, 0, 0, 0))


def ruido(im, fuerza, semilla):
    a = np.asarray(im).astype(np.float32)
    n = np.random.default_rng(semilla).normal(0, fuerza, a.shape[:2])[..., None]
    a[..., :3] = np.clip(a[..., :3] + n, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def sombra(alfa, blur, opac, color=(0, 0, 30)):
    s = Image.new("RGBA", alfa.size, color + (0,))
    s.putalpha(alfa.filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: v * opac // 255))
    return s


def mascara(im):
    return im.split()[3]


# ------------------------------------------------------------------ fondo
def fondo(semilla):
    yy, xx = np.mgrid[0:H * K, 0:W * K].astype(np.float32)
    t = yy / (H * K)
    base = np.array(AZUL_2, np.float32) * (1 - t[..., None]) + np.array(AZUL, np.float32) * t[..., None]
    g = np.exp(-(((xx - W * K * 0.45) / (W * K * 0.6)) ** 2 + ((yy - H * K * 0.42) / (H * K * 0.45)) ** 2))
    base = base + (np.array((90, 110, 230), np.float32) - base) * (g * 0.35)[..., None]
    img = Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")
    # la casita de FRAMI grande y translúcida detrás (como el escudo de la referencia)
    L = capa()
    d = ImageDraw.Draw(L)
    cx, top, w, hombro, base_y = W / 2, 250, 600, 520, 1060
    casa = [(cx, top), (cx + w / 2, hombro), (cx + w / 2, base_y), (cx + 90, base_y),
            (cx, base_y + 110), (cx - 90, base_y), (cx - w / 2, base_y), (cx - w / 2, hombro)]
    d.polygon([(x * K, y * K) for x, y in casa], fill=(255, 255, 255, 14))
    d.line([(x * K, y * K) for x, y in casa + [casa[0]]], fill=(255, 255, 255, 46),
           width=int(22 * K), joint="curve")
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(1.5 * K)))
    return ruido(img, 2.0, semilla)


# ------------------------------------------------------------------ piezas locales
# Todo lo del sobre y la mano se dibuja en un lienzo local (sin rotar) de S x S unidades con el
# centro del sobre en (S/2, S/2); después se rota junto y se pega.
S = 1900
C = S / 2


def P(x, y):
    return ((C + x) * K, (C + y) * K)


def poly(d, pts, **kw):
    d.polygon([P(x, y) for x, y in pts], **kw)


def piel(L, cx, cy, rx, ry, ang, semilla):
    """Puño de piel blanca: un óvalo con borde irregular de mechones y sombreado."""
    rng = np.random.default_rng(semilla)
    m = Image.new("L", L.size, 0)
    dm = ImageDraw.Draw(m)
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    dm.polygon([P(cx + rx * math.cos(a) * ca - ry * math.sin(a) * sa,
                  cy + rx * math.cos(a) * sa + ry * math.sin(a) * ca)
                for a in np.linspace(0, 2 * math.pi, 120)], fill=255)
    for _ in range(260):
        a = rng.uniform(0, 2 * math.pi)
        rr = rng.uniform(0.86, 1.04)
        x = cx + rx * rr * math.cos(a) * ca - ry * rr * math.sin(a) * sa
        y = cy + rx * rr * math.cos(a) * sa + ry * rr * math.sin(a) * ca
        r = rng.uniform(16, 32)
        dm.ellipse([*P(x - r, y - r), *P(x + r, y + r)], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(2 * K))
    # sombreado: más oscuro abajo a la derecha + textura
    h, w = m.size[1], m.size[0]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    px, py = (C + cx) * K, (C + cy) * K
    dd = ((xx - px) * 0.7 + (yy - py) * 0.7) / (max(rx, ry) * K)
    sh = np.clip(dd, -1, 1)
    tex = np.asarray(Image.fromarray((rng.random((h // 5, w // 5)) * 255).astype(np.uint8))
                     .resize((w, h), Image.BICUBIC), np.float32) / 255
    fino = rng.normal(0, 1, (h, w)).astype(np.float32)
    val = 246 - 34 * np.clip(sh, 0, 1) + 8 * np.clip(-sh, 0, 1) - 22 * tex + 7 * fino
    col = np.stack([val, val, val + 6], -1)
    fur = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8)).convert("RGBA")
    fur.putalpha(m)
    L.alpha_composite(sombra(m, 14, 120), (int(6 * K), int(16 * K)))
    L.alpha_composite(fur)


def manga(L, pts, semilla):
    d = ImageDraw.Draw(L)
    poly(d, pts, fill=(196, 10, 40))
    # pliegues
    m = Image.new("L", L.size, 0)
    poly(ImageDraw.Draw(m), pts, fill=255)
    Pl = Image.new("RGBA", L.size, (0, 0, 0, 0))
    dp = ImageDraw.Draw(Pl)
    x0, y0 = pts[0]
    for i, (dx, dy) in enumerate(((160, 60), (300, 180), (440, 300))):
        dp.line([P(x0 + dx - 120, y0 + dy + 150), P(x0 + dx + 120, y0 + dy - 60)],
                fill=(110, 0, 20, 150), width=int(46 * K))
        dp.line([P(x0 + dx - 80, y0 + dy + 110), P(x0 + dx + 150, y0 + dy - 70)],
                fill=(255, 70, 90, 70), width=int(20 * K))
    Pl = Pl.filter(ImageFilter.GaussianBlur(22 * K))
    Pl.putalpha(ImageChops.multiply(Pl.split()[3], m))
    L.alpha_composite(Pl)


def guante_forma(d, pts, color):
    poly(d, pts, fill=color)


def dedos(L, base_y, xs, largos, ancho):
    """Dedos del guante: los nudillos asoman por arriba del borde del sobre (base_y) y los dedos
    caen por delante. Estilo ilustración: blanco con contorno suave y sombra lateral."""
    LINEA = (178, 186, 210, 255)
    for n, (x, lg) in enumerate(zip(xs, largos)):
        Dg = Image.new("RGBA", L.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(Dg)
        caja = [*P(x - ancho / 2, base_y - 62), *P(x + ancho / 2, base_y + lg)]
        d.rounded_rectangle(caja, radius=ancho / 2 * K, fill=GUANTE)
        m = mascara(Dg)
        L.alpha_composite(sombra(m, 8, 90, (60, 40, 20)), (int(-3 * K), int(10 * K)))
        Sh = Image.new("RGBA", L.size, (0, 0, 0, 0))
        ds = ImageDraw.Draw(Sh)
        ds.rounded_rectangle([*P(x + ancho * 0.22, base_y - 62), *P(x + ancho / 2 + 10, base_y + lg)],
                             radius=ancho / 3 * K, fill=GUANTE_SOM + (255,))
        ds.line([P(x - ancho / 2, base_y - 4), P(x + ancho / 2, base_y - 4)],
                fill=(222, 226, 238, 255), width=int(10 * K))
        Sh = Sh.filter(ImageFilter.GaussianBlur(8 * K))
        Sh.putalpha(ImageChops.multiply(Sh.split()[3], m))
        Dg.alpha_composite(Sh)
        ImageDraw.Draw(Dg).rounded_rectangle(caja, radius=ancho / 2 * K, outline=LINEA,
                                             width=int(3 * K))
        # pliegue de la falange
        ImageDraw.Draw(Dg).arc([*P(x - ancho * 0.26, base_y + lg * 0.48 - 10),
                                *P(x + ancho * 0.26, base_y + lg * 0.48 + 10)], 200, 340,
                               fill=LINEA, width=int(2.5 * K))
        L.alpha_composite(ruido(Dg, 1.6, 9 + n))


def pulgar(L, cx, cy, largo, ancho, ang):
    """Pulgar del guante apoyado por delante del sobre."""
    T = Image.new("RGBA", (int((largo + 60) * K), int((largo + 60) * K)), (0, 0, 0, 0))
    d = ImageDraw.Draw(T)
    c = (largo + 60) / 2
    d.rounded_rectangle([(c - ancho / 2) * K, (c - largo / 2) * K, (c + ancho / 2) * K,
                         (c + largo / 2) * K], radius=ancho / 2 * K, fill=GUANTE)
    caja = [(c - ancho / 2) * K, (c - largo / 2) * K, (c + ancho / 2) * K, (c + largo / 2) * K]
    m = mascara(T)
    Sh = Image.new("RGBA", T.size, (0, 0, 0, 0))
    ImageDraw.Draw(Sh).rounded_rectangle([(c + ancho * 0.25) * K, (c - largo / 2) * K,
                                          (c + ancho / 2 + 4) * K, (c + largo / 2) * K],
                                         radius=ancho / 4 * K, fill=GUANTE_SOM + (230,))
    Sh = Sh.filter(ImageFilter.GaussianBlur(7 * K))
    Sh.putalpha(ImageChops.multiply(Sh.split()[3], m))
    T.alpha_composite(Sh)
    ImageDraw.Draw(T).rounded_rectangle(caja, radius=ancho / 2 * K, outline=(178, 186, 210),
                                        width=int(3 * K))
    ImageDraw.Draw(T).arc([(c - ancho * 0.3) * K, (c - largo / 2 + 14) * K, (c + ancho * 0.3) * K,
                           (c - largo / 2 + 50) * K], 200, 340, fill=(200, 204, 220), width=int(3 * K))
    T = T.rotate(ang, resample=Image.BICUBIC)
    px, py = P(cx, cy)
    pos = (int(px - T.width / 2), int(py - T.height / 2))
    L.alpha_composite(sombra(mascara(T), 8, 110, (60, 40, 20)), (pos[0] - int(4 * K), pos[1] + int(10 * K)))
    L.alpha_composite(ruido(T, 2.0, 4), pos)


def texto_arco(L, f, cx, cy, r, texto, tam, color, inicio=-90):
    fn = f("Bold", tam)
    total = sum(fn.getlength(c) / K for c in texto)
    ang = inicio - math.degrees(total / r) / 2
    for c in texto:
        wc = fn.getlength(c) / K
        a = ang + math.degrees(wc / 2 / r)
        g = Image.new("RGBA", (int(tam * 2 * K), int(tam * 2 * K)), (0, 0, 0, 0))
        ImageDraw.Draw(g).text((g.width / 2, g.height / 2), c, font=fn, fill=color, anchor="mm")
        g = g.rotate(-(a + 90), resample=Image.BICUBIC)
        x = cx + r * math.cos(math.radians(a))
        y = cy + r * math.sin(math.radians(a))
        px, py = P(x, y)
        L.alpha_composite(g, (int(px - g.width / 2), int(py - g.height / 2)))
        ang += math.degrees(wc / r)


def sello_polo(L, f, cx, cy):
    d = ImageDraw.Draw(L)
    col = (200, 14, 50, 235)
    for r, w in ((86, 4.5), (60, 2.5)):
        d.ellipse([*P(cx - r, cy - r), *P(cx + r, cy + r)], outline=col, width=int(w * K))
    texto_arco(L, f, cx, cy, 73, "POLO NORTE", 17, col, -90)
    # estrella central
    pts = []
    for i in range(10):
        a = math.radians(-90 + i * 36)
        rr = 34 if i % 2 == 0 else 14
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    poly(d, pts, fill=col)


# ------------------------------------------------------------------ placa 1
def placa1(f, salida):
    img = fondo(1)
    L = Image.new("RGBA", (S * K, S * K), (0, 0, 0, 0))
    ew, eh = 360, 232                      # medio ancho / medio alto del sobre
    # brazo: manga + puño (detrás del sobre) y muñeca del guante
    manga(L, [(200, 290), (380, 160), (1000, 640), (1000, 1000), (600, 1000)], 3)
    piel(L, 300, 280, 160, 100, -38, 4)
    # sobre (dorso, cerrado)
    E = Image.new("RGBA", L.size, (0, 0, 0, 0))
    de = ImageDraw.Draw(E)
    de.rounded_rectangle([*P(-ew, -eh), *P(ew, eh)], radius=10 * K, fill=PAPEL)
    vy = -eh + eh * 1.0
    poly(de, [(-ew, -eh), (0, vy), (ew, -eh)], fill=(250, 244, 226))
    de.line([P(-ew, -eh), P(0, vy), P(ew, -eh)], fill=PAPEL_SOM, width=int(3 * K))
    de.line([P(-ew, eh), P(-60, 30)], fill=PAPEL_SOM, width=int(2.5 * K))
    de.line([P(ew, eh), P(60, 30)], fill=PAPEL_SOM, width=int(2.5 * K))
    E = ruido(E, 3.0, 5)
    # sombra de la solapa
    ms = Image.new("L", L.size, 0)
    poly(ImageDraw.Draw(ms), [(-ew, -eh), (0, vy), (ew, -eh)], fill=255)
    sh_sol = sombra(ms, 8, 60, (120, 90, 40))
    sh_sol.putalpha(ImageChops.multiply(sh_sol.split()[3], ImageChops.invert(ms)))
    L.alpha_composite(sombra(mascara(E), 26, 150), (int(10 * K), int(26 * K)))
    L.alpha_composite(E)
    L.alpha_composite(sh_sol, (0, int(6 * K)))
    sello_polo(L, f, 0, vy - 6)
    # texto del sobre
    d = ImageDraw.Draw(L)
    for i, t in enumerate(("El verdadero terror de diciembre", "no es el Grinch, es dejar a tu",
                           "familia desprotegida.")):
        d.text(P(0, 128 + i * 44), t, font=f("Bold", 34), fill=AZUL, anchor="ms")
    # dedos por encima del borde superior
    dedos(L, -eh, [-170, -86, -2, 82], [112, 138, 130, 100], 84)
    L = L.rotate(11, resample=Image.BICUBIC, center=(C * K, C * K))
    cx, cy = 520, 610
    pegar(img, L, cx, cy)
    # logo
    lg = Image.open(LOGO).convert("RGBA")
    lh = 150
    lg = lg.resize((int(lg.width * lh / lg.height * K), int(lh * K)), Image.LANCZOS)
    img.alpha_composite(sombra(mascara(lg), 8, 80).crop((0, 0, lg.width, lg.height)),
                        (int(110 * K), int(1110 * K + 6 * K)))
    img.alpha_composite(lg, (int(110 * K), int(1110 * K)))
    salvar(img, f"{salida}/frami_navidad_noel_1.png")


# ------------------------------------------------------------------ placa 2
def placa2(f, salida):
    img = fondo(2)
    L = Image.new("RGBA", (S * K, S * K), (0, 0, 0, 0))
    ew, eh = 330, 200
    manga(L, [(190, 260), (370, 130), (1000, 600), (1000, 1000), (600, 1000)], 6)
    piel(L, 290, 250, 160, 100, -38, 8)
    # dorso del sobre + solapa abierta
    E = Image.new("RGBA", L.size, (0, 0, 0, 0))
    de = ImageDraw.Draw(E)
    de.rounded_rectangle([*P(-ew, -eh), *P(ew, eh)], radius=10 * K, fill=(232, 222, 196))
    poly(de, [(-ew, -eh + 2), (0, -eh - 210), (ew, -eh + 2)], fill=(238, 229, 205))
    poly(de, [(-ew + 30, -eh + 2), (0, -eh - 180), (ew - 30, -eh + 2)], fill=(222, 210, 180))
    E = ruido(E, 3.0, 11)
    L.alpha_composite(sombra(mascara(E), 26, 150), (int(10 * K), int(26 * K)))
    L.alpha_composite(E)
    # dedos agarrando el dorso por arriba a la izquierda (detrás de la tarjeta)
    # tarjeta
    T = Image.new("RGBA", L.size, (0, 0, 0, 0))
    dt = ImageDraw.Draw(T)
    tx0, tx1, ty0 = -250, 250, -eh - 150
    dt.rectangle([*P(tx0, ty0), *P(tx1, eh - 40)], fill=(252, 252, 250))
    T = ruido(T, 2.0, 12)
    L.alpha_composite(sombra(mascara(T), 12, 110), (0, int(8 * K)))
    L.alpha_composite(T)
    d = ImageDraw.Draw(L)
    d.text(P(0, ty0 + 86), "¡Que no te agarre", font=f("ExtraBold", 44), fill=AZUL, anchor="ms")
    d.text(P(0, ty0 + 140), "ningún imprevisto!", font=f("ExtraBold", 44), fill=AZUL, anchor="ms")
    d.text(P(0, ty0 + 190), "Tu familia merece tranquilidad.", font=f("Medium", 24), fill=AZUL,
           anchor="ms")
    poly(d, [(-22, ty0 + 256), (22, ty0 + 256), (0, ty0 + 226)], fill=ROJO)
    # frente del sobre (bolsillo en V)
    Fr = Image.new("RGBA", L.size, (0, 0, 0, 0))
    df = ImageDraw.Draw(Fr)
    vy = -eh + eh * 1.15
    poly(df, [(-ew, -eh + 40), (-30, vy), (30, vy), (ew, -eh + 40), (ew, eh), (-ew, eh)], fill=PAPEL)
    poly(df, [(-ew, -eh + 40), (-20, vy + 6), (-ew, eh)], fill=(250, 243, 224))
    poly(df, [(ew, -eh + 40), (20, vy + 6), (ew, eh)], fill=(250, 243, 224))
    poly(df, [(-ew, eh), (0, vy - 40), (ew, eh)], fill=(241, 232, 208))
    df.line([P(-ew, eh), P(0, vy - 40), P(ew, eh)], fill=PAPEL_SOM, width=int(2.5 * K))
    Fr = ruido(Fr, 3.0, 13)
    rec = Image.new("L", L.size, 0)
    ImageDraw.Draw(rec).rounded_rectangle([*P(-ew, -eh), *P(ew, eh)], radius=10 * K, fill=255)
    Fr.putalpha(ImageChops.multiply(Fr.split()[3], rec))
    L.alpha_composite(sombra(mascara(Fr), 10, 90, (90, 70, 30)), (0, int(-8 * K)))
    L.alpha_composite(Fr)
    pulgar(L, ew - 20, 20, 176, 82, 34)
    L = L.rotate(5, resample=Image.BICUBIC, center=(C * K, C * K))
    cx, cy = 520, 620
    pegar(img, L, cx, cy)
    d = ImageDraw.Draw(img)
    d.text(k(110, 1130), "¿Tenés dudas", font=f("SemiBold", 62), fill=BLANCO, anchor="ls")
    d.text(k(110, 1200), "sobre tu seguro?", font=f("SemiBold", 62), fill=BLANCO, anchor="ls")
    d.line(k(86, 1240, 98, 1252, 86, 1264), fill=AMARILLO, width=int(4 * K), joint="curve")
    d.text(k(118, 1266), "Estamos para asesorarte.", font=f("Regular", 36), fill=BLANCO, anchor="ls")
    salvar(img, f"{salida}/frami_navidad_noel_2.png")


def pegar(img, L, cx, cy):
    ox, oy = int((C - cx) * K), int((C - cy) * K)
    img.alpha_composite(L.crop((ox, oy, ox + W * K, oy + H * K)))


def salvar(img, ruta):
    out = img.convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(out, np.float32) + np.random.default_rng(3).normal(0, 1.1, (H, W, 1))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(ruta)


def main():
    fuentes, salida = sys.argv[1:3]
    f = F(fuentes)
    placa1(f, salida)
    placa2(f, salida)


if __name__ == "__main__":
    main()
