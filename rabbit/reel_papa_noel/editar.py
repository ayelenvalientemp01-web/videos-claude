"""Reel navideño "Papá Noel en Rabbit": Papá Noel habla a cámara, con tomas del lugar,
subtítulos sincronizados, gráficos navideños sutiles y música de fondo.

Uso: python3 editar.py <dir_trabajo> <dir_sdr_tomas> <salida.mp4> [salida_sin_musica.mp4]
  dir_trabajo: santa.mov (1080x1920 30 fps), voz_clean.wav (48 kHz mono), asr.json, musica.wav
  dir_sdr_tomas: tomas del lugar ya en SDR 1080x1920 30 fps (b_frente, b_panorama, b_salon...)
"""
import json, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TRAB, TOMAS, SALIDA = sys.argv[1:4]
SALIDA_SIN = sys.argv[4] if len(sys.argv) > 4 else None
AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = f"{AQUI}/../reel_cumple/fuentes"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
W, H, FPS, SR = 1080, 1920, 30, 48000
SPF = SR // FPS
ROJO, VERDE, BLANCO, NEGRO, ORO = (255, 26, 26), (31, 191, 74), (255, 255, 255), (12, 12, 12), (255, 205, 90)

# ---------------- 1. Voz: tramos con voz (silencios largos se cortan) ----------------
def leer_wav(p):
    w = wave.open(p); return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
VOZ = leer_wav(f"{TRAB}/voz_clean.wav")
h = 480; e = np.sqrt(np.convolve(VOZ ** 2, np.ones(h) / h, "same")[::h] + 1e-12); db = 20 * np.log10(e)
on = db > np.percentile(db, 90) - 24
TR = []; s = None
for i, v in enumerate(on):
    t = i * h / SR
    if v and s is None: s = t
    if not v and s is not None: TR.append([s, t]); s = None
if s is not None: TR.append([s, len(VOZ) / SR])
M = []
for a, b in TR:
    if M and a - M[-1][1] < 0.25: M[-1][1] = b
    else: M.append([a, b])
VAD = [x for x in M if x[1] - x[0] > 0.3]             # descarta ruidos sueltos

SEG = []    # tramos a usar del original: se cortan los silencios de más de 0.45 s
for a, b in VAD:
    t0, t1 = max(0, a - 0.08), b + 0.16
    if SEG and t0 - SEG[-1][1] < 0.3: SEG[-1][1] = t1
    else: SEG.append([t0, t1])
SEGF = []; n = 0
for t0, t1 in SEG:
    f0 = round(t0 * FPS); nf = round(t1 * FPS) - f0; SEGF.append((f0, nf, n)); n += nf
N_VOZ = n
def a_salida(t):
    for f0, nf, o in SEGF:
        if f0 / FPS <= t <= (f0 + nf) / FPS: return (o + t * FPS - f0) / FPS
    # en un silencio cortado: al borde más cercano
    best = min(SEGF, key=lambda s: min(abs(t - s[0] / FPS), abs(t - (s[0] + s[1]) / FPS)))
    return (best[2] if t < best[0] / FPS else best[2] + best[1]) / FPS

# ---------------- 2. Palabras: Whisper ajustado a los tramos reales de voz ----------------
asr = json.load(open(f"{TRAB}/asr.json"))["o16.wav"]
FIX = {16: "visitándolos", 19: "Espérennos,", 54: "espérennos"}
# a qué tramo de voz pertenece cada palabra (por contenido; Whisper corre algunos tiempos)
GRUPO_VAD = [(0, 5), (6, 18), (19, 19), (20, 30), (31, 38), (39, 51), (52, 53), (54, 62)]
assert len(GRUPO_VAD) == len(VAD), (len(VAD), VAD)
PAL = []
for (i0, i1), (va, vb) in zip(GRUPO_VAD, VAD):
    ws = asr[i0:i1 + 1]; wa, wb = ws[0][0], ws[-1][1]
    k = (vb - va) / max(0.05, wb - wa)
    for j, (s_, e_, w_) in enumerate(ws):
        t0 = va + (s_ - wa) * k; t1 = va + (e_ - wa) * k
        PAL.append(dict(texto=FIX.get(i0 + j, w_.strip()), t0=a_salida(t0), t1=a_salida(max(t1, t0 + 0.08)), i=i0 + j))
for k, p in enumerate(PAL):
    p["t1"] = min(p["t1"], p["t0"] + 0.9, PAL[k + 1]["t0"] if k + 1 < len(PAL) else 1e9)
def T(i): return PAL[i]["t0"]
def E(i): return PAL[i]["t1"]

def mont(t, p=800):
    f = ImageFont.truetype(f"{FUENTES}/Montserrat.ttf", t); f.set_variation_by_axes([p]); return f
def play(t, p=650):
    f = ImageFont.truetype(f"{FUENTES}/PlayfairDisplay-Italic.ttf", t); f.set_variation_by_axes([p]); return f

# subtítulos: hasta 3 palabras, cortan en puntuación o si no entran
F_SUB = mont(68, 800)
_ancho = lambda ps: sum(F_SUB.getlength(x["texto"].upper()) for x in ps) + 22 * (len(ps) - 1)
GRUPOS = []; g = []
for p in PAL:
    if g and _ancho(g + [p]) > 900: GRUPOS.append(g); g = []
    g.append(p)
    if len(g) >= 3 or p["texto"][-1] in ",.:!?": GRUPOS.append(g); g = []
if g: GRUPOS.append(g)

FIN_CARD = 3.8
TOTAL = N_VOZ + round(FIN_CARD * FPS)

# ---------------- 3. Tomas del lugar sobre la voz ----------------
BROLL = [  # (desde, hasta, toma, segundo de inicio en la toma)
    (T(11) - 0.05, E(18) + 0.12, "b_frente", 1.7),       # "vamos a estar en Rabbit visitándolos a ustedes"
    (T(31) - 0.05, E(38) + 0.12, "b_panorama", 0.3),     # "para que ustedes pongan la cartita ahí adentro"
    (T(39) - 0.05, E(45) + 0.05, "b_salon", 2.8),        # "Y para los papás vamos a tener"
]
BROLL = [(round(a * FPS), round(b * FPS), s, st) for a, b, s, st in BROLL]

class Lector:
    def __init__(self): self.src = None; self.pos = -1; self.p = None; self.last = None
    def get(self, ruta, f):
        if ruta != self.src or f != self.pos + 1:
            if self.p: self.p.kill()
            self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{f / FPS:.4f}", "-i", ruta, "-f", "rawvideo",
                                       "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-"], stdout=subprocess.PIPE)
            self.src = ruta
        b = self.p.stdout.read(W * H * 3); self.pos = f
        if len(b) == W * H * 3: self.last = Image.frombytes("RGB", (W, H), b)
        return self.last
LA, LB = Lector(), Lector()

FOCO = (470, 720)                # cara de Papá Noel (para los acercamientos)
def zoom(im, z, cx, cy):
    if z <= 1.001: return im
    w, h_ = W / z, H / z; x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h_ / 2, 0), H - h_)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h_))

# color: misma línea que los reels de Rabbit (cálido, contraste suave, viñeta)
x = np.linspace(0, 1, 256)
def curva(g_, lift, gain):
    s_ = np.clip(x - 0.04 * np.sin(2 * np.pi * x), 0, 1) ** g_; return np.clip(lift + s_ * (gain - lift), 0, 1)
LUT_S = [np.round(curva(g_, l, k) * 255).astype(np.uint8) for g_, l, k in ((0.95, 0.015, 1.0), (0.99, 0.012, 0.985), (1.07, 0.02, 0.93))]
LUT_B = [np.round(curva(g_, l, k) * 255).astype(np.uint8) for g_, l, k in ((0.97, 0.02, 1.0), (1.0, 0.015, 0.99), (1.05, 0.02, 0.95))]
yy, xx = np.mgrid[0:H, 0:W]
VIG = np.clip(1 - 0.30 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.5) / (H * 0.7)) ** 2), 0.6, 1)[..., None].astype(np.float32)
def grade(im, lut, sat):
    a = np.asarray(im); a = np.stack([lut[c][a[..., c]] for c in range(3)], -1).astype(np.float32)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32); a = lum[..., None] + (a - lum[..., None]) * sat
    return np.clip(a * VIG, 0, 255).astype(np.uint8)

# ---------------- 4. Gráficos ----------------
def ease(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3
def back(t): t = min(max(t, 0), 1); return 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2
def alfa(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a))); return im
def sombra(c, r=16, op=0.55):
    s_ = Image.new("RGBA", c.size, (0, 0, 0, 0)); s_.putalpha(c.getchannel("A").filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * op)))
    return Image.alpha_composite(s_, c)
def entrada(t, t0, t1, dur=0.35): return ease((t - t0) / dur) * (1 - ease((t - t1) / 0.25))
def emoji(ch, tam):
    f = ImageFont.truetype(EMOJI, 109); im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox()); return im.resize((tam, round(im.height * tam / im.width)), Image.LANCZOS)

def destello(r):
    """estrella de cuatro puntas, dorada y suave."""
    s_ = r * 4; im = Image.new("RGBA", (s_, s_), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s_ / 2
    pts = []
    for k in range(8):
        ang = k * np.pi / 4; rr = r * 1.6 if k % 2 == 0 else r * 0.32
        pts.append((c + rr * np.cos(ang), c + rr * np.sin(ang)))
    d.polygon(pts, fill=ORO + (255,))
    glow = im.filter(ImageFilter.GaussianBlur(r * 0.5)); return Image.alpha_composite(glow, im)
DEST = {r: destello(r) for r in (10, 14, 18, 24)}
def destellos(fr, t, t0, puntos):
    for k, (px, py, r) in enumerate(puntos):
        ph = (t - t0) * 2.2 + k * 0.37
        a = max(0.0, np.sin(np.pi * (ph % 1))) * ease((t - t0) / 0.3)
        if a > 0.05:
            im = DEST[r]; sc = 0.6 + 0.4 * a; im = im.resize((int(im.width * sc), int(im.height * sc)), Image.BICUBIC)
            fr.alpha_composite(alfa(im, a), (int(px - im.width / 2), int(py - im.height / 2)))

# nieve suave (copos que caen lento, poca cantidad)
rng = np.random.default_rng(11)
NIEVE = [dict(x=rng.uniform(0, W), y=rng.uniform(-H, H), v=rng.uniform(55, 120), r=int(rng.integers(3, 8)),
              a=rng.uniform(0.35, 0.8), w=rng.uniform(0.3, 0.9), fa=rng.uniform(0, 6.28)) for _ in range(46)]
def copo(r):
    im = Image.new("RGBA", (r * 6, r * 6), (0, 0, 0, 0)); ImageDraw.Draw(im).ellipse((r * 2, r * 2, r * 4, r * 4), fill=(255, 255, 255, 255))
    return im.filter(ImageFilter.GaussianBlur(r * 0.45))
COPOS = {r: copo(r) for r in range(3, 8)}
def nevar(fr, t, intens=1.0):
    for c in NIEVE:
        y = (c["y"] + c["v"] * t) % (H + 100) - 50
        x_ = c["x"] + 26 * np.sin(c["w"] * t + c["fa"])
        im = COPOS[c["r"]]; fr.alpha_composite(alfa(im, c["a"] * intens), (int(x_ - im.width / 2), int(y - im.height / 2)))

# 4a. título de apertura: "Un mensaje de PAPÁ NOEL"
def titulo_intro():
    im = Image.new("RGBA", (W, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((W / 2, 90), "un mensaje de", font=play(84), fill=BLANCO, anchor="mm")
    d.text((W / 2, 245), "PAPÁ NOEL", font=mont(150, 900), fill=BLANCO, anchor="mm")
    d.rounded_rectangle((W / 2 - 150, 350, W / 2 - 20, 362), 6, fill=VERDE); d.rounded_rectangle((W / 2 + 20, 350, W / 2 + 150, 362), 6, fill=ROJO)
    im = sombra(im, 24, 0.8)
    gorro = emoji("🎅", 96); im.alpha_composite(gorro, (W // 2 + 300, 22))
    return im
INTRO = titulo_intro(); INTRO_T = (0.15, E(5) + 0.25); INTRO_Y = 1000

# 4b. "MUY PRONTO en Rabbit" (sobre la toma del frente)
logo_b = Image.open(f"{AQUI}/logo_blanco.png").convert("RGBA")
def pronto():
    im = Image.new("RGBA", (W, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((W / 2, 90), "MUY PRONTO", font=mont(128, 900), fill=BLANCO, anchor="mm")
    d.rounded_rectangle((W / 2 - 250, 190, W / 2 + 250, 330), 70, fill=ROJO)
    d.text((W / 2 - 150, 258), "en", font=play(70), fill=BLANCO, anchor="mm")
    lb = logo_b.resize((300, round(logo_b.height * 300 / logo_b.width)), Image.LANCZOS)
    im.alpha_composite(lb, (int(W / 2 - 95), int(260 - lb.height / 2)))
    return sombra(im, 22, 0.7)
PRONTO = pronto(); PRONTO_T = (T(13), E(18) + 0.05); PRONTO_Y = 1020

# 4c. etiquetas (cartita, abrazo, mensaje)
def etiqueta(icono, texto, fondo=(255, 255, 255, 245), color=NEGRO, tam=58):
    f = mont(tam, 800); tw = ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(texto, font=f)
    ic = emoji(icono, 76); w = int(tw + ic.width + 110); h_ = 128
    im = Image.new("RGBA", (w + 40, h_ + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h_), 64, fill=fondo)
    im.alpha_composite(ic, (52, 20 + (h_ - ic.height) // 2))
    d.text((52 + ic.width + 22, 20 + h_ / 2 + 2), texto, font=f, fill=color, anchor="lm")
    return sombra(im, 18, 0.5)
CARTITA = etiqueta("✉️", "¡Traé tu cartita!"); CARTITA_T = (T(20), T(26) - 0.15)
ITEMS = [(etiqueta("🤗", "Un abrazo"), T(46)), (etiqueta("✨", "Un mensaje navideño"), T(49))]
ITEMS_FIN = E(51) + 0.6

# 4d. "CAJITA de los deseos" (destacado grande)
def cajita():
    im = Image.new("RGBA", (W, 470), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    regalo = emoji("🎁", 150); im.alpha_composite(regalo, ((W - regalo.width) // 2, 0))
    d.text((W / 2, 250), "CAJITA", font=mont(160, 900), fill=BLANCO, anchor="mm")
    d.rounded_rectangle((W / 2 - 300, 335, W / 2 + 300, 445), 55, fill=ROJO)
    d.text((W / 2, 388), "de los deseos", font=play(76), fill=BLANCO, anchor="mm")
    return sombra(im, 24, 0.8)
CAJITA = cajita(); CAJITA_T = (T(26), E(30) + 0.25); CAJITA_Y = 960

# 4e. subtítulos (estilo de los reels anteriores: mayúsculas, palabra activa en rojo)
def subtitulo(gr, t):
    palabras = [p["texto"].upper() for p in gr]
    d0 = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    ws = [d0.textlength(w_, font=F_SUB) for w_ in palabras]; esp = 22
    tot = sum(ws) + esp * (len(ws) - 1)
    im = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x_ = (W - tot) / 2
    for w_, ancho, p in zip(palabras, ws, gr):
        if p["t0"] <= t < max(p["t1"], p["t0"] + 0.12):
            d.rounded_rectangle((x_ - 14, 52, x_ + ancho + 14, 150), 18, fill=ROJO)
        d.text((x_, 100), w_, font=F_SUB, fill=BLANCO, anchor="lm"); x_ += ancho + esp
    return sombra(im, 10, 0.85)
SUB_Y = 1320

# 4f. placa final
logo = Image.open(f"{AQUI}/logo.png").convert("RGBA"); LW = 760
logo = logo.resize((LW, round(logo.height * LW / logo.width)), Image.LANCZOS)
def placa_txt():
    im = Image.new("RGBA", (W, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((W / 2, 70), "¡Papá Noel visita Rabbit!", font=play(84), fill=BLANCO, anchor="mm")
    d.rounded_rectangle((W / 2 - 280, 160, W / 2 + 280, 260), 50, fill=ROJO)
    d.text((W / 2, 211), "VENÍ EN FAMILIA", font=mont(50, 900), fill=BLANCO, anchor="mm")
    d.text((W / 2, 340), "@rabbit.posadas", font=mont(46, 800), fill=BLANCO, anchor="mm")
    d.text((W / 2, 410), "Lavalle 3288", font=mont(36, 600), fill=(230, 230, 230), anchor="mm")
    return sombra(im, 20, 0.75)
PLACA = placa_txt()
GRAD = np.zeros((H, W, 4), np.uint8); GRAD[..., 3] = (np.clip((np.arange(H) - 900) / 750, 0, 1) ** 1.2 * 165)[:, None]
GRAD = Image.fromarray(GRAD, "RGBA")

# ---------------- 5. Render ----------------
SANTA = f"{TRAB}/santa.mov"
def fuente(n):
    for a, b, s_, st in BROLL:
        if a <= n < b:
            im = LB.get(f"{TOMAS}/{s_}.mov", round(st * FPS) + n - a)
            return zoom(im, 1.0 + 0.06 * (n - a) / max(1, b - a), W / 2, H / 2), False
    if n < N_VOZ:
        for k, (f0, nf, o) in enumerate(SEGF):
            if o <= n < o + nf:
                im = LA.get(SANTA, f0 + n - o)
                z = (1.0 if k % 2 == 0 else 1.10) + 0.025 * (n - o) / max(1, nf)   # salto de plano + empuje leve
                return zoom(im, z, *FOCO), True
    return LB.get(f"{TOMAS}/b_panorama.mov", round(4.0 * FPS) + n - N_VOZ), False

enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", f"{TRAB}/_video.mp4"], stdin=subprocess.PIPE)
fin_t0 = N_VOZ / FPS
CORTES = sorted({o for _, _, o in SEGF[1:]} | {a for a, _, _, _ in BROLL} | {b for _, b, _, _ in BROLL})
for n in range(TOTAL):
    t = n / FPS
    base, es_santa = fuente(n)
    if n >= N_VOZ:
        base = base.filter(ImageFilter.GaussianBlur(16 * ease((t - fin_t0) / 0.5)))
    fr = Image.fromarray(grade(base, LUT_S if es_santa else LUT_B, 1.06 if es_santa else 1.08)).convert("RGBA")
    # destello blanco muy corto en cada corte (transición suave)
    for c in CORTES:
        if 0 <= n - c < 4:
            fr = Image.blend(fr, Image.new("RGBA", (W, H), (255, 245, 230, 255)), 0.16 * (1 - (n - c) / 4))
    if n < N_VOZ:
        fr.alpha_composite(GRAD)
        nevar(fr, t, 0.85)
        ocultar_sub = False
        a = entrada(t, *INTRO_T, 0.35)
        if a > 0:
            s_ = 0.8 + 0.2 * back((t - INTRO_T[0]) / 0.5); im = INTRO.resize((int(W * s_), int(420 * s_)), Image.BICUBIC)
            fr.alpha_composite(alfa(im, a), ((W - im.width) // 2, INTRO_Y - im.height // 2))
            destellos(fr, t, INTRO_T[0], [(170, INTRO_Y - 120, 18), (930, INTRO_Y + 70, 14), (240, INTRO_Y + 120, 10)])
        a = entrada(t, *PRONTO_T, 0.35)
        if a > 0:
            dy = int(50 * (1 - ease((t - PRONTO_T[0]) / 0.4)))
            fr.alpha_composite(alfa(PRONTO, a), (0, PRONTO_Y - 200 + dy))
            destellos(fr, t, PRONTO_T[0], [(150, PRONTO_Y - 140, 18), (930, PRONTO_Y - 40, 14)])
            ocultar_sub = True
        a = entrada(t, *CARTITA_T, 0.3)
        if a > 0:
            s_ = 0.7 + 0.3 * back((t - CARTITA_T[0]) / 0.45); im = CARTITA.resize((int(CARTITA.width * s_), int(CARTITA.height * s_)), Image.BICUBIC)
            im = im.rotate(-4, resample=Image.BICUBIC, expand=True)
            fr.alpha_composite(alfa(im, a), ((W - im.width) // 2, 1110 - im.height // 2))
        a = entrada(t, *CAJITA_T, 0.3)
        if a > 0:
            s_ = 0.75 + 0.25 * back((t - CAJITA_T[0]) / 0.5); im = CAJITA.resize((int(W * s_), int(470 * s_)), Image.BICUBIC)
            fr.alpha_composite(alfa(im, a), ((W - im.width) // 2, CAJITA_Y - im.height // 2 + 60))
            destellos(fr, t, CAJITA_T[0], [(220, CAJITA_Y - 120, 24), (880, CAJITA_Y - 60, 18), (180, CAJITA_Y + 170, 10), (900, CAJITA_Y + 210, 14)])
            ocultar_sub = True
        for k, (img, t0) in enumerate(ITEMS):
            a = entrada(t, t0, ITEMS_FIN, 0.3)
            if a > 0:
                dx = int(-120 * (1 - ease((t - t0) / 0.35)))
                fr.alpha_composite(alfa(img, a), ((W - img.width) // 2 + dx, 980 + k * 150))
        if not ocultar_sub:
            for k, gr in enumerate(GRUPOS):
                g0 = gr[0]["t0"] - 0.05; g1 = GRUPOS[k + 1][0]["t0"] - 0.05 if k + 1 < len(GRUPOS) else gr[-1]["t1"] + 0.3
                g1 = min(g1, gr[-1]["t1"] + 0.6)
                if g0 <= t < g1:
                    s_ = 0.9 + 0.1 * back((t - g0) / 0.18); im = subtitulo(gr, t)
                    if s_ < 0.999: im = im.resize((int(W * s_), int(200 * s_)), Image.BICUBIC)
                    fr.alpha_composite(im, ((W - im.width) // 2, SUB_Y + (200 - im.height) // 2)); break
    else:
        fr.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(90 * ease((t - fin_t0) / 0.5)))))
        nevar(fr, t, 1.0)
        p = ease((t - fin_t0 - 0.15) / 0.6)
        if p > 0:
            s_ = 0.85 + 0.15 * back((t - fin_t0 - 0.15) / 0.7); lw, lh = int(logo.width * s_), int(logo.height * s_)
            fr.alpha_composite(alfa(logo.resize((lw, lh), Image.LANCZOS), p), ((W - lw) // 2, 650 - lh // 2))
            destellos(fr, t, fin_t0 + 0.3, [(170, 520, 18), (930, 560, 24), (880, 820, 10)])
        a = ease((t - fin_t0 - 0.6) / 0.5)
        if a > 0: fr.alpha_composite(alfa(PLACA, a), (0, 940 + int(40 * (1 - a))))
    if n >= TOTAL - 10:
        fr = Image.blend(fr, Image.new("RGBA", (W, H), (0, 0, 0, 255)), (n - (TOTAL - 10)) / 10)
    enc.stdin.write(fr.convert("RGB").tobytes())
enc.stdin.close(); enc.wait()

# ---------------- 6. Audio: voz limpia + música navideña por debajo ----------------
voz = np.zeros(TOTAL * SPF, np.float32)
for f0, nf, o in SEGF:
    x_ = VOZ[f0 * SPF:(f0 + nf) * SPF].copy(); r = min(240, len(x_) // 2)
    x_[:r] *= np.linspace(0, 1, r); x_[-r:] *= np.linspace(1, 0, r); voz[o * SPF:o * SPF + len(x_)] = x_
def escribir(p, a, ch=1):
    with wave.open(p, "wb") as w:
        w.setnchannels(ch); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(a, -1, 1) * 32767).astype(np.int16).tobytes())
escribir(f"{TRAB}/_voz.wav", voz)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{TRAB}/_voz.wav", "-af", "loudnorm=I=-15:TP=-2:LRA=7", "-ar", str(SR), f"{TRAB}/_voz_n.wav"], check=True)
vn = leer_wav(f"{TRAB}/_voz_n.wav")[:TOTAL * SPF]; vn = np.pad(vn, (0, TOTAL * SPF - len(vn)))
mu = leer_wav(f"{TRAB}/musica.wav").reshape(-1, 2)[:TOTAL * SPF]; mu = np.pad(mu, ((0, TOTAL * SPF - len(mu)), (0, 0)))
# nivel de la música: bajo mientras habla (con más baja en las frases), sube en la placa final
env_voz = np.convolve(np.abs(vn), np.ones(SR // 10) / (SR // 10), "same")
habla = np.clip(env_voz / 0.02, 0, 1)
habla = np.convolve(habla, np.ones(SR // 2) / (SR // 2), "same")
gan = 0.20 - 0.07 * np.clip(habla, 0, 1)
tt = np.arange(TOTAL * SPF) / SR
gan = np.where(tt > fin_t0, 0.20 + 0.22 * np.clip((tt - fin_t0) / 0.8, 0, 1), gan)
gan *= np.clip(tt / 0.8, 0, 1)
gan *= np.clip((TOTAL / FPS - tt) / 0.6, 0, 1)
mezcla = vn[:, None] + mu * gan[:, None]
escribir(f"{TRAB}/_mezcla.wav", mezcla.reshape(-1), 2)
def montar(audio, salida):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{TRAB}/_video.mp4", "-i", audio,
                    "-af", "alimiter=limit=0.89:level=false", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "192k", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", salida], check=True)
montar(f"{TRAB}/_mezcla.wav", SALIDA)
if SALIDA_SIN:
    escribir(f"{TRAB}/_solo_voz.wav", np.repeat(vn * np.clip((TOTAL / FPS - tt) / 0.4, 0, 1), 2), 2)
    montar(f"{TRAB}/_solo_voz.wav", SALIDA_SIN)
print("listo", SALIDA, round(TOTAL / FPS, 2), "s")
