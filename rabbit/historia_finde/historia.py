"""Historia de Instagram "Finde modo ON en Rabbit" sobre el video del salón.

Uso: python3 historia.py <video_sdr_1080x1920.mp4> <video_original.mov (audio)> <salida.mp4> [t_preview]
"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

VID, ORIG, SALIDA = sys.argv[1:4]
PREVIEW = float(sys.argv[4]) if len(sys.argv) > 4 else None
AQUI = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
ROJO, VERDE, BLANCO, GRIS = (255, 26, 26), (31, 191, 74), (255, 255, 255), (120, 120, 120)

def fredoka(t, peso=700, ancho=100):
    f = ImageFont.truetype(f"{AQUI}/Fredoka.ttf", t); f.set_variation_by_axes([peso, ancho]); return f
def mont(t, peso=700):
    f = ImageFont.truetype(f"{AQUI}/Montserrat.ttf", t); f.set_variation_by_axes([peso]); return f

def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def back(x):
    x = min(max(x, 0), 1); c1, c3 = 1.70158, 2.70158; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

def capa(fn):
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fn(ImageDraw.Draw(c), c); return c
def sombra(c, r=22, op=0.6):
    a = c.getchannel("A").filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * op))
    s = Image.new("RGBA", c.size, (0, 0, 0, 0)); s.putalpha(a); return Image.alpha_composite(s, c)
def centrado(d, txt, f, y, col, x=None):
    tw = d.textlength(txt, font=f); d.text(((W - tw) / 2 if x is None else x, y), txt, font=f, fill=col); return tw

F_BIG = fredoka(300, 700, 75)
_d = ImageDraw.Draw(Image.new("L", (1, 1)))
_bb = _d.textbbox((0, 0), "FINDE", font=F_BIG)      # alto de mayúsculas
CAP = _bb[3] - _bb[1]; PASO = int(CAP * 1.12)
_anchos = [_d.textlength(t, font=F_BIG) for t in ("FINDE", "MODO")] + [_d.textlength("ON", font=F_BIG) + 40 + 300]
X0 = int((W - max(_anchos)) / 2)                     # bloque titular centrado
Y0 = 560 - _bb[1]
Y = [Y0, Y0 + PASO, Y0 + 2 * PASO]                   # FINDE / MODO / ON
L_FINDE = sombra(capa(lambda d, c: d.text((X0, Y[0]), "FINDE", font=F_BIG, fill=BLANCO)))
L_MODO = sombra(capa(lambda d, c: d.text((X0, Y[1]), "MODO", font=F_BIG, fill=BLANCO)))
L_ON = sombra(capa(lambda d, c: d.text((X0, Y[2]), "ON", font=F_BIG, fill=ROJO)), 20, 0.75)
ON_W = ImageDraw.Draw(Image.new("L", (1, 1))).textlength("ON", font=F_BIG)
# interruptor (al lado de ON)
SW_W, SW_H = 300, 150
SW_X, SW_Y = int(X0 + ON_W + 40), int(Y[2] + _bb[1] + CAP / 2 - SW_H / 2)

def interruptor(p):
    """p: 0 apagado → 1 encendido."""
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    col = tuple(int(GRIS[i] + (VERDE[i] - GRIS[i]) * p) for i in range(3))
    d.rounded_rectangle((SW_X, SW_Y, SW_X + SW_W, SW_Y + SW_H), SW_H // 2, fill=col + (255,))
    r = SW_H // 2 - 14; cx = SW_X + 14 + r + (SW_W - 28 - 2 * r) * p; cy = SW_Y + SW_H // 2
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=BLANCO)
    return sombra(c, 18, 0.5)

# "en Rabbit": "en" + logotipo
logo = Image.open(f"{AQUI}/rabbit_logo.png").convert("RGBA")
LW = 430; logo = logo.resize((LW, round(logo.height * LW / logo.width)), Image.LANCZOS)
F_EN = fredoka(96, 600)
def l_en(d, c):
    ew = d.textlength("en", font=F_EN); total = ew + 24 + LW; x = (W - total) / 2; y = Y[2] + _bb[1] + CAP + 70
    d.text((x, y), "en", font=F_EN, fill=BLANCO)
    c.alpha_composite(logo, (int(x + ew + 24), y - 6))
L_EN = sombra(capa(l_en), 18, 0.7)

icono = Image.open(f"{AQUI}/icono.png").convert("RGBA"); icono = icono.resize((150, round(icono.height * 150 / icono.width)), Image.LANCZOS)
def l_ico(d, c):
    d.ellipse((W / 2 - 100, 300, W / 2 + 100, 500), fill=(10, 10, 10, 235), outline=ROJO, width=6)
    c.alpha_composite(icono, (int(W / 2 - icono.width / 2 + 6), int(400 - icono.height / 2)))
L_ICO = sombra(capa(l_ico), 20, 0.5)

def l_esp(d, c):
    f = mont(58, 800); yE = Y[2] + _bb[1] + CAP + 260; tw = centrado(d, "¡LOS ESPERAMOS!", f, yE, BLANCO)
    x = (W - tw) / 2; d.rounded_rectangle((x - 110, yE + 33, x - 30, yE + 43), 5, fill=VERDE)
    d.rounded_rectangle((x + tw + 30, yE + 33, x + tw + 110, yE + 43), 5, fill=ROJO)
L_ESP = sombra(capa(l_esp), 18, 0.7)

# oscurecido general + viñeta para que el texto se lea, sin recuadros
yy, xx = np.mgrid[0:H, 0:W]
dark = 0.48 + 0.28 * np.clip(((xx - W / 2) / (W * 0.8)) ** 2 + ((yy - H * 0.5) / (H * 0.7)) ** 2, 0, 1)
OSC = Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), (dark * 255).astype(np.uint8)]), "RGBA")
LUT = [np.clip(np.round(255 * (np.linspace(0, 1, 256) ** g) * k), 0, 255).astype(np.uint8) for g, k in ((0.95, 1.0), (1.0, 0.99), (1.06, 0.95))]

def poner(base, c, t, t0, dur=0.5, dy=60, escala=False):
    p = ease((t - t0) / dur)
    if p <= 0: return
    if escala:
        s = back((t - t0) / (dur * 1.2)); s = 0.6 + 0.4 * s
        cw, ch = int(W * s), int(H * s); c = c.resize((cw, ch), Image.BICUBIC)
        cc = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cc.alpha_composite(c, ((W - cw) // 2, (H - ch) // 2)); c = cc
    else:
        off = int(dy * (1 - p))
        if off: c = c.transform(c.size, Image.AFFINE, (1, 0, 0, 0, 1, -off))
    if p < 1: c = c.copy(); c.putalpha(c.getchannel("A").point(lambda v: int(v * p)))
    base.alpha_composite(c)

def cuadro(src, t):
    a = np.asarray(src); a = np.stack([LUT[i][a[..., i]] for i in range(3)], -1)
    fr = Image.fromarray(a).convert("RGBA")
    fr.alpha_composite(OSC)
    poner(fr, L_ICO, t, 0.15, 0.5, 30)
    poner(fr, L_FINDE, t, 0.35); poner(fr, L_MODO, t, 0.6); poner(fr, L_ON, t, 0.85)
    if t >= 0.85:
        sw = interruptor(ease((t - 1.55) / 0.45)); poner(fr, sw, t, 0.95, 0.4, 0)
    poner(fr, L_EN, t, 2.05, 0.6, 40)
    poner(fr, L_ESP, t, 2.6, 0.6, 40)
    return fr.convert("RGB")

if PREVIEW is not None:
    src = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(PREVIEW), "-i", VID, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    cuadro(Image.frombytes("RGB", (W, H), src), 5.0).save(SALIDA); sys.exit()

dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", VID, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-i", ORIG, "-map", "0:v", "-map", "1:a", "-af", "afade=t=in:d=0.3,afade=t=out:st=8.6:d=0.6",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                        "-movflags", "+faststart", "-shortest", SALIDA], stdin=subprocess.PIPE)
n = 0
while True:
    b = dec.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    enc.stdin.write(cuadro(Image.frombytes("RGB", (W, H), b), n / FPS).tobytes()); n += 1
enc.stdin.close(); enc.wait(); print("listo", n, "cuadros")
