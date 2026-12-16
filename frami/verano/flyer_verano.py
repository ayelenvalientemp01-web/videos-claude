"""Horario de verano de FRAMI: historia animada (1080x1920, 9 s) + versiones fijas
(historia 1080x1920 y feed 1080x1350).

Cambia la tarde: 18:00 a 21:00 hs. La mañana se mantiene: 9:00 a 12:00 hs.
Fondo: foto de la oficina desenfocada y teñida de azul; sol amarillo, título con cursiva,
tarjeta de vidrio con las dos franjas (la nueva destacada) y contacto con íconos. Sin logo.

Uso: python3 flyer_verano.py <foto_oficina.jpg> <dir_fuentes> <dir_salida>
(dir_fuentes: Poppins-*.ttf y DancingScript-Bold.ttf)
"""
import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AZUL = (8, 8, 96)
AZUL_2 = (24, 34, 150)
ROJO = (232, 0, 61)
AMARILLO = (245, 196, 0)
BLANCO = (255, 255, 255)
CELESTE = (175, 192, 255)
FPS = 30
DUR = 9.0

MANANA = "9:00 a 12:00 hs"
TARDE = "18:00 a 21:00 hs"
TELEFONO = "3764 886646"
DIRECCION = "Las Rosas 10976 · Itaembé Guazú"
USUARIO = "@frami.productoresasesores"


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def eo(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def eback(x, s=1.6):
    x = clamp(x)
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


class F:
    def __init__(self, d):
        self.d, self.c = d, {}

    def __call__(self, nombre, tam):
        k = (nombre, tam)
        if k not in self.c:
            archivo = "DancingScript-Bold.ttf" if nombre == "Script" else f"Poppins-{nombre}.ttf"
            self.c[k] = ImageFont.truetype(f"{self.d}/{archivo}", tam)
        return self.c[k]


def sombra(capa, radio=14, alfa=160, offset=(0, 10)):
    pad = radio * 3
    out = Image.new("RGBA", (capa.width + 2 * pad, capa.height + 2 * pad), (0, 0, 0, 0))
    s = Image.new("RGBA", capa.size, (0, 0, 30, 0))
    s.putalpha(capa.getchannel("A").point(lambda v: v * alfa // 255))
    out.alpha_composite(s, (pad + offset[0], pad + offset[1]))
    out = out.filter(ImageFilter.GaussianBlur(radio))
    out.alpha_composite(capa, (pad, pad))
    return out, pad


def pegar(base, capa, x, y, alfa=1.0, dy=0.0, esc=1.0, centro=False, con_sombra=True):
    """Pega 'capa' con su esquina (o centro) en (x, y), con alfa, desplazamiento y escala."""
    if alfa <= 0.01 or esc <= 0.01:
        return
    if abs(esc - 1) > 1e-3:
        capa = capa.resize((max(1, int(capa.width * esc)), max(1, int(capa.height * esc))),
                           Image.BICUBIC)
    pad = 0
    if con_sombra:
        capa, pad = sombra(capa)
    if alfa < 0.999:
        capa = capa.copy()
        capa.putalpha(capa.getchannel("A").point(lambda v: int(v * alfa)))
    if centro:
        x, y = x - capa.width / 2 + pad, y - capa.height / 2 + pad
    base.alpha_composite(capa, (int(x - pad), int(y + dy - pad)))


# ----------------------------------------------------------------- piezas
def fondo(foto, W, H):
    esc = max(W / foto.width, H / foto.height)
    f = foto.resize((round(foto.width * esc), round(foto.height * esc)), Image.LANCZOS)
    x0, y0 = (f.width - W) // 2, int((f.height - H) * 0.55)
    f = f.crop((x0, y0, x0 + W, y0 + H)).filter(ImageFilter.GaussianBlur(2.5)).convert("RGBA")
    y = np.linspace(0, 1, H)[:, None]
    a = (115 + 105 * y ** 1.3)                 # se ve la oficina arriba, más oscuro abajo
    velo = np.zeros((H, W, 4), np.uint8)
    velo[..., :3] = AZUL
    velo[..., 3] = np.broadcast_to(a, (H, W)).astype(np.uint8)
    f.alpha_composite(Image.fromarray(velo, "RGBA"))
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    g = np.exp(-(((xx - W * 0.82) / (W * 0.5)) ** 2 + ((yy - H * 0.12) / (H * 0.18)) ** 2)) * 0.35
    luz = np.zeros((H, W, 4), np.uint8)
    luz[..., :3] = (255, 190, 60)
    luz[..., 3] = (g * 255).astype(np.uint8)
    f.alpha_composite(Image.fromarray(luz, "RGBA"))
    return f


def sol(r, giro=0.0):
    s = 3
    d_ = int(r * 2.9)
    im = Image.new("RGBA", (d_ * s, d_ * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = d_ * s / 2
    for i in range(12):
        a = math.radians(i * 30 + giro)
        r0, r1 = r * 1.22 * s, r * (1.42 if i % 2 else 1.32) * s
        d.line([(c + r0 * math.cos(a), c + r0 * math.sin(a)),
                (c + r1 * math.cos(a), c + r1 * math.sin(a))], fill=AMARILLO, width=int(r * 0.13 * s))
    d.ellipse([c - r * s, c - r * s, c + r * s, c + r * s], fill=AMARILLO)
    return im.resize((d_, d_), Image.LANCZOS)


def etiqueta(f, tam=30):
    fn = f("Bold", tam)
    t = "HORARIO DE VERANO"
    w, h = int(fn.getlength(t)) + 70, int(tam * 2.1)
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=h, fill=AMARILLO)
    im = im.resize((w, h), Image.LANCZOS)
    ImageDraw.Draw(im).text((w / 2, h / 2), t, font=fn, fill=AZUL, anchor="mm")
    return im


def texto(fn, t, color):
    l, tp, r, b = fn.getbbox(t)
    im = Image.new("RGBA", (r - l + 10, b - tp + 10), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((5 - l, 5 - tp), t, font=fn, fill=color)
    return im


def chip(f, t, relleno, borde=None, color=BLANCO, tam=26):
    fn = f("Bold", tam)
    w, h = int(fn.getlength(t)) + 44, int(tam * 1.9)
    im = Image.new("RGBA", (w * 2, h * 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * 2 - 1, h * 2 - 1], radius=h, fill=relleno,
                                         outline=borde, width=4 if borde else 0)
    im = im.resize((w, h), Image.LANCZOS)
    ImageDraw.Draw(im).text((w / 2, h / 2), t, font=fn, fill=color, anchor="mm")
    return im


def vidrio(base, caja, radio=46):
    x0, y0, x1, y1 = (int(v) for v in caja)
    fondo_ = base.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(22))
    m = Image.new("L", fondo_.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, fondo_.width - 1, fondo_.height - 1], radius=radio,
                                        fill=255)
    base.paste(fondo_, (x0, y0), m)
    capa = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(capa).rounded_rectangle([x0, y0, x1, y1], radius=radio,
                                           fill=(255, 255, 255, 30),
                                           outline=(255, 255, 255, 110), width=2)
    base.alpha_composite(capa)


def icono(tipo, r=24, color=AMARILLO):
    s = 3
    im = Image.new("RGBA", (r * 2 * s, int(r * 2.4) * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = r * s
    if tipo == "reloj":
        d.ellipse([s * 2, s * 2, 2 * c - s * 2, 2 * c - s * 2], outline=color, width=int(r * 0.16 * s))
        d.line([(c, c), (c, c - r * 0.55 * s)], fill=color, width=int(r * 0.15 * s))
        d.line([(c, c), (c + r * 0.4 * s, c + r * 0.2 * s)], fill=color, width=int(r * 0.15 * s))
    elif tipo == "tel":
        d.rounded_rectangle([c - r * 0.55 * s, s * 2, c + r * 0.55 * s, 2 * c + r * 0.2 * s],
                            radius=int(r * 0.2 * s), outline=color, width=int(r * 0.15 * s))
        d.line([(c - r * 0.18 * s, 2 * c - r * 0.1 * s), (c + r * 0.18 * s, 2 * c - r * 0.1 * s)],
               fill=color, width=int(r * 0.12 * s))
    else:   # pin
        d.ellipse([s * 2, s * 2, 2 * c - s * 2, 2 * c - s * 2], fill=color)
        d.polygon([(c - r * 0.75 * s, c + r * 0.55 * s), (c + r * 0.75 * s, c + r * 0.55 * s),
                   (c, int(r * 2.35 * s))], fill=color)
        d.ellipse([c - r * 0.38 * s, c - r * 0.38 * s, c + r * 0.38 * s, c + r * 0.38 * s], fill=AZUL)
    return im.resize((r * 2, int(r * 2.4)), Image.LANCZOS)


# ----------------------------------------------------------------- composición
def cuadro(base_fondo, f, W, H, t, L):
    """Un cuadro en el tiempo t (t >= DUR = todo visible). L: diccionario de posiciones."""
    k = L["k"]
    img = base_fondo.copy()
    # sol (gira despacio) y etiqueta
    u = (t - 0.1) / 0.6
    pegar(img, sol(int(52 * k), giro=t * 12), L["sol"][0], L["sol"][1], eo(u), esc=0.6 + 0.4 * eback(u),
          centro=True, con_sombra=False)
    pegar(img, etiqueta(f, int(30 * k)), W / 2, L["etq"], eo((t - 0.3) / 0.4),
          dy=30 * (1 - eo((t - 0.3) / 0.4)), centro=True)
    # título
    t1 = texto(f("ExtraBold", int(96 * k)), "Nuevo horario", BLANCO)
    t2 = texto(f("Script", int(132 * k)), "de verano", AMARILLO)
    u = (t - 0.55) / 0.5
    pegar(img, t1, W / 2, L["t1"], eo(u), dy=40 * (1 - eo(u)), centro=True)
    u = (t - 0.75) / 0.5
    pegar(img, t2, W / 2, L["t2"], eo(u), dy=40 * (1 - eo(u)), centro=True)
    # tarjeta de vidrio
    m = int(70 * k)
    x0, y0, x1, y1 = m, L["card"][0], W - m, L["card"][1]
    u = eo((t - 1.1) / 0.5)
    if u > 0:
        capa = img.copy()
        vidrio(capa, (x0, y0 + 40 * (1 - u), x1, y1 + 40 * (1 - u)))
        img = Image.blend(img, capa, u)
    filas = [("MAÑANA", MANANA, BLANCO, chip(f, "Se mantiene", (255, 255, 255, 0),
                                              (255, 255, 255, 170), tam=int(24 * k))),
             ("TARDE", TARDE, AMARILLO, chip(f, "NUEVO", ROJO, tam=int(26 * k)))]
    alto_fila = (y1 - y0) / 2
    for i, (lab, hora, col, ch) in enumerate(filas):
        yf = y0 + alto_fila * i
        u = (t - 1.45 - i * 0.35) / 0.45
        dx = -60 * (1 - eo(u))
        pegar(img, icono("reloj", int(26 * k), CELESTE if i == 0 else AMARILLO),
              x0 + 52 * k + dx, yf + alto_fila * 0.5 - 30 * k, eo(u), con_sombra=False)
        pegar(img, texto(f("SemiBold", int(28 * k)), lab, CELESTE), x0 + 124 * k + dx,
              yf + alto_fila * 0.5 - 62 * k, eo(u), con_sombra=False)
        pegar(img, texto(f("ExtraBold", int(62 * k)), hora, col), x0 + 120 * k + dx,
              yf + alto_fila * 0.5 - 18 * k, eo(u), con_sombra=False)
        uc = (t - 1.9 - i * 0.35) / 0.4
        pegar(img, ch, x1 - 44 * k - ch.width, yf + alto_fila * 0.5 - 50 * k, eo(uc),
              esc=0.6 + 0.4 * eback(uc), centro=False, con_sombra=False)
    # separador entre filas
    us = eo((t - 1.7) / 0.5)
    if us > 0:
        ym = y0 + alto_fila
        ImageDraw.Draw(img).line([(x0 + 50 * k, ym), (x0 + 50 * k + (x1 - x0 - 100 * k) * us, ym)],
                                 fill=(255, 255, 255, 70), width=2)
    # contacto
    for i, (tipo, txt) in enumerate((("tel", TELEFONO), ("pin", DIRECCION))):
        u = (t - 2.6 - i * 0.2) / 0.45
        y = L["contacto"] + i * 78 * k
        pegar(img, icono(tipo, int(20 * k)), m + 18 * k, y, eo(u), dy=20 * (1 - eo(u)),
              con_sombra=False)
        pegar(img, texto(f("SemiBold", int(36 * k)), txt, BLANCO), m + 80 * k, y + 2 * k, eo(u),
              dy=20 * (1 - eo(u)))
    pegar(img, texto(f("Medium", int(30 * k)), USUARIO, CELESTE), W / 2, L["usuario"],
          eo((t - 3.1) / 0.5), centro=True, con_sombra=False)
    # brillo que recorre la franja nueva para llamar la atención (solo en el video)
    return img


LAYOUT_HISTORIA = dict(k=1.0, sol=(540, 330), etq=470, t1=590, t2=715, card=(830, 1330),
                       contacto=1420, usuario=1640)
LAYOUT_FEED = dict(k=0.82, sol=(540, 95), etq=200, t1=300, t2=405, card=(490, 900),
                   contacto=965, usuario=1250)


def main():
    foto_p, fuentes, salida = sys.argv[1:4]
    f = F(fuentes)
    foto = Image.open(foto_p).convert("RGB")
    fh = fondo(foto, 1080, 1920)
    ff = fondo(foto, 1080, 1350)
    cuadro(fh, f, 1080, 1920, 99, LAYOUT_HISTORIA).convert("RGB").save(
        f"{salida}/frami_horario_verano_historia.png")
    cuadro(ff, f, 1080, 1350, 99, LAYOUT_FEED).convert("RGB").save(
        f"{salida}/frami_horario_verano_feed.png")
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920",
         "-r", str(FPS), "-i", "-", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo",
         "-shortest", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-movflags", "+faststart",
         f"{salida}/frami_horario_verano_historia.mp4"], stdin=subprocess.PIPE)
    for i in range(int(DUR * FPS)):
        enc.stdin.write(cuadro(fh, f, 1080, 1920, i / FPS, LAYOUT_HISTORIA).convert("RGB").tobytes())
    enc.stdin.close()
    enc.wait()
    print("Listo")


if __name__ == "__main__":
    main()
