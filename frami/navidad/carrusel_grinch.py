"""Carrusel navideño de FRAMI (2 placas 1080x1350) armado sobre la foto de referencia que pasó
la clienta (mano verde sosteniendo un sobre). No se dibuja ningún personaje: de la foto se
conservan la mano, el puño y la manga; el sobre se reemplaza por uno dibujado acá, en perspectiva,
con sus pliegues y sombras.

Placa 1: el dorso del sobre cerrado con solapas, estampilla FRAMI y el texto de la referencia.
Placa 2: la carta ya abierta (hoja con pliegue) saliendo del sobre, con el mensaje; en el frente
del sobre, el cierre y el WhatsApp.

Uso: python3 carrusel_grinch.py <dir_fuentes> <dir_salida>
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
AZUL = (12, 14, 92)
ROJO = (200, 16, 40)
REC = "../recursos"
FOTO = f"{REC}/grinch/mano_sobre.jpg"
LOGO = f"{REC}/logo_frami.png"

TL, TR, BR, BL = (168, 785), (745, 608), (875, 995), (290, 1180)   # esquinas del sobre en la foto
EW, EH = 1206, 826                                                  # plano del sobre (px)
PAD = 360                                                           # filas extra de fondo abajo


class F:
    ARCH = {"FrI": "Fraunces-BlackItalic.ttf", "Fr": "Fraunces-Black.ttf"}

    def __init__(self, d):
        self.d, self.c = d, {}

    def __call__(self, nombre, tam):
        key = (nombre, int(tam))
        if key not in self.c:
            self.c[key] = ImageFont.truetype(
                f"{self.d}/{self.ARCH.get(nombre, f'Poppins-{nombre}.ttf')}", int(tam))
        return self.c[key]


# ------------------------------------------------------------------ utilidades
def ajuste_fondo(a, sel_m, grado=2):
    h, w = a.shape[:2]
    p = 6
    ys, xs = np.mgrid[0:h:p, 0:w:p]
    sel = sel_m[::p, ::p]

    def base(X, Y):
        return np.stack([X ** i * Y ** j for i in range(grado + 1) for j in range(grado + 1 - i)], -1)

    A = base(xs[sel] / w, ys[sel] / h)
    Y, X = np.mgrid[0:h, 0:w]
    full = base(X / w, Y / h)
    out = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A, a[::p, ::p, c][sel].astype(np.float64), rcond=None)
        out[..., c] = full @ coef
    return out


def plumear(m, r):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), r)


def a_img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def mascara_mano(foto):
    hsv = cv2.cvtColor(foto, cv2.COLOR_RGB2HSV)
    Hh, S, V = [hsv[..., i].astype(int) for i in range(3)]
    m = ((Hh >= 24) & (Hh <= 85) & (S > 55) & (V > 35)).astype(np.uint8) * 255
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    return plumear(m / 255, 0.8)


def base_foto():
    """Foto sin el sobre (relleno con el fondo), sin la firma, y con filas de fondo extra abajo."""
    foto = np.asarray(Image.open(FOTO).convert("RGB"))
    fh, fw = foto.shape[:2]
    a = foto.astype(np.float32)
    r, g, b = [foto[..., i].astype(int) for i in range(3)]
    sel = (r > 120) & (g < 75) & (b < 75) & (r - g > 90)
    sel[:, 1000:] = False                                    # la manga no entra en el ajuste
    sel[1195:1295, 500:800] = False                          # firma
    bg = ajuste_fondo(foto, sel)
    mano = mascara_mano(foto)
    quad = np.zeros((fh, fw), np.uint8)
    cv2.fillConvexPoly(quad, np.array([TL, TR, BR, BL], np.int32), 255)
    quad = cv2.dilate(quad, np.ones((25, 25), np.uint8))     # incluye la sombra del sobre viejo
    quitar = plumear(quad / 255, 4)
    firma = np.zeros((fh, fw), np.float32)
    firma[1205:1290, 520:790] = 1
    quitar = np.clip(quitar + plumear(firma, 10), 0, 1) * (1 - mano)
    a = a * (1 - quitar[..., None]) + bg * quitar[..., None]
    borde = a[fh - 60:fh - 20].mean(0, keepdims=True)
    extra = np.repeat(borde, PAD, 0)
    t = np.linspace(0, 1, 60)[:, None, None]
    a[fh - 60:fh] = a[fh - 60:fh] * (1 - t) + borde * t
    a = np.concatenate([a, extra], 0)
    mano = np.concatenate([mano, np.zeros((PAD, fw), np.float32)], 0)
    foto_ext = np.concatenate([foto.astype(np.float32), extra], 0)
    return a, foto_ext, mano


def textura(h, w, semilla):
    """Textura de papel (paso alto de una zona limpia del sobre original, en espejo)."""
    foto = np.asarray(Image.open(FOTO).convert("RGB")).astype(np.float32)
    zona = foto[1050:1110, 400:520]
    tex = zona - cv2.GaussianBlur(zona, (0, 0), 6)
    t2 = np.concatenate([tex, tex[:, ::-1]], 1)
    t2 = np.concatenate([t2, t2[::-1]], 0)
    ty, tx = t2.shape[:2]
    mos = np.tile(t2, (h // ty + 1, w // tx + 1, 1))[:h, :w]
    fino = np.random.default_rng(semilla).normal(0, 1.4, (h, w, 1))
    return mos * 0.6 + fino


def plano(xa, xb, ya, yb):
    """Lienzo del plano del sobre que cubre x∈[xa,xb]·EW, y∈[ya,yb]·EH y su homografía."""
    ox, oy = -xa * EW, -ya * EH
    w, h = int((xb - xa) * EW), int((yb - ya) * EH)
    src = np.float32([(ox, oy), (EW + ox, oy), (EW + ox, EH + oy), (ox, EH + oy)])
    Mh = cv2.getPerspectiveTransform(src, np.float32([TL, TR, BR, BL]))
    return Image.new("RGBA", (w, h), (0, 0, 0, 0)), Mh, (ox, oy)


def componer(a, foto_ext, mano, capa, Mh, semilla):
    """Pega el sobre dibujado (con sombra y textura) y vuelve a poner la mano encima."""
    h, w = a.shape[:2]
    T = cv2.warpPerspective(np.asarray(capa), Mh, (w, h), flags=cv2.INTER_LANCZOS4,
                            borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0)).astype(np.float32)
    al = np.clip(T[..., 3] / 255, 0, 1)
    sh = np.roll(np.roll(plumear(al, 16), 18, 0), 10, 1)
    a = a * (1 - 0.42 * sh[..., None] * (1 - al[..., None]))
    col = T[..., :3] + textura(h, w, semilla)
    ds = np.roll(np.roll(plumear(mano, 9), 14, 0), 8, 1)        # sombra de los dedos
    col = col * (1 - 0.38 * ds[..., None])
    a = a * (1 - al[..., None]) + col * al[..., None]
    m = mano[..., None]
    return a * (1 - m) + foto_ext * m


def sombra_linea(capa, pts, ancho, opac, blur, dy=0):
    L = Image.new("RGBA", capa.size, (0, 0, 0, 0))
    ImageDraw.Draw(L).line([(x, y + dy) for x, y in pts], fill=(70, 55, 30, opac), width=ancho,
                           joint="curve")
    capa.alpha_composite(L.filter(ImageFilter.GaussianBlur(blur)))


def recortar(capa, forma):
    capa.putalpha(Image.fromarray(np.minimum(np.asarray(capa.split()[3]), np.asarray(forma))))
    return capa


def borde_papel(capa, caja):
    v = Image.new("RGBA", capa.size, (0, 0, 0, 0))
    ImageDraw.Draw(v).rounded_rectangle(caja, radius=12, outline=(120, 100, 70, 90), width=10)
    capa.alpha_composite(v.filter(ImageFilter.GaussianBlur(8)))


def estampilla(d, f, x, y):
    w, h = 150, 180
    d.rectangle((x, y, x + w, y + h), fill=(250, 248, 240, 255))
    for i in range(0, w + 1, 15):
        for yy in (y, y + h):
            d.ellipse((x + i - 5, yy - 5, x + i + 5, yy + 5), fill=(0, 0, 0, 0))
    for j in range(0, h + 1, 15):
        for xx in (x, x + w):
            d.ellipse((xx - 5, y + j - 5, xx + 5, y + j + 5), fill=(0, 0, 0, 0))
    d.rectangle((x + 14, y + 14, x + w - 14, y + h - 14), outline=ROJO + (255,), width=4)
    cx = x + w / 2
    d.polygon([(cx, y + 34), (cx + 36, y + 72), (cx + 36, y + 112), (cx + 12, y + 112),
               (cx, y + 124), (cx - 12, y + 112), (cx - 36, y + 112), (cx - 36, y + 72)],
              fill=ROJO + (255,))
    d.text((cx, y + 92), "F", font=f("ExtraBold", 40), fill=(255, 255, 255, 255), anchor="mm")
    d.text((cx, y + 150), "NAVIDAD", font=f("Bold", 19), fill=ROJO + (255,), anchor="mm")


def lienzo_final(a, s, dx, dy):
    """Escala la foto compuesta y la pega en (dx, dy) del lienzo 1080x1350."""
    h, w = a.shape[:2]
    big = a_img(a).resize((int(w * s), int(h * s)), Image.LANCZOS)
    out = Image.new("RGB", (W, H))
    out.paste(big, (dx, dy))
    arr = np.asarray(out, np.float32).copy()
    if dy > 0:
        arr[:dy] = arr[dy + 2]
    arr = arr + np.random.default_rng(5).normal(0, 1.5, arr.shape[:2])[..., None]
    return a_img(arr).convert("RGBA")


def logo(img, x, y, alto):
    lg = Image.open(LOGO).convert("RGBA")
    lg = lg.resize((int(lg.width * alto / lg.height), alto), Image.LANCZOS)
    sh = Image.new("RGBA", lg.size, (60, 0, 0, 0))
    sh.putalpha(lg.split()[3].filter(ImageFilter.GaussianBlur(8)).point(lambda v: v * 90 // 255))
    img.alpha_composite(sh, (x + 3, y + 8))
    img.alpha_composite(lg, (x, y))


# ------------------------------------------------------------------ placa 1: sobre cerrado
def placa1(f, salida):
    a, foto_ext, mano = base_foto()
    capa, Mh, (ox, oy) = plano(-0.02, 1.02, -0.02, 1.04)

    def P(x, y):
        return (ox + x * EW, oy + y * EH)

    caja = [*P(0, 0), *P(1, 1)]
    d = ImageDraw.Draw(capa)
    d.rounded_rectangle(caja, radius=12, fill=(214, 207, 190, 255))
    forma = Image.new("L", capa.size, 0)
    ImageDraw.Draw(forma).rounded_rectangle(caja, radius=12, fill=255)
    # solapas laterales (un poco más oscuras)
    d.polygon([P(0, 0), P(0.5, 0.52), P(0, 1)], fill=(205, 197, 179, 255))
    d.polygon([P(1, 0), P(0.5, 0.52), P(1, 1)], fill=(209, 201, 184, 255))
    # solapa de abajo con su sombrita sobre las laterales
    sombra_linea(capa, [P(0, 1), P(0.5, 0.40), P(1, 1)], 10, 120, 7, dy=-4)
    d = ImageDraw.Draw(capa)
    d.polygon([P(0, 1), P(0.5, 0.40), P(1, 1)], fill=(218, 211, 195, 255))
    d.line([P(0.004, 1), P(0.5, 0.40), P(0.996, 1)], fill=(236, 230, 216, 255), width=2)
    # solapa de arriba (la más clara) con sombra marcada
    sombra_linea(capa, [P(0, 0), P(0.5, 0.58), P(1, 0)], 16, 165, 10, dy=12)
    d = ImageDraw.Draw(capa)
    d.polygon([P(0, 0), P(0.5, 0.58), P(1, 0)], fill=(223, 217, 202, 255))
    d.line([P(0.006, 0.004), P(0.5, 0.58), P(0.994, 0.004)], fill=(240, 235, 222, 255), width=3)
    borde_papel(capa, caja)
    d = ImageDraw.Draw(capa)
    estampilla(d, f, ox + 64, oy + 60)
    cx = ox + EW / 2
    for y, t, fn, col in ((548, "El verdadero terror de diciembre", f("SemiBold", 48), AZUL),
                          (640, "no es el Grinch,", f("FrI", 96), ROJO),
                          (706, "es dejar a tu familia", f("SemiBold", 48), AZUL),
                          (800, "desprotegida.", f("FrI", 96), ROJO)):
        d.text((cx, oy + y), t, font=fn, fill=col + (240,), anchor="ms")
    recortar(capa, forma)
    a = componer(a, foto_ext, mano, capa, Mh, 1)
    s = W / a.shape[1] * 1.25
    img = lienzo_final(a, s, -116, -120)
    logo(img, 92, 1170, 130)
    img.convert("RGB").save(f"{salida}/frami_navidad_grinch_1.png")


# ------------------------------------------------------------------ placa 2: carta abierta
def placa2(f, salida):
    a, foto_ext, mano = base_foto()
    capa, Mh, (ox, oy) = plano(-0.1, 1.1, -0.05, 1.8)

    def P(x, y):
        return (ox + x * EW, oy + y * EH)

    d = ImageDraw.Draw(capa)
    YB = 1.02                                                 # borde superior del frente
    # solapa abierta (cara interior), detrás de la hoja
    d.polygon([P(-0.06, YB), P(0.5, 0.40), P(1.06, YB)], fill=(196, 187, 168, 255))
    sombra_linea(capa, [P(-0.06, YB), P(0.5, 0.40), P(1.06, YB)], 6, 90, 3)
    # hoja de la carta
    hoja = Image.new("RGBA", capa.size, (0, 0, 0, 0))
    dh = ImageDraw.Draw(hoja)
    x0, x1, y0, y1 = 0.035, 0.965, 0.0, 1.62
    dh.rectangle([*P(x0, y0), *P(x1, y1)], fill=(234, 231, 221, 255))
    sh = Image.new("RGBA", capa.size, (60, 45, 25, 0))
    sh.putalpha(hoja.split()[3].filter(ImageFilter.GaussianBlur(12)).point(lambda v: v * 120 // 255))
    capa.alpha_composite(sh, (6, 14))
    # pliegue de la hoja en 1/3
    yp = y0 + (y1 - y0) / 3
    grad = Image.new("RGBA", capa.size, (0, 0, 0, 0))
    dg = ImageDraw.Draw(grad)
    pa, pb = P(x0, yp), P(x1, yp)
    for i in range(44):
        dg.line([(pa[0], pa[1] - i), (pb[0], pb[1] - i)], fill=(90, 70, 40, int(46 * (1 - i / 44))))
    for i in range(20):
        dg.line([(pa[0], pa[1] + 4 + i), (pb[0], pb[1] + 4 + i)],
                fill=(255, 253, 248, int(70 * (1 - i / 20))))
    dg.line([pa, pb], fill=(172, 164, 146, 210), width=2)
    hoja.alpha_composite(grad)
    forma_h = Image.new("L", capa.size, 0)
    ImageDraw.Draw(forma_h).rectangle([*P(x0, y0), *P(x1, y1)], fill=255)
    recortar(hoja, forma_h)
    dh = ImageDraw.Draw(hoja)
    cx = ox + EW / 2
    dh.text((cx, oy + 0.68 * EH), "¡Que no te agarre", font=f("FrI", 104), fill=ROJO + (240,),
            anchor="ms")
    dh.text((cx, oy + 0.815 * EH), "ningún imprevisto!", font=f("FrI", 104), fill=ROJO + (240,),
            anchor="ms")
    dh.text((cx, oy + 0.915 * EH), "Tu familia merece tranquilidad.", font=f("Medium", 52),
            fill=AZUL + (235,), anchor="ms")
    capa.alpha_composite(hoja)
    # frente del sobre con el cierre escrito
    caja_f = [*P(-0.06, YB), *P(1.06, 1.74)]
    fr = Image.new("RGBA", capa.size, (0, 0, 0, 0))
    df = ImageDraw.Draw(fr)
    df.rounded_rectangle(caja_f, radius=12, fill=(222, 215, 199, 255))
    pa, pb = P(-0.06, YB), P(1.06, YB)
    for i in range(30):                                       # luz en el borde superior
        df.line([(pa[0], pa[1] + i), (pb[0], pb[1] + i)], fill=(246, 242, 232, int(110 * (1 - i / 30))))
    borde_papel(fr, caja_f)
    forma_f = Image.new("L", capa.size, 0)
    ImageDraw.Draw(forma_f).rounded_rectangle(caja_f, radius=12, fill=255)
    recortar(fr, forma_f)
    so = Image.new("RGBA", capa.size, (60, 45, 25, 0))       # oclusión sobre la hoja
    so.putalpha(forma_f.filter(ImageFilter.GaussianBlur(10)).point(lambda v: v * 90 // 255))
    capa.alpha_composite(so, (0, -6))
    capa.alpha_composite(fr)
    df = ImageDraw.Draw(capa)
    df.text((cx, oy + 1.20 * EH), "¿Tenés dudas sobre tu seguro?", font=f("Bold", 66),
            fill=AZUL + (240,), anchor="ms")
    df.text((cx, oy + 1.32 * EH), "Estamos para asesorarte.", font=f("Medium", 54),
            fill=(60, 64, 120, 235), anchor="ms")
    fn = f("Bold", 60)
    t = "3764 886646"
    bw, bh = fn.getlength(t) + 160, 120
    bx, by = cx - bw / 2, oy + 1.41 * EH
    df.rounded_rectangle((bx, by, bx + bw, by + bh), radius=bh // 2, fill=ROJO + (245,))
    icx, icy, r = bx + 62, by + bh / 2, 31
    df.ellipse((icx - r, icy - r, icx + r, icy + r), outline=(255, 255, 255, 255), width=5)
    df.arc((icx - 13, icy - 13, icx + 13, icy + 13), 100, 260, fill=(255, 255, 255, 255), width=5)
    df.text((bx + 112, icy + 2), t, font=fn, fill=(255, 255, 255, 255), anchor="lm")
    a = componer(a, foto_ext, mano, capa, Mh, 2)
    s = W / a.shape[1] * 1.1
    img = lienzo_final(a, s, -60, -40)
    img.convert("RGB").save(f"{salida}/frami_navidad_grinch_2.png")


def main():
    fuentes, salida = sys.argv[1:3]
    f = F(fuentes)
    placa1(f, salida)
    if "--carta-dibujada" in sys.argv:       # versión anterior de la placa 2 (hoja dibujada)
        placa2(f, salida)


if __name__ == "__main__":
    main()
