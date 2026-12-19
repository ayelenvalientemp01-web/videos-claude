"""Carrusel FRAMI "Antes de la ruta" (5 placas 1080x1350).

Fotos generadas con Canva IA (viaje/fotos/foto_N.jpg) + tipografía y
paleta FRAMI. Uso: python3 carrusel_viaje.py <dir_fuentes> [salida]
"""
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
AZUL = (10, 12, 82)
ROJO = (226, 12, 52)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)
CREMA = (247, 246, 242)
M = 80 * K  # margen lateral


def f(nombre, tam):
    return ImageFont.truetype(os.path.join(FUENTES, nombre), int(tam * K))


PLACAS = [
    dict(foto=1, pre="", l1=[("Antes de la ruta,", "n")],
         l2=[("cinco minutos", "a")], l3=[("para revisar.", "n")],
         sub="Guardá este repaso\npara tu próximo viaje.", tag="CHECKLIST DE RUTA"),
    dict(foto=2, l1=[("Tu póliza,", "n")], l2=[("a mano.", "a")], l3=[],
         sub="Guardá una copia vigente y\nlos datos del vehículo.", tag="01  ·  DOCUMENTACIÓN"),
    dict(foto=3, l1=[("Asistencia:", "n")], l2=[("sabé a quién", "a")], l3=[("llamar.", "a")],
         sub="Buscá el canal de tu compañía\ny revisá su alcance.", tag="02  ·  ASISTENCIA"),
    dict(foto=4, l1=[("¿Cambió el viaje?", "n")], l2=[("Contanos.", "a")], l3=[],
         sub="Destino y uso del vehículo pueden\nrequerir revisar las condiciones.", tag="03  ·  CONDICIONES"),
    dict(foto=5, l1=[("El mejor momento", "n")], l2=[("para preguntar", "n")],
         l3=[("es ", "n"), ("antes.", "a")],
         sub="Escribinos. La asistencia\ndepende de tu póliza.", tag="ANTES DE SALIR"),
]


def cargar_foto(n):
    im = Image.open(os.path.join(AQUI, "fotos", f"foto_{n}.jpg")).convert("RGB")
    return im.resize((W, H), Image.LANCZOS)


def velo(im, alto):
    """Degradado blanco cálido desde arriba para que el texto respire."""
    y = np.arange(H, dtype=np.float32)[:, None]
    t = np.clip(1 - (y - alto * 0.55) / (alto * 0.45), 0, 1)
    t = t * t * (3 - 2 * t)
    a = (t * 0.93)[..., None]
    base = np.asarray(im, np.float32)
    out = base * (1 - a) + np.array(CREMA, np.float32) * a
    # leve viñeta inferior para dar peso
    tb = np.clip((y - H * 0.80) / (H * 0.20), 0, 1)[..., None] * 0.42
    out = out * (1 - tb) + np.array((6, 8, 40), np.float32) * tb
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def tarjeta(im, caja):
    """Panel blanco esmerilado con sombra suave."""
    x0, y0, x1, y1 = caja
    r = 26 * K
    sombra = Image.new("L", im.size, 0)
    ImageDraw.Draw(sombra).rounded_rectangle((x0, y0 + 14 * K, x1, y1 + 14 * K), r, fill=70)
    sombra = sombra.filter(ImageFilter.GaussianBlur(26 * K))
    im = Image.composite(Image.new("RGB", im.size, (10, 14, 50)), im, sombra)
    zona = im.crop(caja).filter(ImageFilter.GaussianBlur(22 * K))
    zona = Image.blend(zona, Image.new("RGB", zona.size, BLANCO), 0.80)
    m = Image.new("L", zona.size, 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, zona.width - 1, zona.height - 1), r, fill=255)
    im.paste(zona, (x0, y0), m)
    return im


def ancho(d, txt, fn):
    return d.textlength(txt, font=fn)


def linea(d, x, y, partes, fn_n, fn_a, subrayar):
    for txt, tipo in partes:
        fn = fn_a if tipo == "a" else fn_n
        w = ancho(d, txt, fn)
        if tipo == "a":
            # marcador amarillo detrás de la palabra clave
            alto = fn.size
            y0, y1 = y - alto * 0.32, y + alto * 0.05
            sk = 10 * K
            d.polygon([(x - 6 * K + sk, y0), (x + w + 4 * K + sk, y0),
                       (x + w + 4 * K, y1), (x - 6 * K, y1)], fill=AMARILLO)
        d.text((x, y), txt, font=fn, fill=AZUL, anchor="ls")
        x += w
    return x


def logo_blanco(alto):
    lg = Image.open(os.path.join(AQUI, "..", "recursos", "logo_frami.png")).convert("RGBA")
    lg = lg.crop(lg.getbbox())
    r = alto / lg.height
    lg = lg.resize((int(lg.width * r), int(alto)), Image.LANCZOS)
    a = lg.split()[3]
    blanco = Image.new("RGBA", lg.size, BLANCO + (0,))
    blanco.putalpha(a)
    return blanco


def placa(i, p):
    im = velo(cargar_foto(p["foto"]), H * 0.50)
    d = ImageDraw.Draw(im)

    # --- cabecera: etiqueta + paginación con barra
    fy = 96 * K
    tag = f("Poppins-SemiBold.ttf", 21)
    d.ellipse((M, fy - 15 * K, M + 12 * K, fy - 3 * K), fill=ROJO)
    d.text((M + 26 * K, fy), p["tag"], font=tag, fill=AZUL, anchor="ls")
    pag = f("Poppins-Medium.ttf", 21)
    txt = f"0{i + 1} / 05"
    d.text((W - M, fy), txt, font=pag, fill=AZUL, anchor="rs")
    # barra de progreso fina
    by = fy + 26 * K
    seg = (W - 2 * M - 4 * 8 * K) / 5
    for s in range(5):
        x0 = M + s * (seg + 8 * K)
        d.rounded_rectangle((x0, by, x0 + seg, by + 4 * K), radius=2 * K,
                            fill=AZUL if s <= i else (205, 207, 220))

    # --- título
    portada = i == 0
    tam = 92 if portada else 100
    fn_n = f("Poppins-Bold.ttf", tam)
    fn_a = f("Fraunces-BlackItalic.ttf", tam * 1.08)
    paso = tam * 1.12 * K
    y = (300 if portada else 310) * K
    lineas = [l for l in (p["l1"], p["l2"], p["l3"]) if l]
    ult = max(k for k, l in enumerate(lineas) if any(t == "a" for _, t in l))
    for k, partes in enumerate(lineas):
        linea(d, M, y, partes, fn_n, fn_a, k == ult)
        y += paso

    # --- bajada
    sub = f("Poppins-Regular.ttf", 33)
    lns = p["sub"].split("\n")
    tw = max(ancho(d, ln, sub) for ln in lns)
    pad = 34 * K
    cx0, cy0 = M - 4 * K, y - 30 * K
    cx1 = int(cx0 + tw + 2 * pad + 30 * K)
    cy1 = int(cy0 + 2 * pad + 4 * K + len(lns) * 47 * K)
    im = tarjeta(im, (int(cx0), int(cy0), cx1, cy1))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((cx0 + pad, cy0 + pad, cx0 + pad + 6 * K, cy1 - pad),
                        radius=3 * K, fill=AMARILLO)
    ty = cy0 + pad + 34 * K
    for ln in lns:
        d.text((cx0 + pad + 30 * K, ty), ln, font=sub, fill=(30, 34, 84), anchor="ls")
        ty += 47 * K

    # --- formas
    d.ellipse((-300 * K, H - 300 * K, 300 * K, H + 300 * K), fill=ROJO)
    d.arc((-352 * K, H - 352 * K, 352 * K, H + 352 * K), 270, 360,
          fill=AMARILLO, width=12 * K)
    yc = [1010, 1150, 1040, 990, 0][i] * K
    if yc:
        d.ellipse((W - 70 * K, yc - 70 * K, W + 70 * K, yc + 70 * K), fill=AMARILLO)
        d.ellipse((W - 112 * K, yc - 112 * K, W + 112 * K, yc + 112 * K),
                  outline=ROJO, width=5 * K)

    # --- pie
    pie_y = H - 74 * K
    marca = f("Poppins-Bold.ttf", 28)
    d.text((M - 10 * K, pie_y + 2 * K), "FRAMI", font=f("Poppins-ExtraBold.ttf", 34), fill=BLANCO, anchor="ls")
    d.text((M - 8 * K, pie_y + 36 * K), "SEGUROS", font=f("Poppins-Medium.ttf", 17), fill=BLANCO, anchor="ls")
    if i == 4:
        wa = f("Poppins-SemiBold.ttf", 30)
        t = "WhatsApp  3764 886646"
        tw = ancho(d, t, wa)
        x1 = W - M
        x0 = x1 - tw - 140 * K
        d.rounded_rectangle((x0, pie_y - 42 * K, x1, pie_y + 42 * K), radius=42 * K, fill=ROJO)
        icono_wa(d, x0 + 52 * K, pie_y, 20 * K)
        d.text((x0 + 92 * K, pie_y), t, font=wa, fill=BLANCO, anchor="lm")
    else:
        sw = f("Poppins-Medium.ttf", 24)
        t = "Deslizá"
        d.text((W - M - 62 * K, pie_y), t, font=sw, fill=BLANCO, anchor="rm")
        cx = W - M - 22 * K
        d.ellipse((cx - 22 * K, pie_y - 22 * K, cx + 22 * K, pie_y + 22 * K),
                  outline=BLANCO, width=3 * K)
        d.line((cx - 8 * K, pie_y, cx + 8 * K, pie_y), fill=BLANCO, width=3 * K)
        d.line((cx + 1 * K, pie_y - 7 * K, cx + 8 * K, pie_y, cx + 1 * K, pie_y + 7 * K),
               fill=BLANCO, width=3 * K, joint="curve")

    out = im.resize((1080, 1350), Image.LANCZOS)
    ruta = os.path.join(SALIDA, f"frami_viaje_{i + 1}.png")
    out.save(ruta)
    print(ruta)


def icono_wa(d, cx, cy, r):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=BLANCO, width=int(3.2 * K))
    d.polygon([(cx - r * 0.75, cy + r * 0.55), (cx - r * 1.05, cy + r * 1.08),
               (cx - r * 0.35, cy + r * 0.88)], fill=BLANCO)
    d.text((cx, cy + 1), "✆", fill=BLANCO, anchor="mm",
           font=f("Poppins-Bold.ttf", 1)) if False else None
    # auricular simple
    d.rounded_rectangle((cx - r * 0.42, cy - r * 0.45, cx - r * 0.18, cy - r * 0.05),
                        radius=int(r * 0.1), fill=BLANCO)
    d.rounded_rectangle((cx + r * 0.05, cy + r * 0.18, cx + r * 0.45, cy + r * 0.42),
                        radius=int(r * 0.1), fill=BLANCO)
    d.arc((cx - r * 0.45, cy - r * 0.5, cx + r * 0.5, cy + r * 0.45), 100, 170,
          fill=BLANCO, width=int(r * 0.22))


if __name__ == "__main__":
    for i, p in enumerate(PLACAS):
        placa(i, p)
