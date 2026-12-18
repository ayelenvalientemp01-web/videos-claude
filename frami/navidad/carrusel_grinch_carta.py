"""Placa 2 del carrusel navideño de FRAMI, sobre la foto que pasó la clienta (mano verde con el
sobre abierto y la tarjeta). Se recorta la mano con el sobre del fondo violeta, se pone sobre el
mismo rojo de la placa 1, se borra el texto verde de la tarjeta y se reescribe con los colores de
FRAMI (con la inclinación de la tarjeta), y se suma el cierre con el WhatsApp.

Uso: python3 carrusel_grinch_carta.py <dir_fuentes> <dir_salida>
(lee <dir_salida>/frami_navidad_grinch_1.png para copiar el rojo del fondo)
"""
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
AZUL = (12, 14, 92)
ROJO = (200, 16, 40)
BLANCO = (255, 255, 255)
AMARILLO = (247, 200, 30)
FOTO = "../recursos/grinch/mano_carta.jpg"
ANG = 5.4                       # inclinación de la tarjeta (grados, sube a la derecha)
CENTRO = (632, 562)             # centro del bloque de texto de la tarjeta (px de la foto)


def fuente(d, nombre, tam):
    arch = {"FrI": "Fraunces-BlackItalic.ttf"}.get(nombre, f"Poppins-{nombre}.ttf")
    return ImageFont.truetype(f"{d}/{arch}", int(tam))


def plumear(m, r):
    return cv2.GaussianBlur(m.astype(np.float32), (0, 0), r)


def a_img(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def recorte(foto, sat_min=55):
    """Alfa de la mano + sobre: todo lo que no es el fondo violeta (ni el escudo)."""
    hsv = cv2.cvtColor(foto, cv2.COLOR_RGB2HSV)
    Hh, S, V = [hsv[..., i].astype(int) for i in range(3)]
    fondo = ((Hh >= 104) & (Hh <= 155) & (S > sat_min)).astype(np.uint8) * 255
    fondo = cv2.morphologyEx(fondo, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    # quedarse con la figura conectada más grande (descarta motas)
    fg = cv2.bitwise_not(fondo)
    n, lab, st, _ = cv2.connectedComponentsWithStats(fg, 8)
    k = 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))
    fg = (lab == k).astype(np.uint8) * 255
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    # rellenar huecos internos
    cont, _ = cv2.findContours(fg, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    lleno = np.zeros_like(fg)
    cv2.drawContours(lleno, cont, -1, 255, -1)
    # los huecos reales entre dedos sí son fondo: solo rellenar lo que no es violeta
    fg = np.where((lleno > 0) & (fondo == 0), 255, fg).astype(np.uint8)
    fg = cv2.erode(fg, np.ones((5, 5), np.uint8))
    return plumear(fg / 255, 1.6)


def quitar_violeta(a, alfa):
    """Saca el reflejo violeta de los bordes (pelo, piel del puño): en el borde, el color se
    reemplaza por el del interior cercano (difuminado) y se limita el azul."""
    interior = (alfa > 0.995).astype(np.float32)
    num = cv2.GaussianBlur(a * interior[..., None], (0, 0), 3)
    den = cv2.GaussianBlur(interior, (0, 0), 3)[..., None] + 1e-4
    vecino = num / den
    banda = np.clip((1 - alfa) * 4, 0, 1) * (alfa > 0.02)
    banda = np.maximum(banda, (plumear((alfa < 0.6).astype(np.float32), 2.5) > 0.05) * (alfa > 0.02) * 0.7)
    a = a * (1 - banda[..., None]) + vecino * banda[..., None]
    borde = (alfa < 0.995) | (plumear((alfa < 0.5).astype(np.float32), 6) > 0.02)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    tope = np.maximum(r, g) * 0.98 + 6
    nb = np.where(borde & (b > tope), tope, b)
    out = a.copy()
    out[..., 2] = nb
    return out


def limpiar_tarjeta(foto):
    a = foto.copy()
    r, g, b = [foto[..., i].astype(int) for i in range(3)]
    m = ((g - r > 14) | ((r + g + b) < 560) & (b > r)).astype(np.uint8) * 255
    zona = np.zeros_like(m)
    cv2.fillConvexPoly(zona, np.array([(330, 470), (930, 420), (950, 600), (720, 760), (560, 760),
                                       (330, 640)], np.int32), 255)
    m = cv2.bitwise_and(m, zona)
    m = cv2.dilate(m, np.ones((7, 7), np.uint8))
    bgr = cv2.cvtColor(a, cv2.COLOR_RGB2BGR)
    bgr = cv2.inpaint(bgr, m, 9, cv2.INPAINT_TELEA)
    return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)


def casita(d, cx, cy, s, rojo, azul):
    """Íconito de la casita de FRAMI (techo a dos aguas + punta azul abajo)."""
    d.polygon([(cx, cy - 38 * s), (cx + 40 * s, cy - 6 * s), (cx + 40 * s, cy + 26 * s),
               (cx - 40 * s, cy + 26 * s), (cx - 40 * s, cy - 6 * s)], fill=rojo)
    d.polygon([(cx + 6 * s, cy + 26 * s), (cx + 30 * s, cy + 26 * s), (cx + 18 * s, cy + 40 * s)],
              fill=azul)


def texto_tarjeta(fd, tam_foto):
    S = 1400
    L = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    c = S / 2
    ancho = 590
    f1 = fuente(fd, "ExtraBold", 70)
    t1, t2 = "¡Que no te agarre", "ningún imprevisto!"
    esc = ancho / max(f1.getlength(t1), f1.getlength(t2))
    f1 = fuente(fd, "ExtraBold", 70 * esc)
    d.text((c, c - 52), t1, font=f1, fill=AZUL + (255,), anchor="ms")
    d.text((c, c + 12), t2, font=f1, fill=ROJO + (255,), anchor="ms")
    d.text((c, c + 74), "Tu familia merece tranquilidad.", font=fuente(fd, "Medium", 31),
           fill=AZUL + (235,), anchor="ms")
    lg = Image.open("../recursos/logo_frami.png").convert("RGBA")
    lg = lg.resize((int(lg.width * 74 / lg.height), 74), Image.LANCZOS)
    L.alpha_composite(lg, (int(c - lg.width / 2), int(c + 112)))
    L = L.rotate(ANG, resample=Image.BICUBIC)
    capa = Image.new("RGBA", tam_foto, (0, 0, 0, 0))
    capa.alpha_composite(L, (int(CENTRO[0] - c), int(CENTRO[1] - c)))
    return capa


ARRIBA, ABAJO = (158, 43, 36), (150, 40, 34)       # rojo del fondo (igual en las 2 placas)


def fondo_frami():
    """Fondo rojo común a las dos placas: gradiente suave, viñeta y la casita de FRAMI grande y
    translúcida detrás (en el lugar del escudo de la referencia)."""
    t = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    bg = np.array(ARRIBA, np.float32) * (1 - t) + np.array(ABAJO, np.float32) * t
    bg = np.broadcast_to(bg, (H, W, 3)).copy()
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    v = np.clip(((xx / W - 0.45) ** 2 + (yy / H - 0.45) ** 2) * 0.5, 0, 0.18)
    img = a_img(bg * (1 - v[..., None])).convert("RGBA")
    L = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(L)
    cx, top, w, hombro, base = W / 2, 150, 760, 520, 1120
    casa = [(cx, top), (cx + w / 2, hombro), (cx + w / 2, base), (cx + 110, base), (cx, base + 120),
            (cx - 110, base), (cx - w / 2, base), (cx - w / 2, hombro)]
    d.polygon(casa, fill=(255, 255, 255, 12))
    d.line(casa + [casa[0]], fill=(255, 255, 255, 40), width=26, joint="curve")
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(1.2)))
    return img


def main():
    fd, salida = sys.argv[1:3]
    foto = np.asarray(Image.open(FOTO).convert("RGB"))
    alfa = recorte(foto)
    limpia = limpiar_tarjeta(foto)
    capa = texto_tarjeta(fd, (foto.shape[1], foto.shape[0]))
    T = np.asarray(capa, np.float32)
    ta = T[..., 3:4] / 255 * 0.96
    a = limpia.astype(np.float32) * (1 - ta) + T[..., :3] * ta
    a = quitar_violeta(a, alfa)
    # encuadre: la manga llega al borde derecho y al de abajo
    s = 0.80
    fw, fh = int(foto.shape[1] * s), int(foto.shape[0] * s)
    fig = a_img(a).resize((fw, fh), Image.LANCZOS)
    al = a_img(alfa * 255).resize((fw, fh), Image.LANCZOS)
    dx, dy = W - fw, H - fh
    img = fondo_frami()
    # sombra suave de la figura sobre el fondo
    sh = Image.new("RGBA", (W, H), (40, 0, 5, 0))
    m = Image.new("L", (W, H), 0)
    m.paste(al, (dx, dy))
    sh.putalpha(m.filter(ImageFilter.GaussianBlur(26)).point(lambda v: v * 110 // 255))
    img.alpha_composite(sh, (12, 22))
    figura = fig.convert("RGBA")
    figura.putalpha(al)
    img.alpha_composite(figura, (dx, dy))
    # cierre abajo a la izquierda
    d = ImageDraw.Draw(img)
    M = 72
    d.text((M, 1096), "¿Tenés dudas", font=fuente(fd, "SemiBold", 50), fill=BLANCO, anchor="ls")
    d.text((M, 1156), "sobre tu seguro?", font=fuente(fd, "SemiBold", 50), fill=BLANCO, anchor="ls")
    d.line((M + 2, 1184, M + 12, 1194, M + 2, 1204), fill=AMARILLO, width=4, joint="curve")
    d.text((M + 26, 1206), "Estamos para asesorarte.", font=fuente(fd, "Regular", 30), fill=BLANCO,
           anchor="ls")
    fn = fuente(fd, "Bold", 32)
    t = "3764 886646"
    bw, bh, by = fn.getlength(t) + 110, 74, 1240
    d.rounded_rectangle((M, by, M + bw, by + bh), radius=bh // 2, fill=BLANCO)
    cx, cy, r = M + 40, by + bh / 2, 19
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=ROJO)
    d.arc((cx - 9, cy - 9, cx + 9, cy + 9), 100, 260, fill=BLANCO, width=4)
    d.text((M + 72, cy + 1), t, font=fn, fill=ROJO, anchor="lm")
    arr = np.asarray(img.convert("RGB"), np.float32)
    arr = arr + np.random.default_rng(5).normal(0, 1.4, arr.shape[:2])[..., None]
    a_img(arr).save(f"{salida}/frami_navidad_grinch_2.png")


if __name__ == "__main__":
    main()
