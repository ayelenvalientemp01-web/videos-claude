"""Paso 2: color, movimiento, transiciones, textos y audio del reel de cumpleaños de Rabbit.

Uso: python3 componer.py <video.mov> <dir_trabajo> <salida.mp4>
"""
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

VIDEO, TRAB, SALIDA = sys.argv[1:4]
AQUI = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 1080, 1920, 30
XF = 8                      # cuadros de fundido entre tomas
ROJO, VERDE, BLANCO = (255, 26, 26), (31, 191, 74), (255, 255, 255)
N_TOMAS = 7
FIN_SEG = 4.0               # placa final

# ---------- fuentes ----------
def mont(tam, peso):
    f = ImageFont.truetype(f"{AQUI}/fuentes/Montserrat.ttf", tam)
    f.set_variation_by_axes([peso]); return f
def play(tam, peso=600):
    f = ImageFont.truetype(f"{AQUI}/fuentes/PlayfairDisplay-Italic.ttf", tam)
    f.set_variation_by_axes([peso]); return f

# ---------- color ----------
x = np.linspace(0, 1, 256)
def curva(g, lift, gain):
    s = x + 0.10 * np.sin(2 * np.pi * x) * -1 * 0.5      # curva en S suave
    s = np.clip(s, 0, 1) ** g
    return np.clip(lift + s * (gain - lift), 0, 1)
LUT = [np.round(curva(0.97, 0.025, 1.0) * 255).astype(np.uint8),        # R cálido
       np.round(curva(1.00, 0.018, 0.985) * 255).astype(np.uint8),
       np.round(curva(1.06, 0.022, 0.94) * 255).astype(np.uint8)]       # B más bajo
yy, xx = np.mgrid[0:H, 0:W]
VIG = np.clip(1 - 0.38 * (((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H * 0.47) / (H * 0.68)) ** 2), 0.55, 1)[..., None].astype(np.float32)
rng = np.random.default_rng(3)
GRANO = [rng.normal(0, 4.0, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1) for _ in range(6)]

def grade(im, k):
    a = np.asarray(im)
    a = np.stack([LUT[c][a[..., c]] for c in range(3)], -1).astype(np.float32)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    a = lum[..., None] + (a - lum[..., None]) * 1.14                       # saturación
    a = a * VIG + GRANO[k % 6]
    return np.clip(a, 0, 255).astype(np.uint8)

def ease(t): return 1 - (1 - min(max(t, 0), 1)) ** 3
def ease_io(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)

# ---------- tomas ----------
tomas = []
for i in range(N_TOMAS):
    d = f"{TRAB}/hd{i}"; tomas.append([f"{d}/{f}" for f in sorted(os.listdir(d))])
# placa final: toma de la torta desenfocada
fin_dir = f"{TRAB}/fin"
if not os.path.isdir(fin_dir):
    os.makedirs(fin_dir)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "2.0", "-i", VIDEO, "-t", str(FIN_SEG + 0.5), "-vf",
                    "fps=30,scale=1080:1920:flags=lanczos,gblur=sigma=28,eq=brightness=-0.16:saturation=1.1", f"{fin_dir}/%04d.jpg"], check=True)
fin = [f"{fin_dir}/{f}" for f in sorted(os.listdir(fin_dir))][: int(FIN_SEG * FPS)]
tomas.append(fin)

# línea de tiempo: inicio (en cuadros) de cada toma con fundidos superpuestos
inicios = []; t = 0
for fr in tomas:
    inicios.append(t); t += len(fr) - XF
TOTAL = t + XF
seg = lambda i: inicios[i] / FPS
print("duración", TOTAL / FPS, [round(seg(i), 2) for i in range(len(tomas))])

# zoom lento por toma (empuje / alejamiento alternado)
ZOOM = [(1.00, 1.07), (1.08, 1.02), (1.00, 1.06), (1.06, 1.01), (1.02, 1.08), (1.00, 1.06), (1.07, 1.02), (1.04, 1.00)]
def cuadro_toma(i, j):
    fr = tomas[i]; j = min(j, len(fr) - 1)
    im = Image.open(fr[j]).convert("RGB")
    z0, z1 = ZOOM[i]; z = z0 + (z1 - z0) * ease_io(j / max(1, len(fr) - 1))
    if z > 1.001:
        w, h = W / z, H / z
        im = im.resize((W, H), Image.BICUBIC, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2))
    return im

# ---------- textos ----------
def texto_capa(lineas, ancho=W):
    """lineas: lista de (texto, fuente, color, alineación, x, y). Devuelve RGBA."""
    cap = Image.new("RGBA", (ancho, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cap)
    for txt, f, col, al, xx_, yy_ in lineas:
        tw = d.textlength(txt, font=f)
        px = (ancho - tw) / 2 if al == "c" else xx_
        d.text((px, yy_), txt, font=f, fill=col)
    return cap

def sombra(cap, r=18, op=0.55):
    a = cap.getchannel("A").filter(ImageFilter.GaussianBlur(r))
    s = Image.new("RGBA", cap.size, (0, 0, 0, 0)); s.putalpha(a.point(lambda v: int(v * op)))
    return Image.alpha_composite(s, cap)

def dash(d, x, y, w, col): d.rounded_rectangle((x, y, x + w, y + 9), 5, fill=col)

# T1
T1 = []
c = texto_capa([("¿Tenés algo", mont(92, 800), BLANCO, "c", 0, 1180)]); T1.append(sombra(c))
c = texto_capa([("para celebrar?", play(118, 650), BLANCO, "c", 0, 1282)]); T1.append(sombra(c))
d = ImageDraw.Draw(T1[1]); dash(d, 440, 1460, 90, VERDE); dash(d, 550, 1460, 90, ROJO)

# T2: lista escalonada
L2 = [("Cumpleaños,", mont(70, 800)), ("reuniones,", mont(70, 800)), ("cenas de fin de año", mont(70, 800)),
      ("y momentos especiales...", play(78, 600))]
T2 = []
for k, (txt, f) in enumerate(L2):
    cap = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(cap)
    y = 1100 + k * 98
    if k < 3: d.rounded_rectangle((90, y + 34, 90 + 34, y + 43), 5, fill=ROJO); d.text((146, y), txt, font=f, fill=BLANCO)
    else: d.text((90, y + 6), txt, font=f, fill=(255, 236, 214))
    T2.append(sombra(cap))

# T3
T3 = [sombra(texto_capa([("En Rabbit", play(124, 650), ROJO, "c", 0, 1130)]), 14, 0.95),
      sombra(texto_capa([("también hay lugar", mont(70, 800), BLANCO, "c", 0, 1296)])),
      sombra(texto_capa([("para tus celebraciones.", mont(70, 800), BLANCO, "c", 0, 1384)]))]

# Placa final
logo = Image.open(f"{AQUI}/logo.png").convert("RGBA")
LW = 760; logo = logo.resize((LW, round(logo.height * LW / logo.width)), Image.LANCZOS)
F1 = sombra(texto_capa([("Elegí Rabbit", play(120, 650), BLANCO, "c", 0, 1060)]))
F2 = sombra(texto_capa([("PARA TU PRÓXIMO FESTEJO", mont(48, 700), (255, 255, 255), "c", 0, 1232)]))
d = ImageDraw.Draw(F2); dash(d, 410, 1330, 120, VERDE); dash(d, 550, 1330, 120, ROJO)

def aparecer(base, cap, t, t_in, t_out, dy=40, dur=0.55):
    if t < t_in or t > t_out + 0.4: return
    a = ease((t - t_in) / dur) * (1 - ease((t - t_out) / 0.4))
    if a <= 0: return
    off = int(dy * (1 - ease((t - t_in) / dur)))
    c = cap if off == 0 else cap.transform(cap.size, Image.AFFINE, (1, 0, 0, 0, 1, -off))
    if a < 1: c = c.copy(); c.putalpha(c.getchannel("A").point(lambda v: int(v * a)))
    base.alpha_composite(c)

# degradado inferior para que los textos se lean (sin recuadros)
grad = np.zeros((H, W, 4), np.uint8)
g = np.clip((np.arange(H) - 640) / 640, 0, 1) ** 1.15 * 222
grad[..., 3] = g[:, None].astype(np.uint8); GRAD = Image.fromarray(grad, "RGBA")

# ventanas de texto (segundos)
t1 = (0.35, seg(1) + 0.9)
t2 = (seg(2) + 0.2, seg(4) - 0.2)
t3 = (seg(4) + 0.25, seg(7) - 0.15)
tf = seg(7) + 0.2

# ---------- render ----------
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                       "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", f"{TRAB}/video.mp4"],
                      stdin=subprocess.PIPE)
for n in range(TOTAL):
    t = n / FPS
    act = [i for i in range(len(tomas)) if inicios[i] <= n < inicios[i] + len(tomas[i])]
    if len(act) == 1:
        i = act[0]; fr = cuadro_toma(i, n - inicios[i])
    else:
        a, b = act[0], act[1]; m = ease_io((n - inicios[b] + 1) / (XF + 1))
        fr = Image.blend(cuadro_toma(a, n - inicios[a]), cuadro_toma(b, n - inicios[b]), m)
    en_fin = n >= inicios[7]
    fr = Image.fromarray(grade(fr, n)).convert("RGBA")
    # fundido de entrada
    if n < 8: fr = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), fr, n / 8)
    ga = 1.0
    if t < 0.3: ga = t / 0.3
    if en_fin: ga = 0.0
    if t1[0] - 0.3 < t < t3[1] + 0.6 or True:
        gg = GRAD if ga >= 1 else GRAD.copy()
        if 0 < ga < 1: gg.putalpha(GRAD.getchannel("A").point(lambda v: int(v * ga)))
        if ga > 0: fr.alpha_composite(gg)
    aparecer(fr, T1[0], t, t1[0], t1[1]); aparecer(fr, T1[1], t, t1[0] + 0.35, t1[1])
    for k, c in enumerate(T2): aparecer(fr, c, t, t2[0] + k * 0.55, t2[1], dy=30)
    aparecer(fr, T3[0], t, t3[0], t3[1]); aparecer(fr, T3[1], t, t3[0] + 0.45, t3[1]); aparecer(fr, T3[2], t, t3[0] + 0.75, t3[1])
    if en_fin:
        p = ease((t - tf) / 0.8)
        if p > 0:
            s = 0.86 + 0.14 * p; lw = int(logo.width * s); lh = int(logo.height * s)
            lg = logo.resize((lw, lh), Image.LANCZOS)
            if p < 1: lg.putalpha(lg.getchannel("A").point(lambda v: int(v * p)))
            fr.alpha_composite(lg, ((W - lw) // 2, 560 - lh // 2 + 120))
        aparecer(fr, F1, t, tf + 0.55, 999); aparecer(fr, F2, t, tf + 0.9, 999)
    # fundido de salida
    if n > TOTAL - 12: fr = Image.blend(fr, Image.new("RGBA", (W, H), (0, 0, 0, 255)), (n - (TOTAL - 12)) / 12)
    ff.stdin.write(fr.convert("RGB").tobytes())
ff.stdin.close(); ff.wait()

# ---------- audio: sonido ambiente original, limpio y nivelado ----------
dur = TOTAL / FPS
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{TRAB}/video.mp4", "-ss", "1.0", "-t", f"{dur:.3f}", "-i", VIDEO,
                "-filter_complex",
                f"[1:a]highpass=f=90,lowpass=f=12000,afftdn=nf=-30,acompressor=threshold=-20dB:ratio=3:attack=10:release=200,"
                f"loudnorm=I=-15:TP=-1.5:LRA=9,afade=t=in:d=0.4,afade=t=out:st={dur - 1.8:.3f}:d=1.8[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-movflags", "+faststart", "-shortest", SALIDA], check=True)
print("listo", SALIDA)
