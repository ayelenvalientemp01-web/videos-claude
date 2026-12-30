"""Flyer FRAMI: saludo ¡Feliz Año Nuevo! sobre la plantilla 2027 dorada (1080x1350).

Requiere recursos/anio_nuevo/plantilla_2027_limpia.png (ver preparar_plantilla_2027.py).
Uso: python3 flyer_feliz_2027.py <dir_fuentes> [salida]
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = sys.argv[1] if len(sys.argv) > 1 else "fonts"
SALIDA = sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, "entrega")
os.makedirs(SALIDA, exist_ok=True)

K = 2
W, H = 1080 * K, 1350 * K
NAVY = np.array((9, 11, 52), np.float32)
CREMA = (238, 228, 206)
ORO = (222, 184, 108)
X0 = 72

P1 = ("De parte de todo el equipo de FRAMI, queremos agradecerles por "
      "acompañarnos y confiar en nosotros durante este año.")
P2 = ("Que este nuevo comienzo llegue lleno de oportunidades, nuevos proyectos, "
      "tranquilidad y momentos felices.")
P3 = "¡Gracias por permitirnos ser parte de su camino!"


def f(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), int(tam * K))


def fondo():
    im = Image.open(os.path.join(AQUI, "..", "recursos", "anio_nuevo", "plantilla_2027_limpia.png")).convert("RGB")
    alto = round(im.height * W / im.width)
    im = im.resize((W, alto), Image.LANCZOS)
    arriba = 120
    im = im.crop((0, arriba, W, arriba + H))
    a = np.asarray(im, np.float32)
    # negro de la plantilla -> azul FRAMI muy oscuro, sin tocar el dorado
    base = np.array((29, 29, 29), np.float32)
    w = np.clip(1 - (a.max(axis=2) - 34) / 70, 0, 1)[..., None]
    a = a + w * (NAVY - base) * np.clip(a / 29, 0, 1.2)
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).convert("RGBA")


ZONAS_2027 = [(325, 232, 625, 510), (490, 40, 995, 1280)]
BOLA_DER = (815, 0, 1080, 258)
ESCALA, DX, DY = 0.9, 104, 62


def separar_2027(im):
    """Devuelve (fondo sin el 2027, capa RGBA del 2027 con fuegos)."""
    a = np.asarray(im.convert("RGB"), np.float32)
    zona = np.zeros(a.shape[:2], bool)
    for (x0, y0, x1, y1) in ZONAS_2027:
        zona[y0 * K:y1 * K, x0 * K:x1 * K] = True
    x0, y0, x1, y1 = BOLA_DER
    zona[y0 * K:y1 * K, x0 * K:x1 * K] = False
    import cv2
    zona_s = cv2.GaussianBlur(zona.astype(np.float32), (0, 0), 14 * K)
    ref = np.median(a[1150 * K:1250 * K, 20 * K:300 * K].reshape(-1, 3), axis=0)
    dist = np.abs(a - ref).max(axis=2)
    alfa = np.clip((dist - 6) / 60, 0, 1) * zona_s
    capa = np.dstack([a, alfa * 255]).astype(np.uint8)
    # fondo liso y continuo detrás del 2027 (convolución normalizada, sin los dorados)
    m = cv2.dilate((dist > 4).astype(np.uint8), np.ones((24 * K, 24 * K), np.uint8)).astype(np.float32)
    libre = 1 - np.maximum(m, (zona_s > 0.02).astype(np.float32))
    sig = 70 * K
    num = cv2.GaussianBlur(a * libre[..., None], (0, 0), sig)
    den = cv2.GaussianBlur(libre, (0, 0), sig)[..., None]
    est = np.where(den > 0.01, num / np.maximum(den, 1e-3), ref)
    peso = cv2.GaussianBlur(zona.astype(np.float32), (0, 0), 30 * K)
    peso = np.clip(peso * 1.6, 0, 1)
    # no tapar la esfera de arriba a la derecha
    bx0, by0, bx1, by1 = BOLA_DER
    peso[by0 * K:by1 * K, bx0 * K:bx1 * K] = 0
    peso = cv2.GaussianBlur(peso, (0, 0), 6 * K)[..., None]
    limpio = a * (1 - peso) + est * peso
    return (Image.fromarray(limpio.astype(np.uint8)).convert("RGBA"),
            Image.fromarray(capa, "RGBA"))


def texto_oro(im, xy, txt, fn):
    H = im.height
    m = Image.new("L", im.size, 0)
    ImageDraw.Draw(m).text(xy, txt, font=fn, fill=255, anchor="ls")
    caja = m.getbbox()
    sombra = Image.new("RGBA", im.size, (0, 0, 10, 255))
    sombra.putalpha(m.filter(ImageFilter.GaussianBlur(8 * K)).point(lambda v: int(v * 0.6)))
    im.alpha_composite(sombra, (0, 4 * K))
    y0, y1 = caja[1], caja[3]
    grad = np.zeros((H, W, 3), np.float32)  # H = alto del lienzo
    t = np.clip((np.arange(H) - y0) / max(y1 - y0, 1), 0, 1)[:, None]
    c0, c1, c2 = np.array((248, 224, 160)), np.array((214, 170, 92)), np.array((176, 128, 58))
    col = np.where(t < 0.5, c0 + (c1 - c0) * (t / 0.5), c1 + (c2 - c1) * ((t - 0.5) / 0.5))
    grad[:] = col[:, None, :]
    capa = Image.fromarray(grad.astype(np.uint8)).convert("RGBA")
    capa.putalpha(m)
    im.alpha_composite(capa)


OFF = 0  # desplazamiento vertical del arte (historia)


def limite(y):
    """Borde derecho libre a la altura y (coordenadas finales, sin K)."""
    y -= OFF
    if y < 960:
        return 560
    if y > 1215:
        return 840
    return min(800, 1015 - (y - 832) * 0.5675 - 46)


def parrafo(d, txt, y, fn, col, lh):
    palabras = txt.split()
    linea = ""
    for p in palabras:
        prueba = (linea + " " + p).strip()
        if d.textlength(prueba, font=fn) / K > limite(y) - X0 and linea:
            d.text((X0 * K, y * K), linea, font=fn, fill=col, anchor="ls")
            y += lh
            linea = p
        else:
            linea = prueba
    d.text((X0 * K, y * K), linea, font=fn, fill=col, anchor="ls")
    return y


def arte():
    im, capa = separar_2027(fondo())
    capa = capa.resize((round(W * ESCALA), round(H * ESCALA)), Image.LANCZOS)
    ox = 490 * K - round(490 * K * ESCALA) + DX * K
    oy = 40 * K - round(40 * K * ESCALA) + DY * K
    im.alpha_composite(capa, (ox, oy))
    return im


def logo(alto):
    lg = Image.open(os.path.join(AQUI, "..", "recursos", "fiestas", "logo_frami_navidad.png")).convert("RGBA")
    return lg.resize((round(lg.width * alto / lg.height), round(alto)), Image.LANCZOS)


def main():
    im = arte()
    ft = f("BebasNeue-Regular.ttf", 150)
    texto_oro(im, (X0 * K, 820 * K), "¡FELIZ AÑO", ft)
    texto_oro(im, (X0 * K, 948 * K), "NUEVO!", ft)
    d = ImageDraw.Draw(im)

    fp = f("Poppins-Regular.ttf", 25)
    y = parrafo(d, P1, 1012, fp, CREMA, 37)
    y = parrafo(d, P2, y + 50, fp, CREMA, 37)
    y = parrafo(d, P3, y + 52, f("Poppins-SemiBold.ttf", 26), ORO, 37)
    print("fin texto", y)

    lg = logo(150 * K)
    im.alpha_composite(lg, (W - 60 * K - lg.width, 1176 * K))

    out = im.convert("RGB").resize((1080, 1350), Image.LANCZOS)
    ruta = os.path.join(SALIDA, "frami_feliz_2027.png")
    out.save(ruta)
    print(ruta)


def historia():
    global OFF
    OFF = 215
    HH = 1920 * K
    a = np.asarray(arte().convert("RGB"), np.float32).copy()
    ref = np.median(a[1250 * K:1340 * K, 20 * K:600 * K].reshape(-1, 3), axis=0)
    # saca la esfera cortada del borde superior derecho (quedaría flotando)
    a[0:56 * K, 975 * K:] = ref
    lienzo = np.zeros((HH, W, 3), np.float32) + ref
    o = OFF * K
    # prolonga los hilos de las esferas hacia arriba (mínimo por columna: quita los brillos sueltos)
    fila = a[0:6 * K].min(axis=0, keepdims=True)
    br = fila[0].max(axis=1) > ref.max() + 20
    # solo hilos finos: descarta tramos anchos (brillos difusos)
    hilo1 = np.zeros(W, np.float32)
    x = 0
    while x < W:
        if br[x]:
            x1 = x
            while x1 < W and br[x1]:
                x1 += 1
            if x1 - x <= 6 * K:
                hilo1[x:x1] = 1
            x = x1
        else:
            x += 1
    hilo1[25 * K:29 * K] = 1  # hilo de la esfera del borde izquierdo
    hilo = hilo1[None, :, None]
    fila = fila * hilo + ref * (1 - hilo)
    lienzo[:o] = fila
    t0 = (np.linspace(0, 1, 40 * K) ** 0.7)[:, None, None]
    t0 = np.maximum(t0, hilo)
    a = a.copy()
    a[:40 * K] = fila * (1 - t0) + a[:40 * K] * t0
    lienzo[o:o + H] = a
    # funde el borde inferior del arte con el azul liso
    fun = 120 * K
    t = np.linspace(0, 1, fun)[:, None, None]
    lienzo[o + H - fun:o + H] = a[H - fun:] * (1 - t) + ref * t
    im = Image.fromarray(lienzo.astype(np.uint8)).convert("RGBA")

    ft = f("BebasNeue-Regular.ttf", 150)
    texto_oro(im, (X0 * K, (820 + OFF) * K), "¡FELIZ AÑO", ft)
    texto_oro(im, (X0 * K, (948 + OFF) * K), "NUEVO!", ft)
    d = ImageDraw.Draw(im)
    fp = f("Poppins-Regular.ttf", 27)
    y = parrafo(d, P1, 1012 + OFF, fp, CREMA, 40)
    y = parrafo(d, P2, y + 54, fp, CREMA, 40)
    y = parrafo(d, P3, y + 56, f("Poppins-SemiBold.ttf", 28), ORO, 40)
    print("fin texto historia", y)
    lg = logo(150 * K)
    im.alpha_composite(lg, (int(W / 2 - lg.width / 2), (y + 44) * K))

    out = im.convert("RGB").resize((1080, 1920), Image.LANCZOS)
    ruta = os.path.join(SALIDA, "frami_feliz_2027_historia.png")
    out.save(ruta)
    print(ruta)


if __name__ == "__main__":
    main()
    historia()
