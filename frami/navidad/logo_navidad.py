"""Edición navideña del logo de FRAMI para foto de perfil (1080x1080).

El logo original NO se redibuja: se usa la imagen original (recortada y mejorada con IA en
recursos/logo_frami_hd.png) y se le agregan capas encima, encajadas en su geometría:
  - el círculo amarillo pasa a ser una esfera navideña (brillo + capuchón dorado + hilo),
  - nieve fina sobre las dos aguas del techo,
  - (versión B) un gorro de Papá Noel pequeño sobre el vértice,
  - dos o tres destellos dorados.

Uso: python3 logo_navidad.py <logo_frami_hd.png> <dir_salida>
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROJO_HAT = (206, 24, 48)
ROJO_HAT_OSC = (140, 10, 30)
NIEVE = (255, 255, 255)
NIEVE_SOMBRA = (205, 216, 236)
ORO = (226, 178, 60)
ORO_CLARO = (255, 232, 160)
ORO_OSC = (150, 108, 20)
FONDO_C = (250, 251, 255)
FONDO_B = (232, 237, 248)

# geometría del logo HD (medida sobre logo_frami_hd.png, 2006 x 2498)
APEX = (993, 2)
CIRC = (1523, 535, 338)          # centro x, centro y, radio del círculo amarillo
PAD_T, PAD_S, PAD_B = 720, 300, 120


def mascara_casa(L):
    a = np.asarray(L).astype(np.int16)
    r, g, b, al = (a[..., i] for i in range(4))
    amar = (r > 180) & (g > 140) & (b < 150) & (r - b > 70)
    azul = (b > 55) & (b - r > 35)
    casa = (al > 128) & ~amar & ~azul
    return ndimage.binary_fill_holes(ndimage.binary_opening(casa, iterations=3))


def techo(casa):
    """y superior de la casa para cada x (np.nan donde no hay casa)."""
    t = np.full(casa.shape[1], np.nan)
    cols = casa.any(axis=0)
    t[cols] = np.argmax(casa[:, cols], axis=0)
    return t


# ----------------------------------------------------------------- nieve
def nieve(lienzo, casa, ox, oy):
    """Capa de nieve sobre las dos aguas: borde superior esponjoso, inferior con gotas."""
    W = casa.shape[1]
    t = techo(casa)
    rng = np.random.default_rng(4)
    xs = np.arange(W)
    valido = ~np.isnan(t) & (t < 870)                 # solo los faldones del techo
    x0, x1 = xs[valido].min(), xs[valido].max()
    largo = x1 - x0
    u = (xs - x0) / largo
    base = 58 + 18 * np.cos((u - 0.5) * math.pi) ** 2   # más gruesa cerca del vértice
    afinado = np.clip(np.minimum(u, 1 - u) / 0.07, 0, 1) ** 0.8
    gotas = np.zeros(W)
    for c in rng.uniform(0.08, 0.92, 9):              # gotas suaves (carámbanos redondeados)
        ancho = rng.uniform(26, 44)
        gotas += rng.uniform(18, 40) * np.exp(-((xs - (x0 + c * largo)) / ancho) ** 2)
    abajo = (base + gotas) * afinado
    esponja = 9 * np.abs(np.sin(xs / 37.0)) * afinado   # ondulación del borde de arriba
    sup, inf = [], []
    for x in range(int(x0), int(x1) + 1, 3):
        if np.isnan(t[x]):
            continue
        sup.append((x + ox, t[x] - 14 * afinado[x] - esponja[x] + oy))
        inf.append((x + ox, t[x] + abajo[x] + oy))
    poli = sup + inf[::-1]
    # sombra de la nieve sobre el rojo
    s = Image.new("L", lienzo.size, 0)
    ImageDraw.Draw(s).polygon([(x, y + 16) for x, y in poli], fill=120)
    s = s.filter(ImageFilter.GaussianBlur(14))
    sombra = Image.new("RGBA", lienzo.size, (90, 0, 15, 0))
    sombra.putalpha(s)
    lienzo.alpha_composite(sombra)
    # nieve con un degradé frío hacia abajo
    m = Image.new("L", lienzo.size, 0)
    ImageDraw.Draw(m).polygon(poli, fill=255)
    m = m.filter(ImageFilter.GaussianBlur(1.5))
    capa = Image.new("RGBA", lienzo.size, NIEVE + (255,))
    sombreado = Image.new("L", lienzo.size, 0)
    ImageDraw.Draw(sombreado).polygon([(x, y - 10) for x, y in inf] +
                                      [(x, y - 40) for x, y in inf[::-1]], fill=255)
    sombreado = sombreado.filter(ImageFilter.GaussianBlur(14))
    capa.paste(Image.new("RGBA", lienzo.size, NIEVE_SOMBRA + (255,)), (0, 0), sombreado)
    capa.putalpha(m)
    lienzo.alpha_composite(capa)


# ----------------------------------------------------------------- esfera
def esfera(lienzo, ox, oy, casa):
    cx, cy, r = CIRC
    cx, cy = cx + ox, cy + oy
    # brillo especular arriba a la derecha (solo sobre lo visible del círculo)
    b = Image.new("L", lienzo.size, 0)
    ImageDraw.Draw(b).ellipse([cx + r * 0.05, cy - r * 0.86, cx + r * 0.62, cy - r * 0.38], fill=150)
    b = b.filter(ImageFilter.GaussianBlur(26))
    circ = Image.new("L", lienzo.size, 0)
    ImageDraw.Draw(circ).ellipse([cx - r + 6, cy - r + 6, cx + r - 6, cy + r - 6], fill=255)
    casa_l = Image.new("L", lienzo.size, 0)
    casa_l.paste(Image.fromarray((casa * 255).astype(np.uint8)), (ox, oy))
    m = (np.asarray(b, np.float32) * np.asarray(circ, np.float32) / 255 *
         (1 - np.asarray(casa_l.filter(ImageFilter.MaxFilter(9)), np.float32) / 255))
    brillo = Image.new("RGBA", lienzo.size, (255, 255, 255, 0))
    brillo.putalpha(Image.fromarray(m.astype(np.uint8)))
    lienzo.alpha_composite(brillo)
    # hilo (hasta arriba, se desvanece), argolla y capuchón dorado
    d = ImageDraw.Draw(lienzo)
    capw, caph = r * 0.42, r * 0.24
    ty = cy - r - caph + 8
    hilo = Image.new("RGBA", lienzo.size, (0, 0, 0, 0))
    dh = ImageDraw.Draw(hilo)
    for y in range(0, int(ty - 40), 4):
        a = int(220 * np.clip(y / 260, 0, 1))
        dh.line([(cx, y), (cx, y + 4)], fill=ORO_OSC + (a,), width=7)
    lienzo.alpha_composite(hilo)
    d.ellipse([cx - 30, ty - 72, cx + 30, ty - 12], outline=ORO_OSC, width=12)
    cap = Image.new("RGBA", (int(capw), int(caph)), (0, 0, 0, 0))
    a = np.zeros((int(caph), int(capw), 4), np.uint8)
    xx = np.linspace(-1, 1, int(capw))[None, :]
    k = np.clip(1 - np.abs(xx + 0.25) * 1.1, 0, 1)
    col = np.array(ORO_OSC, np.float32) + (np.array(ORO_CLARO, np.float32) - np.array(ORO_OSC, np.float32)) * k[..., None]
    a[..., :3] = np.broadcast_to(col, (int(caph), int(capw), 3)).astype(np.uint8)
    a[..., 3] = 255
    cap = Image.fromarray(a, "RGBA")
    mm = Image.new("L", cap.size, 0)
    ImageDraw.Draw(mm).rounded_rectangle([0, 0, cap.width - 1, cap.height - 1], radius=14, fill=255)
    cap.putalpha(mm)
    dc = ImageDraw.Draw(cap)
    for i in range(1, 6):                          # estrías del capuchón
        x = cap.width * i / 6
        dc.line([(x, 6), (x, cap.height - 6)], fill=ORO_OSC + (140,), width=4)
    sh = Image.new("RGBA", lienzo.size, (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([cx - capw / 2, ty + 10, cx + capw / 2, ty + caph + 14],
                                         radius=14, fill=(120, 70, 0, 110))
    lienzo.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    lienzo.alpha_composite(cap, (int(cx - capw / 2), int(ty)))


# ----------------------------------------------------------------- gorro
def bezier(p0, c1, c2, p1, n=40):
    out = []
    for t in np.linspace(0, 1, n):
        x = (1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * c1[0] + 3 * (1 - t) * t ** 2 * c2[0] + t ** 3 * p1[0]
        y = (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * c1[1] + 3 * (1 - t) * t ** 2 * c2[1] + t ** 3 * p1[1]
        out.append((x, y))
    return out


def gorro(lienzo, ox, oy):
    """Gorro de Papá Noel apoyado sobre el vértice: cono con curvas suaves que se dobla
    hacia la izquierda, borde de piel y pompón."""
    s = 3
    w, h = 900, 700
    cuerpo = (bezier((240, 560), (250, 480), (270, 400), (300, 330)) +   # lado izquierdo
              bezier((300, 330), (250, 345), (180, 390), (130, 385)) +   # debajo de la cola
              bezier((130, 385), (200, 230), (370, 140), (480, 160)) +   # arriba de la cola
              bezier((480, 160), (610, 190), (680, 380), (700, 560)))    # lomo hacia la derecha
    m = Image.new("L", (w * s, h * s), 0)
    ImageDraw.Draw(m).polygon([(x * s, y * s) for x, y in cuerpo], fill=255)
    # rojo con volumen: más claro a la izquierda, más oscuro a la derecha
    xx = np.linspace(0, 1, w * s)[None, :, None]
    yy = np.linspace(0, 1, h * s)[:, None, None]
    k = np.clip((xx - 0.25) / 0.6, 0, 1) * 0.8 + yy * 0.2
    claro, osc = np.array((236, 52, 72), np.float32), np.array(ROJO_HAT_OSC, np.float32)
    col = claro * (1 - k) + osc * k
    g = Image.fromarray(np.broadcast_to(col, (h * s, w * s, 3)).astype(np.uint8)).convert("RGBA")
    g.putalpha(m)
    d = ImageDraw.Draw(g)
    # borde de piel con sombra suave
    d.rounded_rectangle([200 * s, 515 * s, 740 * s, 640 * s], radius=62 * s, fill=NIEVE_SOMBRA)
    d.rounded_rectangle([200 * s, 510 * s, 740 * s, 622 * s], radius=56 * s, fill=NIEVE)
    # pompón
    d.ellipse([62 * s, 324 * s, 202 * s, 464 * s], fill=NIEVE_SOMBRA)
    d.ellipse([62 * s, 318 * s, 196 * s, 452 * s], fill=NIEVE)
    g = g.resize((w, h), Image.LANCZOS).rotate(6, resample=Image.BICUBIC)
    sh = Image.new("RGBA", g.size, (60, 0, 10, 0))
    sh.putalpha(g.getchannel("A").filter(ImageFilter.GaussianBlur(16)).point(lambda v: v * 90 // 255))
    esc = 1.38
    g = g.resize((int(w * esc), int(h * esc)), Image.LANCZOS)
    sh = sh.resize(g.size, Image.LANCZOS)
    ax, ay = APEX[0] + ox, APEX[1] + oy
    # el borde de piel queda sobre el vértice (lo tapa apenas)
    pos = (int(ax - g.width * 0.54), int(ay - g.height * 0.69))
    lienzo.alpha_composite(sh, (pos[0] + 10, pos[1] + 18))
    lienzo.alpha_composite(g, pos)


# ----------------------------------------------------------------- destellos
def destello(d, x, y, r, color):
    p = [(x, y - r), (x + r * 0.18, y - r * 0.18), (x + r, y), (x + r * 0.18, y + r * 0.18),
         (x, y + r), (x - r * 0.18, y + r * 0.18), (x - r, y), (x - r * 0.18, y - r * 0.18)]
    d.polygon(p, fill=color)


# ----------------------------------------------------------------- composición
def fondo(N):
    yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)
    r = np.sqrt((xx - N / 2) ** 2 + (yy - N / 2) ** 2) / (N * 0.7)
    k = np.clip(r, 0, 1)[..., None]
    base = np.array(FONDO_C, np.float32) * (1 - k) + np.array(FONDO_B, np.float32) * k
    img = Image.fromarray(base.astype(np.uint8)).convert("RGBA")
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(12)
    for _ in range(46):                              # copitos muy tenues
        x, y = rng.uniform(0, N), rng.uniform(0, N)
        if math.hypot(x - N / 2, y - N / 2) < N * 0.36:
            continue
        rr = rng.uniform(3, 9)
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(190, 202, 230, int(rng.uniform(70, 150))))
    return img


def luces(lienzo, casa, ox, oy):
    """Guirnalda de luces cálidas sobre las dos aguas, debajo de la nieve: cable con curvas
    entre apoyos y lamparitas con halo."""
    t = techo(casa)
    xs = np.arange(casa.shape[1])
    valido = ~np.isnan(t) & (t < 870)
    x0, x1 = xs[valido].min() + 70, xs[valido].max() - 70
    apoyos = np.linspace(x0, x1, 11)
    def y_cable(x):
        return t[int(np.clip(x, 0, len(t) - 1))] + 118
    cable, bombitas = [], []
    for a, b in zip(apoyos[:-1], apoyos[1:]):
        for u in np.linspace(0, 1, 30):
            x = a + (b - a) * u
            y = y_cable(x) + 34 * math.sin(math.pi * u)     # comba
            cable.append((x + ox, y + oy))
        bombitas.append(((a + b) / 2, y_cable((a + b) / 2) + 34))
    bombitas += [(a, y_cable(a)) for a in apoyos[1:-1]]
    capa = Image.new("RGBA", lienzo.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    d.line(cable, fill=(60, 20, 30, 230), width=7, joint="curve")
    colores = [(255, 214, 80), (255, 244, 214), (120, 150, 255), (255, 214, 80), (255, 244, 214)]
    halo = Image.new("RGBA", lienzo.size, (0, 0, 0, 0))
    dh = ImageDraw.Draw(halo)
    for i, (x, y) in enumerate(sorted(bombitas)):
        c = colores[i % len(colores)]
        x, y = x + ox, y + oy
        dh.ellipse([x - 46, y - 30, x + 46, y + 62], fill=c + (150,))
        d.rounded_rectangle([x - 11, y - 6, x + 11, y + 12], radius=4, fill=(70, 60, 60))
        d.ellipse([x - 17, y + 6, x + 17, y + 52], fill=c)
        d.ellipse([x - 8, y + 14, x + 2, y + 30], fill=(255, 255, 255, 200))
    lienzo.alpha_composite(halo.filter(ImageFilter.GaussianBlur(18)))
    lienzo.alpha_composite(capa)


def armar(L, casa, con_gorro, salida):
    lienzo = Image.new("RGBA", (L.width + 2 * PAD_S, L.height + PAD_T + PAD_B), (0, 0, 0, 0))
    ox, oy = PAD_S, PAD_T
    sh = Image.new("RGBA", lienzo.size, (0, 0, 0, 0))
    sh.putalpha(Image.new("L", lienzo.size, 0))
    a = Image.new("L", lienzo.size, 0)
    a.paste(L.getchannel("A"), (ox, oy))
    sombra = Image.new("RGBA", lienzo.size, (20, 30, 80, 0))
    sombra.putalpha(a.filter(ImageFilter.GaussianBlur(40)).point(lambda v: v * 70 // 255))
    lienzo.alpha_composite(sombra, (0, 40))
    esfera_hilo = Image.new("RGBA", lienzo.size, (0, 0, 0, 0))
    lienzo.alpha_composite(L, (ox, oy))
    esfera(lienzo, ox, oy, casa)
    nieve(lienzo, casa, ox, oy)
    if con_gorro:
        luces(lienzo, casa, ox, oy)
        gorro(lienzo, ox, oy)
    d = ImageDraw.Draw(lienzo)
    destello(d, ox + 300, oy + 140, 70, ORO)
    destello(d, ox + 205, oy + 330, 34, ORO_CLARO)
    destello(d, ox + CIRC[0] + CIRC[2] + 110, oy + CIRC[1] - 40, 46, ORO)

    lienzo.crop(lienzo.getbbox()).save(salida.replace(".png", "_transparente.png"))
    N = 2160
    img = fondo(N)
    alto = int(N * 0.80)
    lg = lienzo.resize((round(lienzo.width * alto / lienzo.height), alto), Image.LANCZOS)
    img.alpha_composite(lg, (int(N / 2 - lg.width / 2 + N * 0.005), int(N / 2 - lg.height / 2 - N * 0.01)))
    img.convert("RGB").resize((1080, 1080), Image.LANCZOS).save(salida)


def main():
    logo_p, salida = sys.argv[1:3]
    L = Image.open(logo_p).convert("RGBA")
    casa = mascara_casa(L)
    armar(L, casa, False, f"{salida}/frami_navidad_A_esfera.png")
    armar(L, casa, True, f"{salida}/frami_navidad_B_gorro.png")


if __name__ == "__main__":
    main()
