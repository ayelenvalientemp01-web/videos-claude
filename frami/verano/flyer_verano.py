"""Horario de verano de FRAMI: historia animada (1080x1920, 9 s) + versiones fijas
(historia 1080x1920 y feed 1080x1350).

Cambia la tarde: 18 a 21 hs (es la noticia, va en grande). La mañana se mantiene: 9 a 12 hs.
La foto de la oficina va nítida arriba (respetando la orientación EXIF) y se funde en el azul
de FRAMI; título sobre la foto; "18 a 21 hs" gigante con un sol detrás y la etiqueta NUEVO;
la mañana en una píldora de vidrio; contacto con íconos. Sin logo.

Uso: python3 flyer_verano.py <foto_oficina.jpg> <dir_fuentes> <dir_salida>
(dir_fuentes: Poppins-*.ttf y DancingScript-Bold.ttf)
"""
import math
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageEnhance

AZUL = (8, 8, 96)
AZUL_2 = (22, 30, 130)
ROJO = (232, 0, 61)
AMARILLO = (245, 196, 0)
BLANCO = (255, 255, 255)
CELESTE = (178, 194, 255)
FPS = 30
DUR = 9.0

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
        k = (nombre, int(tam))
        if k not in self.c:
            archivo = "DancingScript-Bold.ttf" if nombre == "Script" else f"Poppins-{nombre}.ttf"
            self.c[k] = ImageFont.truetype(f"{self.d}/{archivo}", int(tam))
        return self.c[k]


def sombra(capa, radio=14, alfa=170, offset=(0, 10)):
    pad = radio * 3
    out = Image.new("RGBA", (capa.width + 2 * pad, capa.height + 2 * pad), (0, 0, 0, 0))
    s = Image.new("RGBA", capa.size, (0, 0, 30, 0))
    s.putalpha(capa.getchannel("A").point(lambda v: v * alfa // 255))
    out.alpha_composite(s, (pad + offset[0], pad + offset[1]))
    out = out.filter(ImageFilter.GaussianBlur(radio))
    out.alpha_composite(capa, (pad, pad))
    return out, pad


def pegar(base, capa, x, y, alfa=1.0, dy=0.0, dx=0.0, esc=1.0, centro=False, con_sombra=True):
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
    base.alpha_composite(capa, (int(x - pad + dx), int(y + dy - pad)))


def texto(fn, t, color):
    l, tp, r, b = fn.getbbox(t)
    im = Image.new("RGBA", (r - l + 10, b - tp + 10), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((5 - l, 5 - tp), t, font=fn, fill=color)
    return im


# ----------------------------------------------------------------- piezas
def fondo(foto, W, H, alto_foto, foco_y=0.45):
    """Foto nítida arriba (alto_foto) que se funde en un degradé azul."""
    y = np.linspace(0, 1, H)[:, None, None]
    base = np.array(AZUL_2, np.float32) * (1 - y) * 0.4 + np.array(AZUL, np.float32) * (0.6 + 0.4 * y)
    img = Image.fromarray(np.broadcast_to(base, (H, W, 3)).astype(np.uint8)).convert("RGBA")
    esc = max(W / foto.width, alto_foto / foto.height)
    f = foto.resize((round(foto.width * esc), round(foto.height * esc)), Image.LANCZOS)
    x0 = (f.width - W) // 2
    y0 = int(min(max(foco_y * f.height - alto_foto / 2, 0), f.height - alto_foto))
    f = f.crop((x0, y0, x0 + W, y0 + alto_foto)).convert("RGBA")
    a = np.ones((alto_foto, W), np.float32)
    ini = int(alto_foto * 0.68)
    a[ini:] = np.linspace(1, 0, alto_foto - ini)[:, None] ** 1.5
    f.putalpha(Image.fromarray((a * 255).astype(np.uint8)))
    img.alpha_composite(f)
    # velo azul suave arriba (para el título) y en general
    v = np.zeros((H, W, 4), np.uint8)
    v[..., :3] = AZUL
    yy = np.arange(H, dtype=np.float32)
    v[..., 3] = (np.clip(165 - 150 * yy / alto_foto, 55, 165) +
                 70 * np.clip((yy - alto_foto * 0.6) / (alto_foto * 0.4), 0, 1)
                 ).astype(np.uint8)[:, None]
    img.alpha_composite(Image.fromarray(v, "RGBA"))
    return img


def sol(r, giro=0.0, rayos=True, color=AMARILLO, disco=True):
    s = 3
    d_ = int(r * 3.0)
    im = Image.new("RGBA", (d_ * s, d_ * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = d_ * s / 2
    if rayos:
        for i in range(16):
            a = math.radians(i * 22.5 + giro)
            r0, r1 = r * 1.16 * s, r * (1.46 if i % 2 else 1.32) * s
            d.line([(c + r0 * math.cos(a), c + r0 * math.sin(a)),
                    (c + r1 * math.cos(a), c + r1 * math.sin(a))], fill=color + (220,),
                   width=int(r * 0.07 * s))
    if disco:
        d.ellipse([c - r * s, c - r * s, c + r * s, c + r * s], fill=color + (255,))
    else:
        d.ellipse([c - r * s, c - r * s, c + r * s, c + r * s], outline=color + (200,),
                  width=int(r * 0.035 * s))
    return im.resize((d_, d_), Image.LANCZOS)


def pildora(f, t, tam, relleno, color, borde=None, icono_sol=False):
    fn = f("Bold", tam)
    extra = int(tam * 1.3) if icono_sol else 0
    w, h = int(fn.getlength(t)) + 64 + extra, int(tam * 2.1)
    im = Image.new("RGBA", (w * 3, h * 3), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, w * 3 - 1, h * 3 - 1], radius=h * 3 // 2,
                                         fill=relleno, outline=borde, width=6 if borde else 0)
    im = im.resize((w, h), Image.LANCZOS)
    if icono_sol:
        s_ = sol(int(tam * 0.3), rayos=True, color=color)
        im.alpha_composite(s_, (int(30 - s_.width / 2 + tam * 0.5), int(h / 2 - s_.height / 2)))
    ImageDraw.Draw(im).text((32 + extra + (w - 64 - extra) / 2, h / 2), t, font=fn, fill=color,
                            anchor="mm")
    return im


def etiqueta_nuevo(f, tam):
    im = pildora(f, "NUEVO", tam, ROJO, BLANCO)
    return im.rotate(8, resample=Image.BICUBIC, expand=True)


def icono(tipo, r=22, color=AMARILLO):
    s = 3
    im = Image.new("RGBA", (r * 2 * s, int(r * 2.4) * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    c = r * s
    if tipo == "tel":
        d.rounded_rectangle([c - r * 0.55 * s, s * 2, c + r * 0.55 * s, 2 * c + r * 0.2 * s],
                            radius=int(r * 0.2 * s), outline=color, width=int(r * 0.15 * s))
        d.line([(c - r * 0.18 * s, 2 * c - r * 0.1 * s), (c + r * 0.18 * s, 2 * c - r * 0.1 * s)],
               fill=color, width=int(r * 0.12 * s))
    else:
        d.ellipse([s * 2, s * 2, 2 * c - s * 2, 2 * c - s * 2], fill=color)
        d.polygon([(c - r * 0.75 * s, c + r * 0.55 * s), (c + r * 0.75 * s, c + r * 0.55 * s),
                   (c, int(r * 2.35 * s))], fill=color)
        d.ellipse([c - r * 0.38 * s, c - r * 0.38 * s, c + r * 0.38 * s, c + r * 0.38 * s], fill=AZUL)
    return im.resize((r * 2, int(r * 2.4)), Image.LANCZOS)


def vidrio(base, caja, radio):
    x0, y0, x1, y1 = (int(v) for v in caja)
    fondo_ = base.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(20))
    m = Image.new("L", fondo_.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, fondo_.width - 1, fondo_.height - 1], radius=radio,
                                        fill=255)
    base.paste(fondo_, (x0, y0), m)
    capa = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ImageDraw.Draw(capa).rounded_rectangle([x0, y0, x1, y1], radius=radio,
                                           fill=(255, 255, 255, 34),
                                           outline=(255, 255, 255, 120), width=2)
    base.alpha_composite(capa)


# ----------------------------------------------------------------- composición
def cuadro(base_fondo, f, W, H, t, L):
    k = L["k"]
    img = base_fondo.copy()
    cx = W / 2

    # etiqueta superior y título sobre la foto
    u = (t - 0.15) / 0.45
    pegar(img, pildora(f, "HORARIO DE VERANO", 30 * k, AMARILLO, AZUL, icono_sol=True), cx,
          L["etq"], eo(u), dy=30 * (1 - eo(u)), centro=True)
    u = (t - 0.45) / 0.5
    pegar(img, texto(f("ExtraBold", 104 * k), "Nuevo horario", BLANCO), cx, L["t1"], eo(u),
          dy=40 * (1 - eo(u)), centro=True)
    u = (t - 0.65) / 0.5
    pegar(img, texto(f("Script", 140 * k), "de verano", AMARILLO), cx, L["t2"], eo(u),
          dy=40 * (1 - eo(u)), centro=True)

    # bloque protagonista: la tarde
    u = (t - 1.1) / 0.6
    s_ = sol(int(200 * k), giro=t * 10, disco=False)
    pegar(img, s_, cx, L["hero"] - 10 * k, eo(u) * 0.45, esc=0.7 + 0.3 * eo(u), centro=True,
          con_sombra=False)
    pegar(img, texto(f("SemiBold", 40 * k), "POR LA TARDE", CELESTE), cx, L["hero"] - 150 * k,
          eo((t - 1.2) / 0.4), centro=True, con_sombra=False)
    u = (t - 1.35) / 0.5
    hero = texto(f("ExtraBold", 190 * k), "18 a 21 hs", AMARILLO)
    pegar(img, hero, cx, L["hero"] + 20 * k, eo(u), esc=0.85 + 0.15 * eback(u), centro=True)
    u = (t - 1.9) / 0.4
    nv = etiqueta_nuevo(f, 32 * k)
    pegar(img, nv, cx + hero.width / 2 - nv.width * 0.35, L["hero"] - 95 * k, eo(u),
          esc=0.5 + 0.5 * eback(u), centro=True)

    # la mañana (se mantiene) en una píldora de vidrio
    u = eo((t - 2.3) / 0.5)
    if u > 0:
        pw, ph = int(860 * k), int(124 * k)
        x0, y0 = cx - pw / 2, L["manana"] + 30 * (1 - u)
        capa = img.copy()
        vidrio(capa, (x0, y0, x0 + pw, y0 + ph), ph // 2)
        d = ImageDraw.Draw(capa)
        # "POR LA MAÑANA  de 9:00 hs a 12:00 hs", centrado en la píldora
        f1, f2 = f("SemiBold", 30 * k), f("ExtraBold", 44 * k)
        t1, t2 = "POR LA MAÑANA", "de 9:00 hs a 12:00 hs"
        sep = 24 * k
        tw = f1.getlength(t1) + sep + f2.getlength(t2)
        xi = x0 + (pw - tw) / 2
        d.text((xi, y0 + ph / 2), t1, font=f1, fill=CELESTE, anchor="lm")
        d.text((xi + f1.getlength(t1) + sep, y0 + ph / 2), t2, font=f2, fill=BLANCO, anchor="lm")
        img = Image.blend(img, capa, u)

    # contacto
    for i, (tipo, txt) in enumerate((("tel", TELEFONO), ("pin", DIRECCION))):
        u = (t - 2.8 - i * 0.2) / 0.45
        fn = f("SemiBold", 34 * k)
        ic = icono(tipo, int(20 * k))
        tw = ic.width + 18 * k + fn.getlength(txt)
        x0 = cx - tw / 2
        y = L["contacto"] + i * 70 * k
        pegar(img, ic, x0, y, eo(u), dy=20 * (1 - eo(u)), con_sombra=False)
        pegar(img, texto(fn, txt, BLANCO), x0 + ic.width + 18 * k, y + 4 * k, eo(u),
              dy=20 * (1 - eo(u)), con_sombra=False)
    pegar(img, texto(f("Medium", 30 * k), USUARIO, CELESTE), cx, L["usuario"], eo((t - 3.3) / 0.5),
          centro=True, con_sombra=False)
    return img


LAYOUT_HISTORIA = dict(k=1.0, alto_foto=1180, foco=0.47, etq=290, t1=410, t2=540, hero=1170,
                       manana=1370, contacto=1560, usuario=1710)
LAYOUT_FEED = dict(k=0.8, alto_foto=820, foco=0.5, etq=70, t1=170, t2=275, hero=830,
                   manana=990, contacto=1150, usuario=1290)


def preparar(foto_p):
    foto = ImageOps.exif_transpose(Image.open(foto_p)).convert("RGB")   # respeta la orientación
    foto = ImageEnhance.Contrast(foto).enhance(1.05)
    return ImageEnhance.Color(foto).enhance(1.05)


def main():
    foto_p, fuentes, salida = sys.argv[1:4]
    f = F(fuentes)
    foto = preparar(foto_p)
    fh = fondo(foto, 1080, 1920, LAYOUT_HISTORIA["alto_foto"], LAYOUT_HISTORIA["foco"])
    ff = fondo(foto, 1080, 1350, LAYOUT_FEED["alto_foto"], LAYOUT_FEED["foco"])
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
