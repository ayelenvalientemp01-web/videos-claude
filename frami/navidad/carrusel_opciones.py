"""Carrusel navideño de FRAMI: dos opciones nuevas (2 placas 1080x1350 cada una).

Opción A, "El sobre": un sobre rojo abierto lleno de stickers navideños (dibujados acá, sin
personajes con derechos) y la carta asomando. Placa 2: la carta abierta con los deseos y un
sello "¡CONCEDIDO! · FRAMI".
Opción B, "El chat": una conversación de WhatsApp con Papá Noel. Placa 2: Papá Noel pasa el
contacto de FRAMI.

Uso: python3 carrusel_opciones.py <dir_fuentes> <dir_salida>
(dir_fuentes: Poppins-*.ttf, Fraunces-Black.ttf, Fraunces-BlackItalic.ttf)
"""
import math
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
K = 2
AZUL = (10, 12, 82)
AZUL_2 = (30, 40, 140)
ROJO = (226, 12, 52)
ROJO_OSC = (150, 0, 32)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)
CREMA = (250, 243, 228)
CELESTE = (176, 190, 240)
VERDE = (36, 150, 84)
RNG = np.random.default_rng(7)


class F:
    ARCH = {"Fr": "Fraunces-Black.ttf", "FrI": "Fraunces-BlackItalic.ttf"}

    def __init__(self, d):
        self.d, self.c = d, {}

    def __call__(self, nombre, tam):
        key = (nombre, int(tam * K))
        if key not in self.c:
            arch = self.ARCH.get(nombre, f"Poppins-{nombre}.ttf")
            self.c[key] = ImageFont.truetype(f"{self.d}/{arch}", int(tam * K))
        return self.c[key]


def k(*v):
    return [x * K for x in v]


def capa():
    return Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))


def envolver(texto, fn, ancho):
    lineas, act = [], ""
    for p in texto.split():
        prueba = (act + " " + p).strip()
        if fn.getlength(prueba) / K <= ancho:
            act = prueba
        else:
            lineas.append(act)
            act = p
    return lineas + [act]


# ------------------------------------------------------------------ fondos
def fondo_bokeh(c_arriba, c_abajo, luces, n=34, alfa=1.0, semilla=1):
    rng = np.random.default_rng(semilla)
    t = np.linspace(0, 1, H * K, dtype=np.float32)[:, None, None]
    base = np.array(c_arriba, np.float32) * (1 - t) + np.array(c_abajo, np.float32) * t
    base = np.broadcast_to(base, (H * K, W * K, 3)).copy()
    img = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
    for capa_n, (rmin, rmax, blur) in enumerate(((50, 110, 26), (14, 34, 6))):
        L = capa()
        d = ImageDraw.Draw(L)
        for _ in range(n if capa_n == 0 else int(n * 0.8)):
            # más luces en el borde superior y en los costados, el centro queda limpio
            x = rng.uniform(-60, W + 60)
            y = rng.uniform(-60, H * 0.55) if rng.random() < 0.7 else rng.uniform(0, H)
            if abs(x - W / 2) < 300 and 300 < y < 1100:
                x = x + (380 if x > W / 2 else -380)
            r = rng.uniform(rmin, rmax)
            col = luces[rng.integers(len(luces))]
            a = int(rng.uniform(40, 120) * alfa)
            d.ellipse(k(x - r, y - r, x + r, y + r), fill=col + (a,))
        img.alpha_composite(L.filter(ImageFilter.GaussianBlur(blur * K)))
    # viñeta
    yy, xx = np.mgrid[0:H * K, 0:W * K].astype(np.float32)
    v = ((xx / (W * K) - 0.5) ** 2 + (yy / (H * K) - 0.5) ** 2) * 1.6
    a = np.clip(v, 0, 0.6)
    viñ = Image.fromarray((a * 255).astype(np.uint8))
    sombra = Image.new("RGBA", img.size, (0, 0, 10, 0))
    sombra.putalpha(viñ)
    img.alpha_composite(sombra)
    return img


def ruido(im, fuerza=6, semilla=0):
    rng = np.random.default_rng(semilla)
    a = np.asarray(im).astype(np.float32)
    n = rng.normal(0, fuerza, a.shape[:2])[..., None]
    a[..., :3] = np.clip(a[..., :3] + n, 0, 255)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def sombra_de(alfa, blur, opac, color=(0, 0, 15)):
    s = Image.new("RGBA", alfa.size, color + (0,))
    s.putalpha(alfa.filter(ImageFilter.GaussianBlur(blur * K)).point(lambda v: v * opac // 255))
    return s


def salvar(img, ruta):
    out = img.convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(out, np.float32) + np.random.default_rng(3).normal(0, 1.2, (H, W, 1))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(ruta)


# ------------------------------------------------------------------ stickers
def st_gorro(d, u):
    d.polygon([(14 * u, 74 * u), (30 * u, 40 * u), (52 * u, 18 * u), (74 * u, 14 * u),
               (90 * u, 26 * u), (82 * u, 40 * u), (78 * u, 74 * u)], fill=ROJO)
    d.polygon([(52 * u, 18 * u), (74 * u, 14 * u), (90 * u, 26 * u), (82 * u, 40 * u),
               (70 * u, 30 * u)], fill=(190, 0, 40))
    d.rounded_rectangle((8 * u, 66 * u, 88 * u, 90 * u), radius=11 * u, fill=BLANCO)
    d.ellipse((78 * u, 20 * u, 98 * u, 40 * u), fill=BLANCO)


def st_baston(d, u):
    m = Image.new("L", d._image.size, 0)
    dm = ImageDraw.Draw(m)
    dm.arc((24 * u, 10 * u, 64 * u, 50 * u), 180, 360, fill=255, width=int(13 * u))
    dm.line((57.5 * u, 30 * u, 57.5 * u, 94 * u), fill=255, width=int(13 * u))
    dm.line((30.5 * u, 30 * u, 30.5 * u, 40 * u), fill=255, width=int(13 * u))
    rayas = Image.new("L", m.size, 0)
    dr = ImageDraw.Draw(rayas)
    for i in range(-10, 20):
        x = i * 13 * u
        dr.polygon([(x, 0), (x + 6 * u, 0), (x + 6 * u - 100 * u, 100 * u), (x - 100 * u, 100 * u)],
                   fill=255)
    lienzo = d._image
    gris = m.filter(ImageFilter.MaxFilter(3))
    lienzo.paste((222, 222, 230, 255), (0, 0), gris)
    lienzo.paste((255, 255, 255, 255), (0, 0), m.filter(ImageFilter.MinFilter(3)))
    lienzo.paste(ROJO + (255,), (0, 0), ImageChops.multiply(m.filter(ImageFilter.MinFilter(3)), rayas))


def estrella_pts(cx, cy, R, r, rot=-90):
    pts = []
    for i in range(10):
        a = math.radians(rot + i * 36)
        rr = R if i % 2 == 0 else r
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def st_estrellas(d, u):
    d.polygon(estrella_pts(42 * u, 50 * u, 38 * u, 16 * u), fill=AMARILLO)
    d.polygon(estrella_pts(70 * u, 66 * u, 24 * u, 10 * u, rot=-70), fill=ROJO)


def st_arbol(d, u):
    d.rectangle((44 * u, 80 * u, 56 * u, 94 * u), fill=(120, 70, 30))
    verde = (30, 130, 70)
    for y0, y1, a in ((50, 84, 40), (34, 64, 32), (16, 44, 23)):
        d.polygon([(50 * u, y0 * u - 8 * u), (50 * u - a * u, y1 * u), (50 * u + a * u, y1 * u)],
                  fill=verde)
    for x, y, c in ((38, 74, ROJO), (60, 68, AMARILLO), (46, 54, AMARILLO), (58, 44, ROJO)):
        d.ellipse(((x - 3.6) * u, (y - 3.6) * u, (x + 3.6) * u, (y + 3.6) * u), fill=c)
    d.polygon(estrella_pts(50 * u, 10 * u, 11 * u, 4.6 * u), fill=AMARILLO)


def st_esfera(d, u):
    d.line((50 * u, 4 * u, 50 * u, 18 * u), fill=(200, 160, 40), width=int(3 * u))
    d.rounded_rectangle((40 * u, 14 * u, 60 * u, 26 * u), radius=3 * u, fill=(214, 166, 50))
    d.ellipse((14 * u, 22 * u, 86 * u, 94 * u), fill=ROJO)
    d.ellipse((24 * u, 32 * u, 46 * u, 52 * u), fill=(255, 120, 140))
    d.line((16 * u, 62 * u, 84 * u, 62 * u), fill=AMARILLO, width=int(5 * u))


def st_campana(d, u):
    d.pieslice((22 * u, 14 * u, 78 * u, 70 * u), 180, 360, fill=AMARILLO)
    d.polygon([(22 * u, 42 * u), (78 * u, 42 * u), (88 * u, 80 * u), (12 * u, 80 * u)], fill=AMARILLO)
    d.rounded_rectangle((8 * u, 76 * u, 92 * u, 84 * u), radius=4 * u, fill=(220, 160, 0))
    d.ellipse((42 * u, 80 * u, 58 * u, 96 * u), fill=(200, 140, 0))
    d.ellipse((44 * u, 6 * u, 56 * u, 18 * u), outline=(220, 160, 0), width=int(3 * u))
    d.polygon([(52 * u, 6 * u), (80 * u, 0 * u), (74 * u, 14 * u)], fill=ROJO)
    d.polygon([(48 * u, 6 * u), (20 * u, 0 * u), (26 * u, 14 * u)], fill=ROJO)


def st_regalo(d, u):
    d.rectangle((16 * u, 40 * u, 84 * u, 92 * u), fill=VERDE)
    d.rectangle((10 * u, 30 * u, 90 * u, 44 * u), fill=(46, 170, 100))
    d.rectangle((44 * u, 30 * u, 56 * u, 92 * u), fill=ROJO)
    d.ellipse((24 * u, 10 * u, 50 * u, 32 * u), outline=ROJO, width=int(7 * u))
    d.ellipse((50 * u, 10 * u, 76 * u, 32 * u), outline=ROJO, width=int(7 * u))


def sticker(img, dibujo, cx, cy, tam, ang):
    S = int(tam * K * 1.3)
    u = tam * K / 100
    lienzo = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    lienzo_dib = Image.new("RGBA", (int(100 * u), int(100 * u)), (0, 0, 0, 0))
    dd = ImageDraw.Draw(lienzo_dib)
    dibujo(dd, u)
    off = (S - lienzo_dib.width) // 2
    lienzo.alpha_composite(lienzo_dib, (off, off))
    a = lienzo.split()[3]
    borde = a.filter(ImageFilter.GaussianBlur(5 * K)).point(lambda v: 255 if v > 8 else 0)
    borde = borde.filter(ImageFilter.GaussianBlur(1.2 * K))
    st = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    st.putalpha(borde)
    st.alpha_composite(lienzo)
    st = st.rotate(ang, resample=Image.BICUBIC, expand=True)
    x, y = int(cx * K - st.width / 2), int(cy * K - st.height / 2)
    sh = Image.new("RGBA", st.size, (40, 0, 10, 0))
    sh.putalpha(st.split()[3].filter(ImageFilter.GaussianBlur(5 * K)).point(lambda v: v * 110 // 255))
    img.alpha_composite(sh, (x + int(3 * K), y + int(7 * K)))
    img.alpha_composite(st, (x, y))


def flecha(d, f, x, y, color=CELESTE, texto="Deslizá"):
    d.text(k(x, y), texto, font=f("Medium", 30), fill=color, anchor="rm")
    cx, r = x + 50, 28
    d.ellipse(k(cx - r, y - r, cx + r, y + r), outline=color, width=int(2 * K))
    d.line(k(cx - 11, y, cx + 10, y), fill=color, width=int(3 * K))
    d.line(k(cx + 2, y - 8, cx + 11, y, cx + 2, y + 8), fill=color, width=int(3 * K), joint="curve")


def boton_wpp(d, f, x, y, fondo=AMARILLO, tinta=AZUL, centrado=False):
    fn = f("Bold", 34)
    t = "3764 886646"
    bw, bh = fn.getlength(t) / K + 118, 84
    if centrado:
        x = (W - bw) / 2
    d.rounded_rectangle(k(x, y, x + bw, y + bh), radius=bh / 2 * K, fill=fondo)
    cx, cy, r = x + 44, y + bh / 2, 20
    d.ellipse(k(cx - r, cy - r, cx + r, cy + r), fill=tinta)
    d.arc(k(cx - 10, cy - 10, cx + 10, cy + 10), 100, 260, fill=fondo, width=int(4 * K))
    d.text(k(x + 80, cy + 1), t, font=fn, fill=tinta, anchor="lm")


def etiqueta_c(d, f, cy, t, color=AMARILLO):
    fn = f("SemiBold", 26)
    ancho = sum(fn.getlength(c) / K + 3.5 for c in t)
    x = (W - ancho) / 2
    d.line(k(x - 64, cy, x - 20, cy), fill=color, width=int(3 * K))
    d.line(k(x + ancho + 16, cy, x + ancho + 60, cy), fill=color, width=int(3 * K))
    for c in t:
        d.text(k(x, cy), c, font=fn, fill=color, anchor="lm")
        x += fn.getlength(c) / K + 3.5


# ================================================================ OPCIÓN A
LUCES_A = [(255, 190, 90), (255, 150, 60), (230, 40, 60), (255, 220, 150), (60, 160, 90)]


def sobre(img, f, x0, y0, x1, y1):
    """Sobre rojo abierto con la carta asomando."""
    cx, h = (x0 + x1) / 2, y1 - y0
    L = capa()
    d = ImageDraw.Draw(L)
    # interior y solapa abierta
    d.rounded_rectangle(k(x0, y0, x1, y1), radius=16 * K, fill=(176, 0, 34))
    d.polygon(k(x0, y0 + 4, cx, y0 - 300, x1, y0 + 4), fill=(196, 6, 42))
    d.polygon(k(x0 + 40, y0 + 4, cx, y0 - 255, x1 - 40, y0 + 4), fill=(165, 0, 30))
    L = ruido(L, 7, 1)
    m = Image.new("L", L.size, 0)
    ImageDraw.Draw(m).rounded_rectangle(k(x0, y0, x1, y1), radius=16 * K, fill=255)
    ImageDraw.Draw(m).polygon(k(x0, y0 + 4, cx, y0 - 300, x1, y0 + 4), fill=255)
    img.alpha_composite(sombra_de(m, 34, 150), (0, int(30 * K)))
    img.alpha_composite(L)
    # carta
    px0, px1, py0 = x0 + 70, x1 - 70, y0 - 230
    C = capa()
    dc = ImageDraw.Draw(C)
    dc.rectangle(k(px0, py0, px1, y0 + 330), fill=CREMA + (255,))
    C = ruido(C, 3.5, 2)
    mc = Image.new("L", C.size, 0)
    ImageDraw.Draw(mc).rectangle(k(px0, py0, px1, y0 + 330), fill=255)
    img.alpha_composite(sombra_de(mc, 10, 90), (0, int(-4 * K)))
    img.alpha_composite(C)
    d = ImageDraw.Draw(img)
    d.text(k(cx, py0 + 108), "Querido", font=f("Fr", 92), fill=ROJO, anchor="ms")
    d.text(k(cx, py0 + 208), "Papá Noel:", font=f("Fr", 92), fill=ROJO, anchor="ms")
    # frente del sobre (bolsillo): laterales + solapa inferior
    v = y0 + h * 0.50
    Fr = capa()
    df = ImageDraw.Draw(Fr)
    df.polygon(k(x0, y0, cx - 10, v + 10, cx + 10, v + 10, x1, y0, x1, y1, x0, y1), fill=(214, 8, 46))
    df.polygon(k(x0, y0, cx - 6, v + 14, x0, y1), fill=(222, 14, 52))
    df.polygon(k(x1, y0, cx + 6, v + 14, x1, y1), fill=(222, 14, 52))
    Fr = ruido(Fr, 7, 3)
    mf = Image.new("L", Fr.size, 0)
    ImageDraw.Draw(mf).polygon(k(x0, y0, cx - 10, v + 10, cx + 10, v + 10, x1, y0, x1, y1, x0, y1),
                               fill=255)
    rec = Image.new("L", Fr.size, 0)
    ImageDraw.Draw(rec).rounded_rectangle(k(x0, y0 - 40, x1, y1), radius=16 * K, fill=255)
    mf = ImageChops.multiply(mf, rec)
    Fr.putalpha(ImageChops.multiply(Fr.split()[3], mf))
    img.alpha_composite(sombra_de(mf, 12, 120), (0, int(-6 * K)))
    img.alpha_composite(Fr)
    # solapa inferior (triángulo un poco más claro con sombra hacia arriba)
    sol = Image.new("L", img.size, 0)
    ImageDraw.Draw(sol).polygon(k(x0 + 2, y1, cx, y0 + h * 0.36, x1 - 2, y1), fill=255)
    sol = ImageChops.multiply(sol, rec)
    img.alpha_composite(sombra_de(sol, 10, 110), (0, int(-8 * K)))
    S = Image.new("RGBA", img.size, (232, 22, 60, 0))
    S.putalpha(sol)
    img.alpha_composite(ruido(S, 7, 4))


def opcion_a1(f, salida):
    img = fondo_bokeh((24, 20, 70), (8, 6, 40), LUCES_A, semilla=11)
    d = ImageDraw.Draw(img)
    etiqueta_c(d, f, 120, "MI CARTA DE NAVIDAD")
    x0, x1, y0, y1 = 120, 960, 600, 1060
    sobre(img, f, x0, y0, x1, y1)
    for dib, cx, cy, tam, ang in ((st_gorro, 205, 700, 122, 14), (st_baston, 320, 760, 96, -18),
                                  (st_arbol, 850, 690, 112, -10), (st_estrellas, 868, 850, 104, 12),
                                  (st_esfera, 270, 935, 104, 8), (st_campana, 640, 815, 88, -14),
                                  (st_regalo, 480, 960, 104, 6), (st_gorro, 720, 975, 92, -16)):
        sticker(img, dib, cx, cy, tam, ang)
    d = ImageDraw.Draw(img)
    d.text(k(W / 2, 1172), "Este año le escribí a Papá Noel", font=f("Medium", 36),
           fill=(236, 226, 210), anchor="ms")
    tw = f("Medium", 30).getlength("Deslizá para leerla") / K
    flecha(d, f, (W - tw - 78) / 2 + tw, 1250, color=(236, 226, 210), texto="Deslizá para leerla")
    salvar(img, f"{salida}/frami_navidad_A_sobre_1.png")


def sello(img, f, cx, cy, ang):
    S = 560 * K
    L = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    w, h = 400 * K, 190 * K
    x, y = (S - w) / 2, (S - h) / 2
    col = (214, 10, 50, 255)
    d.rounded_rectangle((x, y, x + w, y + h), radius=22 * K, outline=col, width=int(7 * K))
    d.rounded_rectangle((x + 14 * K, y + 14 * K, x + w - 14 * K, y + h - 14 * K), radius=14 * K,
                        outline=col, width=int(2.5 * K))
    d.text((S / 2, y + 54 * K), "DESEO", font=f("Bold", 26), fill=col, anchor="mm")
    d.text((S / 2, y + 104 * K), "¡CONCEDIDO!", font=f("ExtraBold", 48), fill=col, anchor="mm")
    d.text((S / 2, y + 150 * K), "FRAMI · NAVIDAD 2026", font=f("SemiBold", 22), fill=col, anchor="mm")
    # textura de tinta gastada
    rng = np.random.default_rng(5)
    n = rng.random((S // 6, S // 6)).astype(np.float32)
    n = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((S, S), Image.BICUBIC),
                   np.float32) / 255
    fino = rng.random((S, S)).astype(np.float32)
    keep = ((n > 0.22) & (fino > 0.12)).astype(np.float32) * 0.9
    a = np.asarray(L.split()[3], np.float32) * keep
    L.putalpha(Image.fromarray(a.astype(np.uint8)))
    L = L.rotate(ang, resample=Image.BICUBIC)
    img.alpha_composite(L, (int(cx * K - S / 2), int(cy * K - S / 2)))


def opcion_a2(f, salida):
    img = fondo_bokeh((24, 20, 70), (8, 6, 40), LUCES_A, semilla=12)
    px0, py0, px1, py1 = 100, 110, 980, 1010
    C = capa()
    ImageDraw.Draw(C).rectangle(k(px0, py0, px1, py1), fill=CREMA + (255,))
    C = ruido(C, 3.5, 6)
    m = Image.new("L", C.size, 0)
    ImageDraw.Draw(m).rectangle(k(px0, py0, px1, py1), fill=255)
    C = C.rotate(-1.2, resample=Image.BICUBIC, center=(W * K / 2, H * K / 2))
    m = m.rotate(-1.2, resample=Image.BICUBIC, center=(W * K / 2, H * K / 2))
    img.alpha_composite(sombra_de(m, 30, 170), (0, int(22 * K)))
    img.alpha_composite(C)
    d = ImageDraw.Draw(img)
    x = px0 + 80
    d.text(k(x, py0 + 160), "Querido", font=f("Fr", 96), fill=ROJO, anchor="ls")
    d.text(k(x, py0 + 262), "Papá Noel:", font=f("Fr", 96), fill=ROJO, anchor="ls")
    d.text(k(x, py0 + 344), "Este año no te pido mucho. Solo esto:", font=f("Medium", 34),
           fill=(70, 70, 110), anchor="ls")
    y = py0 + 410
    fn = f("SemiBold", 36)
    for t in ("Que mi familia esté protegida.", "Viajar tranquilo en las fiestas.",
              "Que ningún imprevisto me arruine el año."):
        lineas = envolver(t, fn, px1 - x - 160)
        alto = 54 * len(lineas)
        cy = y + 30 + (alto - 54) / 2
        d.rounded_rectangle(k(x, cy - 22, x + 44, cy + 22), radius=10 * K, outline=AZUL,
                            width=int(3.5 * K))
        d.line(k(x + 9, cy + 1, x + 19, cy + 11, x + 38, cy - 16), fill=ROJO, width=int(6 * K),
               joint="curve")
        for i, l in enumerate(lineas):
            d.text(k(x + 74, y + 30 + i * 54), l, font=fn, fill=AZUL, anchor="lm")
        y += alto + 34
        d.line(k(x, y - 18, px1 - 80, y - 18), fill=(226, 214, 192), width=int(2 * K))
    sello(img, f, 690, 890, 11)
    sticker(img, st_gorro, px0 + 10, py0 + 18, 112, 18)
    sticker(img, st_estrellas, px1 - 40, py0 + 60, 96, -10)
    d = ImageDraw.Draw(img)
    d.text(k(W / 2, 1110), "¿Tenés dudas sobre tu seguro? Escribinos", font=f("SemiBold", 36),
           fill=BLANCO, anchor="ms")
    boton_wpp(d, f, 0, 1150, centrado=True)
    salvar(img, f"{salida}/frami_navidad_A_sobre_2.png")


# ================================================================ OPCIÓN B
LUCES_B = [(255, 220, 150), (255, 190, 90), (255, 255, 255), (255, 120, 120)]
PANEL = (80, 150, 1000, 1170)


def avatar_noel(img, cx, cy, r):
    L = Image.new("RGBA", (int(2 * r * K), int(2 * r * K)), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    u = 2 * r * K / 100
    d.ellipse((0, 0, 100 * u, 100 * u), fill=(255, 232, 180))
    d.ellipse((24 * u, 30 * u, 76 * u, 78 * u), fill=(250, 200, 170))          # cara
    d.ellipse((14 * u, 52 * u, 86 * u, 112 * u), fill=BLANCO)                 # barba
    d.ellipse((32 * u, 54 * u, 68 * u, 68 * u), fill=BLANCO)                   # bigote
    d.ellipse((44 * u, 48 * u, 56 * u, 60 * u), fill=(240, 150, 140))         # nariz
    for ex in (38, 62):
        d.ellipse(((ex - 3.5) * u, 40 * u, (ex + 3.5) * u, 47 * u), fill=(40, 30, 40))
    d.polygon([(18 * u, 34 * u), (40 * u, 4 * u), (70 * u, 2 * u), (86 * u, 34 * u)], fill=ROJO)
    d.rounded_rectangle((14 * u, 26 * u, 86 * u, 40 * u), radius=7 * u, fill=BLANCO)
    m = Image.new("L", L.size, 0)
    ImageDraw.Draw(m).ellipse((0, 0, 100 * u, 100 * u), fill=255)
    L.putalpha(ImageChops.multiply(L.split()[3], m))
    img.alpha_composite(L, (int((cx - r) * K), int((cy - r) * K)))


def panel_chat(img, f):
    x0, y0, x1, y1 = PANEL
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle(k(x0, y0, x1, y1), radius=48 * K, fill=255)
    img.alpha_composite(sombra_de(m, 40, 110, (60, 0, 10)), (0, int(24 * K)))
    L = capa()
    d = ImageDraw.Draw(L)
    d.rounded_rectangle(k(x0, y0, x1, y1), radius=48 * K, fill=(255, 255, 255, 34),
                        outline=(255, 255, 255, 90), width=int(2 * K))
    d.rounded_rectangle(k(x0, y0, x1, y0 + 150), radius=48 * K, fill=(120, 0, 24, 70))
    d.rectangle(k(x0 + 1, y0 + 100, x1 - 1, y0 + 150), fill=(0, 0, 0, 0))
    img.alpha_composite(L)
    d = ImageDraw.Draw(img)
    d.line(k(x0, y0 + 150, x1, y0 + 150), fill=(255, 255, 255, 110), width=int(2 * K))
    avatar_noel(img, x0 + 92, y0 + 76, 46)
    d = ImageDraw.Draw(img)
    d.text(k(x0 + 160, y0 + 72), "Papá Noel", font=f("Bold", 42), fill=BLANCO, anchor="ls")
    d.ellipse(k(x0 + 162, y0 + 92, x0 + 178, y0 + 108), fill=(60, 220, 110))
    d.text(k(x0 + 188, y0 + 100), "en línea · Polo Norte", font=f("Regular", 26),
           fill=(255, 225, 225), anchor="lm")
    # ícono "llamada" / menú decorativo
    for i in range(3):
        d.ellipse(k(x1 - 62, y0 + 58 + i * 16, x1 - 54, y0 + 66 + i * 16), fill=BLANCO)


def burbuja(img, f, y, texto, de_noel, hora="21:3" + "0", ancho_max=600):
    fn = f("Medium", 34)
    lineas = envolver(texto, fn, ancho_max)
    tw = max(fn.getlength(l) / K for l in lineas)
    pad_x, pad_y, lh = 32, 22, 48
    bw = max(tw, 0) + 2 * pad_x + (0 if de_noel else 70)
    bw = max(bw, 180)
    bh = lh * len(lineas) + 2 * pad_y + 8
    x0p, _, x1p, _ = PANEL
    if de_noel:
        bx = x0p + 40
        fondo, tinta = AZUL, BLANCO
    else:
        bx = x1p - 40 - bw
        fondo, tinta = BLANCO, AZUL
    m = Image.new("L", img.size, 0)
    dm = ImageDraw.Draw(m)
    dm.rounded_rectangle(k(bx, y, bx + bw, y + bh), radius=30 * K, fill=255)
    if de_noel:
        dm.polygon(k(bx + 4, y + bh - 34, bx - 16, y + bh + 2, bx + 40, y + bh - 2), fill=255)
    else:
        dm.polygon(k(bx + bw - 4, y + bh - 34, bx + bw + 16, y + bh + 2, bx + bw - 40, y + bh - 2),
                   fill=255)
    img.alpha_composite(sombra_de(m, 10, 70, (60, 0, 10)), (0, int(6 * K)))
    B = Image.new("RGBA", img.size, fondo + (0,))
    B.putalpha(m)
    img.alpha_composite(B)
    d = ImageDraw.Draw(img)
    for i, l in enumerate(lineas):
        d.text(k(bx + pad_x, y + pad_y + lh / 2 + i * lh + 2), l, font=fn, fill=tinta, anchor="lm")
    # hora y tildes
    fh = f("Regular", 20)
    col_h = (170, 180, 230) if de_noel else (130, 136, 170)
    hx = bx + bw - 22
    if not de_noel:
        for dx in (0, 11):
            d.line(k(hx - 26 + dx, y + bh - 22, hx - 20 + dx, y + bh - 16, hx - 9 + dx, y + bh - 30),
                   fill=(40, 150, 255), width=int(2.5 * K), joint="curve")
        hx -= 44
    d.text(k(hx, y + bh - 20), hora, font=fh, fill=col_h, anchor="rm")
    return y + bh


def escribiendo(img, y):
    x0p = PANEL[0]
    bx, bw, bh = x0p + 40, 132, 72
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(k(bx, y, bx + bw, y + bh), radius=30 * K, fill=AZUL)
    for i, a in enumerate((255, 190, 120)):
        cx = bx + 38 + i * 28
        d.ellipse(k(cx - 8, y + bh / 2 - 8, cx + 8, y + bh / 2 + 8), fill=(255, 255, 255, a))
    return y + bh


def caja_texto(img, f):
    x0, _, x1, y1 = PANEL
    d = ImageDraw.Draw(img)
    L = capa()
    ImageDraw.Draw(L).rounded_rectangle(k(x0 + 30, y1 - 104, x1 - 120, y1 - 30), radius=37 * K,
                                        fill=(255, 255, 255, 235))
    img.alpha_composite(L)
    d = ImageDraw.Draw(img)
    d.text(k(x0 + 70, y1 - 67), "Escribí un mensaje...", font=f("Regular", 28), fill=(150, 150, 170),
           anchor="lm")
    cx, cy, r = x1 - 70, y1 - 67, 37
    d.ellipse(k(cx - r, cy - r, cx + r, cy + r), fill=AMARILLO)
    d.polygon(k(cx - 14, cy - 15, cx + 17, cy, cx - 14, cy + 15, cx - 8, cy), fill=AZUL)


def fondo_b(semilla):
    img = fondo_bokeh((238, 24, 60), (150, 0, 34), LUCES_B, n=26, alfa=0.7, semilla=semilla)
    # dos formas curvas suaves de fondo
    L = capa()
    d = ImageDraw.Draw(L)
    d.ellipse(k(-420, 760, 560, 1760), fill=(255, 255, 255, 16))
    d.ellipse(k(620, -380, 1500, 480), fill=(255, 255, 255, 14))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(4 * K)))
    return img


def opcion_b1(f, salida):
    img = fondo_b(21)
    panel_chat(img, f)
    L = capa()
    ImageDraw.Draw(L).rounded_rectangle(k(W / 2 - 60, 336, W / 2 + 60, 372), radius=18 * K,
                                        fill=(120, 0, 24, 110))
    img.alpha_composite(L)
    d = ImageDraw.Draw(img)
    d.text(k(W / 2, 355), "HOY", font=f("SemiBold", 20), fill=BLANCO, anchor="mm")
    y = 400
    y = burbuja(img, f, y, "¡Hola, Papá Noel!", False, "21:30") + 16
    y = burbuja(img, f, y, "Este año no te pido juguetes...", False, "21:30") + 16
    y = burbuja(img, f, y, "Quiero que mi familia esté protegida y viajar tranquilo en las fiestas.",
                False, "21:31", ancho_max=520) + 34
    y = burbuja(img, f, y, "Jo, jo, jo... ¡qué lindo pedido!", True, "21:32") + 16
    escribiendo(img, y)
    caja_texto(img, f)
    d = ImageDraw.Draw(img)
    salvar(img, f"{salida}/frami_navidad_B_chat_1.png")


FOTO_PERFIL = "entrega/frami_navidad_B_gorro.png"


def foto_perfil(img, cx, cy, r):
    """Foto de perfil navideña de FRAMI recortada en círculo, con aro blanco."""
    lado = int(2 * r * K)
    foto = Image.open(FOTO_PERFIL).convert("RGBA").crop((90, 110, 990, 1010))
    foto = foto.resize((lado, lado), Image.LANCZOS)
    m = Image.new("L", (lado * 4, lado * 4), 0)
    ImageDraw.Draw(m).ellipse((0, 0, lado * 4 - 1, lado * 4 - 1), fill=255)
    foto.putalpha(m.resize((lado, lado), Image.LANCZOS))
    d = ImageDraw.Draw(img)
    d.ellipse(k(cx - r - 4, cy - r - 4, cx + r + 4, cy + r + 4), fill=BLANCO)
    img.alpha_composite(foto, (int((cx - r) * K), int((cy - r) * K)))


def tarjeta_contacto(img, f, y):
    x0p = PANEL[0]
    bx, bw, bh = x0p + 40, 600, 250
    m = Image.new("L", img.size, 0)
    ImageDraw.Draw(m).rounded_rectangle(k(bx, y, bx + bw, y + bh), radius=30 * K, fill=255)
    img.alpha_composite(sombra_de(m, 10, 70, (60, 0, 10)), (0, int(6 * K)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle(k(bx, y, bx + bw, y + bh), radius=30 * K, fill=AZUL)
    d.rounded_rectangle(k(bx + 16, y + 16, bx + bw - 16, y + 160), radius=22 * K, fill=(32, 36, 120))
    foto_perfil(img, bx + 86, y + 88, 52)
    d = ImageDraw.Draw(img)
    d.text(k(bx + 156, y + 72), "FRAMI Seguros", font=f("Bold", 36), fill=BLANCO, anchor="ls")
    d.text(k(bx + 156, y + 110), "Productores Asesores", font=f("Regular", 24), fill=CELESTE,
           anchor="ls")
    d.text(k(bx + 156, y + 140), "3764 886646", font=f("SemiBold", 26), fill=AMARILLO, anchor="ls")
    d.text(k(bx + bw / 2, y + 206), "Enviar mensaje", font=f("SemiBold", 30), fill=AMARILLO,
           anchor="mm")
    return y + bh


def opcion_b2(f, salida):
    img = fondo_b(22)
    panel_chat(img, f)
    y = 340
    y = burbuja(img, f, y, "Eso no entra en mi trineo...", True, "21:33") + 16
    y = burbuja(img, f, y, "Pero te paso el contacto de quienes sí te lo pueden cumplir:", True,
                "21:33", ancho_max=640) + 16
    y = tarjeta_contacto(img, f, y) + 34
    y = burbuja(img, f, y, "¡Gracias, Papá Noel!", False, "21:34") + 16
    caja_texto(img, f)
    d = ImageDraw.Draw(img)
    d.text(k(W / 2, 1238), "¿Tenés dudas sobre tu seguro?", font=f("Bold", 38), fill=BLANCO,
           anchor="ms")
    d.text(k(W / 2, 1290), "Escribinos al 3764 886646", font=f("Medium", 32), fill=(255, 230, 230),
           anchor="ms")
    salvar(img, f"{salida}/frami_navidad_B_chat_2.png")


def main():
    fuentes, salida = sys.argv[1:3]
    f = F(fuentes)
    opcion_a1(f, salida)
    opcion_a2(f, salida)
    opcion_b1(f, salida)
    opcion_b2(f, salida)


if __name__ == "__main__":
    main()
