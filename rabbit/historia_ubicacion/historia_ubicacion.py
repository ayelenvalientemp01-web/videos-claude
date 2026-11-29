"""Historia de Instagram "¿Dónde estamos?" de Rabbit (para destacadas) + portada del destacado.

Estilo de la referencia: fondo oscuro, tipografía gruesa y ancha (Montserrat Black) en blanco
y rojo, filetes rojos. En el medio, el mapa de Posadas (datos de OpenStreetMap, el mismo
dibujante del video de ubicación) con Av. Lavalle en rojo y un marcador con el emblema.

Uso: python3 historia_ubicacion.py <dir_datos_mapa> <emblema.png> <logo.png> <dir_fuentes> <dir_salida>
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ubicacion"))
import video_ubicacion as vu  # noqa: E402

W, H = 1080, 1920
ROJO = (232, 17, 35)
BLANCO = (255, 255, 255)
GRIS = (190, 190, 198)
NEGRO = (8, 8, 10)

MAPA_Y0, MAPA_Y1 = 640, 1460          # franja del mapa
ANCHO_MAPA_M = 6500                   # metros visibles a lo ancho (se ve la ciudad)


class F:
    def __init__(self, d):
        self.d, self.c = d, {}

    def __call__(self, nombre, tam):
        k = (nombre, tam)
        if k not in self.c:
            self.c[k] = ImageFont.truetype(f"{self.d}/{nombre}.ttf", tam)
        return self.c[k]


def sombra(capa, radio=16, alfa=180, offset=(0, 10)):
    pad = radio * 3
    out = Image.new("RGBA", (capa.width + 2 * pad, capa.height + 2 * pad), (0, 0, 0, 0))
    s = Image.new("RGBA", capa.size, (0, 0, 0, 0))
    s.putalpha(capa.getchannel("A").point(lambda v: v * alfa // 255))
    out.alpha_composite(s, (pad + offset[0], pad + offset[1]))
    out = out.filter(ImageFilter.GaussianBlur(radio))
    out.alpha_composite(capa, (pad, pad))
    return out, pad


def centrado(base, capa, cx, cy, con_sombra=True, **kw):
    if con_sombra:
        capa, _ = sombra(capa, **kw)
    base.alpha_composite(capa, (int(cx - capa.width / 2), int(cy - capa.height / 2)))


def texto(fn, t, color):
    l, tp, r, b = fn.getbbox(t)
    im = Image.new("RGBA", (r - l + 8, b - tp + 8), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4 - l, 4 - tp), t, font=fn, fill=color)
    return im


def ajustar(f, nombre, t, tam, ancho_max):
    while f(nombre, tam).getlength(t) > ancho_max and tam > 20:
        tam -= 2
    return f(nombre, tam)


def kicker(f, t, tam=40):
    fn = f("Montserrat-ExtraBold", tam)
    tx = texto(fn, t, BLANCO)
    lw, sep = 70, 28
    im = Image.new("RGBA", (tx.width + 2 * (lw + sep), tx.height), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    y = im.height / 2
    d.rectangle([0, y - 3, lw, y + 3], fill=ROJO)
    d.rectangle([im.width - lw, y - 3, im.width, y + 3], fill=ROJO)
    im.alpha_composite(tx, (lw + sep, 0))
    return im


def pin_icono(r, color=ROJO):
    s = 3
    w, h = int(2 * r), int(2.8 * r)
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([0, 0, w * s - 1, w * s - 1], fill=color)
    d.polygon([(r * 0.2 * s, r * 1.4 * s), ((w - r * 0.2) * s, r * 1.4 * s), (r * s, (h - 2) * s)],
              fill=color)
    d.ellipse([r * 0.6 * s, r * 0.6 * s, r * 1.4 * s, r * 1.4 * s], fill=NEGRO)
    return im.resize((w, h), Image.LANCZOS)


def marcador(emblema, r=118):
    """Pin rojo con el emblema dentro de un círculo oscuro."""
    s = 3
    w, h = 2 * r + 30, int(2 * r + r * 0.8 + 30)
    im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx, cy = w / 2, r + 15
    d.ellipse([(cx - r) * s, (cy - r) * s, (cx + r) * s, (cy + r) * s], fill=ROJO)
    d.polygon([((cx - r * 0.6) * s, (cy + r * 0.72) * s), ((cx + r * 0.6) * s, (cy + r * 0.72) * s),
               (cx * s, (h - 6) * s)], fill=ROJO)
    ri = r * 0.86
    d.ellipse([(cx - ri) * s, (cy - ri) * s, (cx + ri) * s, (cy + ri) * s], fill=(20, 18, 20))
    im = im.resize((w, h), Image.LANCZOS)
    e = emblema.copy()
    esc = ri * 1.5 / max(e.size)
    e = e.resize((int(e.width * esc), int(e.height * esc)), Image.LANCZOS)
    im.alpha_composite(e, (int(cx - e.width / 2), int(cy - e.height / 2)))
    return im


def mapa(datos, f):
    m = vu.Mapa(datos)
    alto = MAPA_Y1 - MAPA_Y0
    # dibujar() genera un cuadro W x H con el local en el centro; se recorta la franja
    # dejando el local a 62 % de su alto
    img, s = m.dibujar(0.0, 0.0, ANCHO_MAPA_M, 1.0)
    y_local = H / 2
    top = int(y_local - alto * 0.62)
    franja = img.crop((0, top, W, top + alto))
    # rótulos: Av. Lavalle a lo largo de la línea roja (al sur del local) y la ciudad
    capa = Image.new("RGBA", franja.size, (0, 0, 0, 0))
    fn = f("Montserrat-Black", 30)
    mejor = None
    for a, mn, mx in m.lavalle:
        for k in range(len(a) - 1):
            (x0, y0), (x1, y1) = a[k], a[k + 1]
            ym = (y0 + y1) / 2
            dist = abs(ym + 700)                      # ~700 m al sur del local
            if mejor is None or dist < mejor[0]:
                mejor = (dist, (x0 + x1) / 2, ym, math.degrees(math.atan2(y1 - y0, x1 - x0)))
    if mejor:
        _, x, y, ang = mejor
        if ang > 90:
            ang -= 180
        if ang < -90:
            ang += 180
        lab = Image.new("RGBA", (int(fn.getlength("AV. LAVALLE")) + 30, 50), (0, 0, 0, 0))
        ImageDraw.Draw(lab).text((lab.width / 2, 25), "AV. LAVALLE", font=fn, fill=(255, 90, 90),
                                 anchor="mm", stroke_width=6, stroke_fill=vu.FONDO)
        lab = lab.rotate(ang, resample=Image.BICUBIC, expand=True)
        px, py = W / 2 + x * s + 44, alto * 0.62 - y * s
        capa.alpha_composite(lab, (int(px - lab.width / 2 + lab.width * 0.5), int(py - lab.height / 2)))
    fc = f("Montserrat-Black", 46)
    t = "P O S A D A S"
    ImageDraw.Draw(capa).text((70, alto * 0.80), t, font=fc, fill=(150, 150, 160),
                              anchor="lm", stroke_width=6, stroke_fill=vu.FONDO)
    franja.alpha_composite(capa)
    # bordes que se funden en el negro
    a = np.ones((alto, W), np.float32)
    f_ = 170
    a[:f_] = np.linspace(0, 1, f_)[:, None] ** 1.3
    a[-f_:] = np.linspace(1, 0, f_)[:, None] ** 1.3
    franja.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    return franja, (W / 2, alto * 0.62)


def fondo():
    img = Image.new("RGBA", (W, H), NEGRO + (255,))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((xx - W / 2) / (W * 0.9)) ** 2 + ((yy - 1050) / 700) ** 2)) * 0.35
    capa = np.zeros((H, W, 4), np.uint8)
    capa[..., :3] = (120, 0, 12)
    capa[..., 3] = (g * 255).astype(np.uint8)
    img.alpha_composite(Image.fromarray(capa, "RGBA"))
    return img


def historia(datos, emblema, logo, f, salida):
    img = fondo()
    franja, (lx, ly) = mapa(datos, f)
    img.alpha_composite(franja, (0, MAPA_Y0))
    # pulso alrededor del local y marcador
    capa = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(capa)
    py = MAPA_Y0 + ly
    for r, a in ((95, 60), (60, 110)):
        d.ellipse([lx - r, py - r * 0.42, lx + r, py + r * 0.42], outline=ROJO + (a,), width=5)
    d.ellipse([lx - 11, py - 5, lx + 11, py + 7], fill=ROJO)
    img.alpha_composite(capa)
    mk = marcador(emblema)
    sm, pad = sombra(mk, 14, 170, (0, 12))
    img.alpha_composite(sm, (int(lx - mk.width / 2 - pad), int(py - mk.height - pad + 4)))

    # textos de arriba
    centrado(img, kicker(f, "NUESTRA UBICACIÓN"), W / 2, 300, con_sombra=False)
    t1 = texto(ajustar(f, "Montserrat-Black", "¿DÓNDE", 150, W - 140), "¿DÓNDE", BLANCO)
    t2 = texto(ajustar(f, "Montserrat-Black", "ESTAMOS?", 150, W - 120), "ESTAMOS?", ROJO)
    centrado(img, t1, W / 2, 425, radio=12, alfa=200)
    centrado(img, t2, W / 2, 560, radio=12, alfa=200)

    # dirección abajo
    centrado(img, texto(f("Montserrat-ExtraBold", 44), "TE ESPERAMOS EN", BLANCO), W / 2, 1520,
             con_sombra=False)
    fd = ajustar(f, "Montserrat-Black", "LAVALLE 3288", 112, W - 230)
    dir_ = texto(fd, "LAVALLE 3288", BLANCO)
    pi = pin_icono(34)
    fila = Image.new("RGBA", (pi.width + 26 + dir_.width, max(pi.height, dir_.height)), (0, 0, 0, 0))
    fila.alpha_composite(pi, (0, (fila.height - pi.height) // 2))
    fila.alpha_composite(dir_, (pi.width + 26, (fila.height - dir_.height) // 2))
    centrado(img, fila, W / 2, 1625, radio=10, alfa=160)
    centrado(img, texto(f("Montserrat-SemiBold", 36), "POSADAS · MISIONES", GRIS), W / 2, 1720,
             con_sombra=False)
    # logo chico al pie (queda arriba de la barra de respuesta)
    lw = 230
    lg = logo.resize((lw, round(logo.height * lw / logo.width)), Image.LANCZOS)
    img.alpha_composite(lg, (int(W / 2 - lw / 2), 1772))
    ImageDraw.Draw(img).text((W - 24, MAPA_Y1 - 40), "Mapa: © colaboradores de OpenStreetMap",
                             font=f("Montserrat-SemiBold", 16), fill=(110, 110, 120), anchor="rm")
    img.convert("RGB").save(f"{salida}/rabbit_historia_ubicacion.png")


def portada_destacado(f, salida):
    """Portada para el destacado: ícono centrado dentro del círculo que muestra Instagram."""
    img = fondo()
    d = ImageDraw.Draw(img)
    cx, cy, r = W / 2, H / 2, 300
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=ROJO)
    pi = pin_icono(110, BLANCO)
    # el agujero del pin en rojo para que se lea sobre el círculo
    a = ImageDraw.Draw(pi)
    a.ellipse([110 * 0.6, 110 * 0.6, 110 * 1.4, 110 * 1.4], fill=ROJO)
    img.alpha_composite(pi, (int(cx - pi.width / 2), int(cy - pi.height / 2 - 20)))
    centrado(img, texto(f("Montserrat-Black", 70), "UBICACIÓN", BLANCO), W / 2, cy + r + 110,
             con_sombra=False)
    img.convert("RGB").save(f"{salida}/rabbit_destacado_ubicacion.png")


def main():
    datos, emblema_p, logo_p, fuentes, salida = sys.argv[1:6]
    f = F(fuentes)
    emblema = Image.open(emblema_p).convert("RGBA")
    logo = Image.open(logo_p).convert("RGBA")
    historia(datos, emblema, logo, f, salida)
    portada_destacado(f, salida)


if __name__ == "__main__":
    main()
