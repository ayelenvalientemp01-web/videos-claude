"""Carrusel navideño de FRAMI (2 placas 1080x1350) armado sobre las fotos de referencia que pasó
la clienta (mano verde con sobre / mano verde con esfera rota). No se dibuja ningún personaje:
se limpian las fotos (texto, sticker, firma, botones de la app) y se suman los textos de FRAMI.

Placa 1: el sobre dice "El verdadero terror de diciembre no es el Grinch, es dejar a tu familia
desprotegida." + estampilla FRAMI + logo.
Placa 2: la esfera rota = el imprevisto. "¡Que no te agarre ningún imprevisto!" + cierre.

Uso: python3 carrusel_grinch.py <dir_fuentes> <dir_salida>
"""
import math
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
AZUL = (12, 14, 92)
ROJO = (200, 16, 40)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)
REC = "../recursos"
FOTO_SOBRE = f"{REC}/grinch/mano_sobre.jpg"
FOTO_ESFERA = f"{REC}/grinch/mano_esfera.jpg"
LOGO = f"{REC}/logo_frami.png"


class F:
    ARCH = {"FrI": "Fraunces-BlackItalic.ttf", "Fr": "Fraunces-Black.ttf"}

    def __init__(self, d):
        self.d, self.c = d, {}

    def __call__(self, nombre, tam):
        key = (nombre, int(tam))
        if key not in self.c:
            self.c[key] = ImageFont.truetype(f"{self.d}/{self.ARCH.get(nombre, f'Poppins-{nombre}.ttf')}",
                                             int(tam))
        return self.c[key]


# ------------------------------------------------------------------ utilidades de imagen
def ajuste_fondo(a, mascara_fondo, grado=2):
    """Ajusta un polinomio (x, y) por canal a los píxeles de fondo: fondo limpio y continuo."""
    h, w = a.shape[:2]
    paso = 6
    ys, xs = np.mgrid[0:h:paso, 0:w:paso]
    sel = mascara_fondo[::paso, ::paso]
    x, y = xs[sel] / w, ys[sel] / h
    cols = [x ** i * y ** j for i in range(grado + 1) for j in range(grado + 1 - i)]
    A = np.stack(cols, 1)
    Y, X = np.mgrid[0:h, 0:w]
    Xn, Yn = X / w, Y / h
    full = np.stack([Xn ** i * Yn ** j for i in range(grado + 1) for j in range(grado + 1 - i)], -1)
    out = np.zeros((h, w, 3), np.float32)
    for c in range(3):
        coef, *_ = np.linalg.lstsq(A, a[::paso, ::paso, c][sel].astype(np.float64), rcond=None)
        out[..., c] = full @ coef
    return out


def es_fondo_rojo(a):
    r, g, b = [a[..., i].astype(np.int32) for i in range(3)]
    return (r > 120) & (g < 75) & (b < 75) & (r - g > 90)


def grano(a, s, fuerza=3.0):
    return a + np.random.default_rng(s).normal(0, fuerza, a.shape[:2])[..., None]


def plumear(m, r):
    return np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(r)), np.float32) / 255


def a_img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def logo(img, x, y, alto):
    lg = Image.open(LOGO).convert("RGBA")
    lg = lg.resize((int(lg.width * alto / lg.height), alto), Image.LANCZOS)
    sh = Image.new("RGBA", lg.size, (60, 0, 0, 0))
    sh.putalpha(lg.split()[3].filter(ImageFilter.GaussianBlur(8)).point(lambda v: v * 90 // 255))
    img.alpha_composite(sh, (x + 3, y + 8))
    img.alpha_composite(lg, (x, y))


# ------------------------------------------------------------------ placa 1
TL, TR, BR, BL = (168, 785), (745, 608), (875, 995), (290, 1180)   # esquinas del sobre (foto)
EW, EH = 1206, 826                                                  # plano del sobre (2x)


def limpiar_sobre(a):
    """Borra 'cartas para Dezembro' y el sticker: donde había tinta pone papel limpio (tono del
    papel ajustado sobre el sobre + textura copiada de una zona limpia)."""
    h, w = a.shape[:2]
    af = a.astype(np.float32)
    quad = np.zeros((h, w), np.uint8)
    cv2.fillConvexPoly(quad, np.array([TL, TR, BR, BL], np.int32), 255)
    quad = cv2.erode(quad, np.ones((9, 9), np.uint8))
    r, g, b = [a[..., i].astype(np.int32) for i in range(3)]
    verde = ((g > r * 0.92) & (g > b + 25) & (g > 70)).astype(np.uint8) * 255
    verde_d = cv2.dilate(verde, np.ones((9, 9), np.uint8))
    tinta = ((r - g > 22) & (r - b > 16)).astype(np.uint8) * 255
    tinta = cv2.bitwise_and(tinta, quad)
    tinta = cv2.dilate(tinta, np.ones((25, 25), np.uint8))
    sticker = np.zeros_like(tinta)
    cv2.fillConvexPoly(sticker, np.array([(190, 792), (290, 764), (312, 864), (210, 892)], np.int32), 255)
    m = cv2.bitwise_or(tinta, sticker)
    m = cv2.bitwise_and(m, quad)
    # papel: modelo suave ajustado a los píxeles limpios del sobre
    papel_ok = (quad > 0) & (m == 0) & (verde_d == 0)
    base = ajuste_fondo(af, papel_ok, grado=2)
    # textura: paso alto de una zona limpia del papel, en mosaico
    zona = af[1050:1110, 400:520]
    tex = zona - cv2.GaussianBlur(zona, (0, 0), 6)
    ty, tx = tex.shape[:2]
    mos = np.tile(tex, (h // ty + 1, w // tx + 1, 1))[:h, :w]
    nuevo = base + mos
    mm = plumear(m / 255, 3)[..., None]
    mm = mm * (1 - plumear(verde / 255, 1.5)[..., None])      # nunca tapar los dedos
    return af * (1 - mm) + nuevo * mm, quad


def plano_a_foto(capa_plano, tam_foto):
    """Deforma una capa dibujada en el plano del sobre hacia el cuadrilátero de la foto."""
    src = np.float32([(0, 0), (EW, 0), (EW, EH), (0, EH)])
    dst = np.float32([TL, TR, BR, BL])
    M = cv2.getPerspectiveTransform(src, dst)
    arr = np.asarray(capa_plano)
    out = cv2.warpPerspective(arr, M, tam_foto, flags=cv2.INTER_LANCZOS4,
                              borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    return out.astype(np.float32)


def estampilla(d, f, x, y):
    w, h = 150, 180
    d.rectangle((x, y, x + w, y + h), fill=(252, 250, 244, 255))
    for i in range(0, w + 1, 15):                     # dentado
        for yy in (y, y + h):
            d.ellipse((x + i - 5, yy - 5, x + i + 5, yy + 5), fill=(0, 0, 0, 0))
    for j in range(0, h + 1, 15):
        for xx in (x, x + w):
            d.ellipse((xx - 5, y + j - 5, xx + 5, y + j + 5), fill=(0, 0, 0, 0))
    d.rectangle((x + 14, y + 14, x + w - 14, y + h - 14), outline=ROJO + (255,), width=4)
    cx = x + w / 2
    d.polygon([(cx, y + 34), (cx + 36, y + 72), (cx + 36, y + 112), (cx + 12, y + 112), (cx, y + 124),
               (cx - 12, y + 112), (cx - 36, y + 112), (cx - 36, y + 72)], fill=ROJO + (255,))
    d.text((cx, y + 92), "F", font=f("ExtraBold", 40), fill=(255, 255, 255, 255), anchor="mm")
    d.text((cx, y + 150), "NAVIDAD", font=f("Bold", 19), fill=ROJO + (255,), anchor="mm")


def placa1(f, salida):
    foto = np.asarray(Image.open(FOTO_SOBRE).convert("RGB"))
    a, quad = limpiar_sobre(foto)
    fh, fw = a.shape[:2]
    # textos en el plano del sobre
    P = Image.new("RGBA", (EW, EH), (0, 0, 0, 0))
    d = ImageDraw.Draw(P)
    estampilla(d, f, 70, 64)
    cx = EW * 0.5
    tinta_azul = AZUL + (238,)
    tinta_roja = ROJO + (240,)
    d.text((cx, 492), "El verdadero terror de diciembre", font=f("SemiBold", 52), fill=tinta_azul,
           anchor="ms")
    d.text((cx, 598), "no es el Grinch,", font=f("FrI", 100), fill=tinta_roja, anchor="ms")
    d.text((cx, 668), "es dejar a tu familia", font=f("SemiBold", 52), fill=tinta_azul, anchor="ms")
    d.text((cx, 774), "desprotegida.", font=f("FrI", 100), fill=tinta_roja, anchor="ms")
    T = plano_a_foto(P, (fw, fh))
    al = T[..., 3:4] / 255 * 0.94
    a = a * (1 - al) + (T[..., :3] * 0.92 + a * 0.08) * al        # tinta que toma el papel
    # dedos verdes por encima de lo escrito
    r, g, b = [foto[..., i].astype(np.int32) for i in range(3)]
    verde = ((g > r * 0.92) & (g > b + 25) & (g > 70)).astype(np.uint8) * 255
    verde = cv2.morphologyEx(verde, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    vm = plumear(verde / 255, 1.2)[..., None] * (quad[..., None] > 0)
    a = a * (1 - vm) + foto.astype(np.float32) * vm
    # lienzo 1080x1350: fondo ajustado + foto escalada, sin la firma
    s = W / fw * 1.25
    alto, ancho = int(fh * s), int(fw * s)
    ox, oy = 116, -120
    fondo_m = es_fondo_rojo(foto)
    fondo_m[1200:, 520:780] = False                          # la firma no cuenta como fondo
    bg_foto = ajuste_fondo(foto, fondo_m)
    keep = np.ones((fh, fw), np.float32)
    keep[1205:1290, 520:790] = 0                              # firma @...
    keep[:30, :] = 0
    keep[-40:, :] = 0
    keep = plumear(keep, 18)[..., None]
    a = a * keep + bg_foto * (1 - keep)
    foto_s = np.asarray(a_img(a).resize((ancho, alto), Image.LANCZOS), np.float32)[:, ox:ox + W]
    bg_s = np.asarray(a_img(bg_foto).resize((ancho, alto), Image.LANCZOS), np.float32)[:, ox:ox + W]
    lienzo = np.zeros((H, W, 3), np.float32)
    vis = foto_s[-oy:]
    lienzo[:len(vis)] = vis
    lienzo[len(vis):] = bg_s[-1]          # extender el fondo hacia abajo
    img = a_img(grano(lienzo, 7, 1.6)).convert("RGBA")
    logo(img, 92, 1170, 130)
    img.convert("RGB").save(f"{salida}/frami_navidad_grinch_1.png")


# ------------------------------------------------------------------ placa 2
def placa2(f, salida, ref_bg=None):
    foto = np.asarray(Image.open(FOTO_ESFERA).convert("RGB")).astype(np.float32)
    fh, fw = foto.shape[:2]
    fondo_m = es_fondo_rojo(foto.astype(np.uint8))
    fondo_m[:160] = False                                     # botones de la app
    fondo_m[860:, :] = False                                  # textos y estrella
    fondo_m[:, :60] = False
    bg = ajuste_fondo(foto, fondo_m, grado=2)
    keep = np.zeros((fh, fw), np.float32)
    keep[150:945, 420:] = 1
    keep = plumear(keep, 22)
    keep[150:930, 470:] = np.maximum(keep[150:930, 470:], 1)
    keep = plumear(keep, 6)[..., None]
    a = foto * keep + bg * (1 - keep)
    # escalar y encuadrar: los botones de arriba quedan fuera
    s = 0.95
    nw, nh = int(fw * s), int(fh * s)
    big = np.asarray(a_img(a).resize((nw, nh), Image.LANCZOS), np.float32)
    ox, oy = W - nw, -int(152 * s)
    lienzo = big[-oy:-oy + H, -ox:-ox + W]
    img = a_img(grano(lienzo, 8, 1.6)).convert("RGBA")
    # textos
    d = ImageDraw.Draw(img)
    M = 92
    d.text((M, 870), "¡Que no te agarre", font=f("ExtraBold", 76), fill=BLANCO, anchor="ls")
    d.text((M - 4, 965), "ningún imprevisto!", font=f("FrI", 92), fill=AMARILLO, anchor="ls")
    d.text((M, 1025), "Tu familia merece tranquilidad.", font=f("Medium", 38), fill=(255, 226, 226),
           anchor="ls")
    d.line((M, 1080, M + 80, 1080), fill=AMARILLO, width=4)
    d.text((M, 1146), "¿Tenés dudas sobre tu seguro?", font=f("Bold", 44), fill=BLANCO, anchor="ls")
    d.line((M + 2, 1172, M + 12, 1182, M + 2, 1192), fill=AMARILLO, width=4, joint="curve")
    d.text((M + 28, 1196), "Estamos para asesorarte.", font=f("Regular", 36), fill=BLANCO, anchor="ls")
    # botón WhatsApp
    fn = f("Bold", 34)
    t = "3764 886646"
    bw, bh, by = fn.getlength(t) + 118, 80, 1232
    d.rounded_rectangle((M, by, M + bw, by + bh), radius=bh // 2, fill=BLANCO)
    cx, cy, r = M + 42, by + bh / 2, 20
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ROJO)
    d.arc((cx - 10, cy - 10, cx + 10, cy + 10), 100, 260, fill=BLANCO, width=4)
    d.text((M + 78, cy + 1), t, font=fn, fill=ROJO, anchor="lm")
    img.convert("RGB").save(f"{salida}/frami_navidad_grinch_2.png")


def main():
    fuentes, salida = sys.argv[1:3]
    f = F(fuentes)
    placa1(f, salida)
    placa2(f, salida)


if __name__ == "__main__":
    main()
