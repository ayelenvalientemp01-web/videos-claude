"""Reel "Caipiriña en Rabbit": preparación con cortes rítmicos, acercamientos, textos y placa final. Sin audio
(la música se agrega desde Instagram).

Uso: python3 editar.py <dir_clips_sdr> <salida.mp4>
  dir_clips_sdr: c0..c6.mov ya pasados de HDR a SDR, 1080x1920, 30 fps.
"""
import os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

SRC, SALIDA = sys.argv[1:3]
AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = f"{AQUI}/../reel_cumple/fuentes"
W, H, FPS = 1080, 1920, 30
ROJO, VERDE, BLANCO = (255, 26, 26), (31, 191, 74), (255, 255, 255)
BEAT = 0.6                                   # pulso de los cortes (≈100 BPM), para que calce con música

# (clip, inicio, duración en el reel (pulsos), velocidad, zoom inicial, zoom final, foco x, foco y)
TOMAS = [
    ("c6", 3.6, 3, 1.0, 1.30, 1.18, 0.47, 0.42),   # gancho: el trago terminado
    ("c0", 0.2, 4, 1.0, 1.35, 1.20, 0.45, 0.50),   # machacando la lima
    ("c1", 0.0, 3, 1.0, 1.25, 1.12, 0.45, 0.35),   # la cachaça con el medidor
    ("c2", 0.0, 2, 0.8, 1.30, 1.20, 0.40, 0.42),   # se suma al mortero (cámara lenta)
    ("c3", 0.0, 3, 1.0, 1.15, 1.28, 0.42, 0.40),   # al vaso de la coctelera
    ("c4", 2.4, 2, 1.0, 1.10, 1.22, 0.55, 0.40),   # se cierra la coctelera
    ("c4", 6.6, 3, 1.6, 1.12, 1.12, 0.55, 0.35),   # batido (acelerado)
    ("c5", 0.2, 5, 1.0, 1.32, 1.20, 0.40, 0.48),   # se sirve
    ("c6", 0.7, 4, 1.0, 1.25, 1.15, 0.45, 0.45),   # pajita y rodaja de lima
    ("foto", 0, 5, 1.0, 1.00, 1.10, 0.50, 0.42),   # foto final del trago
    ("fin", 0, 5, 1.0, 1.00, 1.00, 0.50, 0.50),    # placa con logo
]
XF = 4                                        # cuadros de fundido corto entre tomas

def mont(t, p=800):
    f = ImageFont.truetype(f"{FUENTES}/Montserrat.ttf", t); f.set_variation_by_axes([p]); return f
def play(t, p=650):
    f = ImageFont.truetype(f"{FUENTES}/PlayfairDisplay-Italic.ttf", t); f.set_variation_by_axes([p]); return f
def ease(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3
def ease_io(t): t = min(max(t, 0), 1); return t * t * (3 - 2 * t)
def back(t): t = min(max(t, 0), 1); return 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2
def alfa(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a))); return im
def sombra(c, r=18, op=0.6):
    s = Image.new("RGBA", c.size, (0, 0, 0, 0)); s.putalpha(c.getchannel("A").filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * op)))
    return Image.alpha_composite(s, c)

# ---------- cuadros de origen ----------
def leer_clip(c, t0, n, vel):
    """devuelve n cuadros desde t0 a la velocidad dada (cámara lenta con mezcla de cuadros)."""
    need = int(np.ceil(n * vel)) + 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t0:.3f}", "-i", f"{SRC}/{c}.mov", "-frames:v", str(need),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    fr = [np.frombuffer(raw[i * W * H * 3:(i + 1) * W * H * 3], np.uint8).reshape(H, W, 3) for i in range(len(raw) // (W * H * 3))]
    out = []
    for k in range(n):
        p = k * vel; i = min(int(p), len(fr) - 1); j = min(i + 1, len(fr) - 1); a = p - int(p)
        if vel < 1 and a > 0.01: out.append(Image.fromarray((fr[i] * (1 - a) + fr[j] * a).astype(np.uint8)))
        else: out.append(Image.fromarray(fr[min(int(round(p)), len(fr) - 1)]))
    return out

foto = ImageOps.exif_transpose(Image.open(f"{AQUI}/trago_final.jpg")).convert("RGB")
fw = round(foto.width * H / foto.height); foto = foto.resize((fw, H), Image.LANCZOS)
cx = int(fw * 0.51); foto = foto.crop((cx - W // 2, 0, cx + W // 2, H))

def zoom(im, z, fx, fy):
    w, h = W / z, H / z; x0 = min(max(fx * W - w / 2, 0), W - w); y0 = min(max(fy * H - h / 2, 0), H - h)
    return im.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + w, y0 + h))

# color: fresco y luminoso, contraste suave, mismo tratamiento en todo
x = np.linspace(0, 1, 256)
def curva(g, lift, gain):
    s = np.clip(x - 0.045 * np.sin(2 * np.pi * x), 0, 1) ** g; return np.clip(lift + s * (gain - lift), 0, 1)
LUT = [np.round(curva(g, l, k) * 255).astype(np.uint8) for g, l, k in ((1.02, 0.012, 0.975), (1.0, 0.015, 0.99), (0.96, 0.03, 1.0))]
yy, xx = np.mgrid[0:H, 0:W]
VIG = np.clip(1 - 0.30 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.47) / (H * 0.7)) ** 2), 0.62, 1)[..., None].astype(np.float32)
def grade(im):
    im = im.filter(ImageFilter.UnsharpMask(radius=1.6, percent=45, threshold=2))
    a = np.asarray(im); a = np.stack([LUT[c][a[..., c]] for c in range(3)], -1).astype(np.float32)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32); a = lum[..., None] + (a - lum[..., None]) * 0.96
    return np.clip(a * VIG, 0, 255).astype(np.uint8)

# ---------- línea de tiempo ----------
segs = []; t = 0
for tm in TOMAS:
    n = round(tm[2] * BEAT * FPS); segs.append((tm, round(t), n)); t += n - XF
TOTAL = segs[-1][1] + segs[-1][2]
print("duración", TOTAL / FPS)
def inicio(k): return segs[k][1] / FPS
def fin(k): return (segs[k][1] + segs[k][2]) / FPS

cache = {}
def cuadros(k):
    if k in cache: return cache[k]
    (c, t0, _, vel, z0, z1, fx, fy), _, n = segs[k]
    if c == "foto": base = [foto] * n
    elif c == "fin": base = [foto.filter(ImageFilter.GaussianBlur(30))] * n
    else: base = leer_clip(c, t0, n, vel)
    out = []
    for j, im in enumerate(base):
        z = z0 + (z1 - z0) * ease_io(j / max(1, n - 1))
        im = zoom(im, z, fx, fy) if abs(z - 1) > 0.001 else im
        out.append(Image.fromarray(grade(im)))
    cache.clear(); cache[k] = out
    return out

# ---------- textos ----------
def texto(lineas, alto=520):
    im = Image.new("RGBA", (W, alto), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for txt, f, col, y in lineas: d.text((W / 2, y), txt, font=f, fill=col, anchor="mm")
    return im
def dashes(im, y):
    d = ImageDraw.Draw(im); d.rounded_rectangle((W / 2 - 140, y, W / 2 - 20, y + 10), 5, fill=VERDE); d.rounded_rectangle((W / 2 + 20, y, W / 2 + 140, y + 10), 5, fill=ROJO); return im

T_GANCHO = sombra(dashes(texto([("CAIPIRIÑA", mont(46, 800), BLANCO, 40),
                                ("Un clásico", play(118), BLANCO, 150), ("que nunca falla", play(118), BLANCO, 270)]), 360), 22, 0.75)
T_DETALLE = sombra(texto([("La frescura está", mont(66, 800), BLANCO, 60), ("en cada detalle", play(104), BLANCO, 165)], 260), 20, 0.8)
T_FINAL = sombra(texto([("Tu próximo trago", mont(70, 800), BLANCO, 60), ("te espera en", play(104), BLANCO, 170)], 260), 22, 0.8)
logo = Image.open(f"{AQUI}/logo.png").convert("RGBA"); LW = 760; logo = logo.resize((LW, round(logo.height * LW / logo.width)), Image.LANCZOS)
logo_chico = logo.resize((560, round(logo.height * 560 / logo.width)), Image.LANCZOS)
T_PLACA = sombra(dashes(texto([("Vení a probar", mont(56, 700), BLANCO, 40), ("nuestros tragos", play(110), BLANCO, 150)], 260), 235), 22, 0.75)

GRAD = np.zeros((H, W, 4), np.uint8); GRAD[..., 3] = (np.clip((np.arange(H) - 1050) / 600, 0, 1) ** 1.2 * 200)[:, None]
GRAD = Image.fromarray(GRAD, "RGBA")

def mostrar(fr, im, t, t0, t1, y, dy=50):
    a = ease((t - t0) / 0.45) * (1 - ease((t - t1) / 0.3))
    if a <= 0: return
    fr.alpha_composite(alfa(im, a), (0, int(y + dy * (1 - ease((t - t0) / 0.45)))))

# ---------- render ----------
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k",
                        "-movflags", "+faststart", SALIDA], stdin=subprocess.PIPE)
K_FOTO, K_FIN = len(TOMAS) - 2, len(TOMAS) - 1
for n in range(TOTAL):
    t = n / FPS
    act = [k for k, (_, o, m) in enumerate(segs) if o <= n < o + m]
    if len(act) == 1:
        k = act[0]; fr = cuadros(k)[n - segs[k][1]]
    else:
        a, b = act; fa = cuadros(a)[n - segs[a][1]].copy(); fb = cuadros(b)[n - segs[b][1]]
        fr = Image.blend(fa, fb, ease_io((n - segs[b][1] + 1) / (XF + 1)))
    fr = fr.convert("RGBA")
    if n < 6: fr = Image.blend(Image.new("RGBA", (W, H), (0, 0, 0, 255)), fr, n / 6)
    fr.alpha_composite(GRAD)
    mostrar(fr, T_GANCHO, t, 0.25, fin(0) - 0.2, 1330)
    mostrar(fr, T_DETALLE, t, inicio(7) + 0.4, fin(8) - 0.3, 1390)
    mostrar(fr, T_FINAL, t, inicio(K_FOTO) + 0.3, fin(K_FOTO) - 0.15, 1180)
    if inicio(K_FOTO) + 0.75 <= t < fin(K_FOTO) + 0.1:              # logo debajo de "te espera en"
        p = ease((t - inicio(K_FOTO) - 0.75) / 0.5) * (1 - ease((t - fin(K_FOTO) + 0.15) / 0.25))
        s = 0.8 + 0.2 * back((t - inicio(K_FOTO) - 0.75) / 0.6)
        lg = logo_chico.resize((int(logo_chico.width * s), int(logo_chico.height * s)), Image.LANCZOS)
        fr.alpha_composite(alfa(lg, p), ((W - lg.width) // 2, 1500 - lg.height // 2))
    if t >= inicio(K_FIN):
        p = ease((t - inicio(K_FIN) - 0.1) / 0.6)
        s = 0.85 + 0.15 * back((t - inicio(K_FIN) - 0.1) / 0.7); lg = logo.resize((int(LW * s), int(logo.height * s)), Image.LANCZOS)
        fr.alpha_composite(alfa(lg, p), ((W - lg.width) // 2, 720 - lg.height // 2))
        mostrar(fr, T_PLACA, t, inicio(K_FIN) + 0.6, 999, 1000)
    if n >= TOTAL - 9: fr = Image.blend(fr, Image.new("RGBA", (W, H), (0, 0, 0, 255)), (n - (TOTAL - 9)) / 9)
    enc.stdin.write(fr.convert("RGB").tobytes())
enc.stdin.close(); enc.wait(); print("listo", SALIDA)
