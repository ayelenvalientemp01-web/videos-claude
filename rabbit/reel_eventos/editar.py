"""Reel "Eventos en Rabbit": el dueño habla, con tomas del lugar, subtítulos dinámicos y gráficos.

Uso: python3 editar.py <dir_sdr> <dir_cumple_hd> <transcripcion.json> <salida.mp4>
  dir_sdr: clips ya pasados de HDR a SDR 1080x1920 30 fps (a1..a5 = dueño, b_* = tomas del lugar),
           con a*_clean.wav (voz limpia) y vad.json (tramos con voz).
  dir_cumple_hd: cuadros 1080x1920 del festejo de cumpleaños (hd0..hd6), del reel anterior.
Variable de entorno opcional TELEFONO: si se define, aparece en pantalla cuando el dueño lo menciona.
"""
import json, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SDR, CUMPLE, TRANS, SALIDA = sys.argv[1:5]
AQUI = os.path.dirname(os.path.abspath(__file__))
FUENTES = f"{AQUI}/../reel_cumple/fuentes"
TELEFONO = os.environ.get("TELEFONO", "3764821217").strip()
W, H, FPS, SR = 1080, 1920, 30, 48000
SPF = SR // FPS
ROJO, VERDE, BLANCO, NEGRO = (255, 26, 26), (31, 191, 74), (255, 255, 255), (12, 12, 12)

# ---------------- 1. Tramos del dueño sin silencios ----------------
CLIPS = ["a1", "a2", "a3", "a5"]   # a4 (redes/teléfono) se quita: repetía el cierre de a5
WAVS = {"a1": "8d6773f2-IMG_5813.wav", "a2": "6bc37763-IMG_5813.wav", "a3": "b2d01881-IMG_5813.wav",
        "a4": "aca788ff-IMG_5813.wav", "a5": "696fed3d-IMG_5814.wav"}
vad = json.load(open(f"{SDR}/vad.json"))
vad["a5"] = [s for s in vad["a5"] if s[1] - s[0] > 0.2]          # descarta un ruido suelto
def dur_clip(c):
    w = wave.open(f"{SDR}/{c}_clean.wav"); return w.getnframes() / w.getframerate()
# partes que se quitan a pedido (tiempos en el clip original): "despedida de soltero... eh..."
EXCLUIR = {"a5": [(5.55, 7.58)]}
def recortar(c, tramos):
    for x0, x1 in EXCLUIR.get(c, []):
        nuevo = []
        for a, b in tramos:
            if b <= x0 or a >= x1: nuevo.append([a, b])
            else:
                if a < x0: nuevo.append([a, x0 - 0.14])          # compensa el margen que se suma después
                if b > x1: nuevo.append([x1 + 0.06, b])
        tramos = nuevo
    return tramos
def excluido(c, t): return any(x0 <= t < x1 for x0, x1 in EXCLUIR.get(c, []))
SEG = []                                                          # (clip, t0, t1) en el original
for c in CLIPS:
    D = dur_clip(c)
    for a, b in recortar(c, vad[c]):
        t0, t1 = max(0, a - 0.06), min(D, b + 0.14)
        if SEG and SEG[-1][0] == c and t0 <= SEG[-1][2]: SEG[-1] = (c, SEG[-1][1], t1)
        else: SEG.append((c, t0, t1))
# a cuadros
SEGF = []; n = 0
for c, t0, t1 in SEG:
    f0 = round(t0 * FPS); nf = round(t1 * FPS) - f0
    SEGF.append((c, f0, nf, n)); n += nf
N_VOZ = n

def a_salida(c, t):
    """tiempo en el clip original → segundo en el reel."""
    best = None
    for cc, f0, nf, o in SEGF:
        if cc != c: continue
        s0, s1 = f0 / FPS, (f0 + nf) / FPS
        if s0 <= t <= s1: return (o + (t - s0) * FPS) / FPS
        d = min(abs(t - s0), abs(t - s1)); v = (o if t < s0 else o + nf) / FPS
        if best is None or d < best[0]: best = (d, v)
    return best[1]

# ---------------- 2. Palabras (subtítulos) con correcciones ----------------
asr = json.load(open(TRANS))
FIX = {  # (clip, índice) -> texto ("" = se une a la palabra anterior)
    ("a1", 0): "Buenas", ("a1", 1): "noches,", ("a1", 2): "sábado,", ("a1", 7): "Rabbit.", ("a1", 8): "Genial,",
    ("a1", 11): "fenomenal.", ("a1", 12): "Para", ("a1", 14): "desprevenido:", ("a1", 15): "Lavalle", ("a1", 16): "",
    ("a1", 17): "3288.", ("a1", 18): "", ("a1", 19): "Estamos", ("a1", 29): "tarde.",
    ("a3", 0): "Tranquilidad,", ("a3", 1): "genial.", ("a3", 2): "Y", ("a3", 7): "cosa:", ("a3", 8): "¡tenemos",
    ("a3", 10): "también!", ("a3", 11): "Esta", ("a3", 12): "semana,", ("a3", 22): "cumpleaños.",
    ("a4", 3): "hablanos,", ("a4", 7): "rabbit.posadas,", ("a4", 8): "",
}
PAL = []   # dict(texto, t0, t1, clip, i)
for c in CLIPS:
    for i, (s, e, w) in enumerate(asr[WAVS[c]]):
        txt = FIX.get((c, i), w.strip())
        if excluido(c, (s + min(e, s + 0.4)) / 2): continue
        t0, t1 = a_salida(c, s), a_salida(c, e)
        if txt == "":
            PAL[-1]["t1"] = t1; continue
        PAL.append(dict(texto=txt, t0=t0, t1=t1, clip=c, i=i))
# ajusta finales exagerados (Whisper estira palabras sobre los silencios)
for k, p in enumerate(PAL):
    p["t1"] = min(p["t1"], p["t0"] + 0.9, PAL[k + 1]["t0"] if k + 1 < len(PAL) else 1e9)
def pal(c, i):
    """primera palabra del clip c con índice original >= i."""
    for p in PAL:
        if p["clip"] == c and p["i"] >= i: return p
    raise KeyError((c, i))

# grupos de subtítulos: hasta 3 palabras / 18 letras, corta en puntuación
_F = ImageFont.truetype(f"{FUENTES}/Montserrat.ttf", 68); _F.set_variation_by_axes([800])
_ancho = lambda ps: sum(_F.getlength(x["texto"].upper()) for x in ps) + 22 * (len(ps) - 1)
GRUPOS = []; g = []
for k, p in enumerate(PAL):
    if g and (_ancho(g + [p]) > 900 or p["clip"] != g[-1]["clip"]):
        GRUPOS.append(g); g = []
    g.append(p)
    if len(g) >= 3 or p["texto"][-1] in ",.:!?":
        GRUPOS.append(g); g = []
if g: GRUPOS.append(g)

FIN_CARD = 3.4
TOTAL = N_VOZ + round(FIN_CARD * FPS)

# ---------------- 3. Tomas del lugar sobre la voz ----------------
# (desde palabra, hasta palabra (fin), fuente, inicio en la fuente)
def T(c, i): return pal(c, i)["t0"]
def E(c, i): return pal(c, i)["t1"]
BROLL = [
    (T("a1", 8) - 0.05, E("a1", 11) + 0.1, "b_salon", 0.4),            # "Genial, una noche fenomenal"
    (T("a1", 12) - 0.05, E("a1", 17) + 0.15, "b_frente", 1.6),         # "Para un desprevenido: Lavalle 3288"
    (T("a2", 5) - 0.05, E("a2", 11) + 0.15, "b_salon", 3.0),           # "lugares para los chicos, ideal para familia"
    (T("a3", 8) - 0.05, E("a3", 10) + 0.05, "cumple:hd1", 0.0),        # "¡tenemos eventos también!"
    (E("a3", 10) + 0.05, E("a3", 17) + 0.05, "cumple:hd2", 0.3),       # "Esta semana, hoy estamos cumpliendo 7 días"
    (E("a3", 17) + 0.05, E("a3", 22) + 0.25, "cumple:hd5", 0.6),       # "y tuvimos ya 15 cumpleaños"
    (T("a5", 15) - 0.05, E("a5", 21) + 0.2, "b_golf_salon", 2.6),      # "cumpleaños, despedida de soltero, despedida de año"
]
BROLL = [(round(a * FPS), round(b * FPS), s, st) for a, b, s, st in BROLL]

# ---------------- 4. Fuentes de cuadros ----------------
def mont(t, p=800):
    f = ImageFont.truetype(f"{FUENTES}/Montserrat.ttf", t); f.set_variation_by_axes([p]); return f
def play(t, p=650):
    f = ImageFont.truetype(f"{FUENTES}/PlayfairDisplay-Italic.ttf", t); f.set_variation_by_axes([p]); return f

class Lector:
    """lee cuadros secuenciales de un video (o carpeta de jpg) a partir de un cuadro dado."""
    def __init__(self): self.src = None; self.pos = -1; self.p = None
    def get(self, src, f):
        if src.startswith("cumple:"):
            d = f"{CUMPLE}/{src.split(':')[1]}"; fs = sorted(os.listdir(d))
            return Image.open(f"{d}/{fs[min(f, len(fs) - 1)]}").convert("RGB")
        if src != self.src or f != self.pos + 1:
            if self.p: self.p.kill()
            self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{f / FPS:.4f}", "-i", f"{SDR}/{src}.mov",
                                       "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
            self.src = src; self.last = None
        b = self.p.stdout.read(W * H * 3); self.pos = f
        if len(b) == W * H * 3: self.last = Image.frombytes("RGB", (W, H), b)
        return self.last
LA, LB = Lector(), Lector()

FOCO = {"a1": (440, 980), "a2": (540, 960), "a3": (540, 960), "a4": (540, 960), "a5": (530, 920)}
def zoom(im, z, cx, cy):
    if z <= 1.001: return im
    w, h = W / z, H / z; x0 = min(max(cx - w / 2, 0), W - w); y0 = min(max(cy - h / 2, 0), H - h)
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))

# color uniforme (misma línea que los reels anteriores: cálido, contraste suave, viñeta)
x = np.linspace(0, 1, 256)
def curva(g, lift, gain):
    s = np.clip(x - 0.04 * np.sin(2 * np.pi * x), 0, 1) ** g; return np.clip(lift + s * (gain - lift), 0, 1)
LUT = [np.round(curva(g, l, k) * 255).astype(np.uint8) for g, l, k in ((0.97, 0.02, 1.0), (1.0, 0.015, 0.99), (1.05, 0.02, 0.95))]
yy, xx = np.mgrid[0:H, 0:W]
VIG = np.clip(1 - 0.32 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.5) / (H * 0.7)) ** 2), 0.6, 1)[..., None].astype(np.float32)
def grade(im):
    a = np.asarray(im); a = np.stack([LUT[c][a[..., c]] for c in range(3)], -1).astype(np.float32)
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32); a = lum[..., None] + (a - lum[..., None]) * 1.08
    return np.clip(a * VIG, 0, 255).astype(np.uint8)

# ---------------- 5. Gráficos ----------------
def ease(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3
def back(t):
    t = min(max(t, 0), 1); return 1 + 2.70158 * (t - 1) ** 3 + 1.70158 * (t - 1) ** 2
def alfa(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a))); return im
def sombra(c, r=16, op=0.55):
    s = Image.new("RGBA", c.size, (0, 0, 0, 0)); s.putalpha(c.getchannel("A").filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(v * op)))
    return Image.alpha_composite(s, c)

def chip(texto, icono=None, sub=None):
    """etiqueta: fondo negro translúcido, barra roja a la izquierda, ícono opcional."""
    f = mont(46, 800); fs = mont(30, 600)
    d0 = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    tw = d0.textlength(texto, font=f); sw = d0.textlength(sub, font=fs) if sub else 0
    iw = 74 if icono else 0; w = int(max(tw, sw) + iw + 78); h = 118 if sub else 96
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), 22, fill=(10, 10, 10, 215))
    d.rounded_rectangle((20, 20, 32, 20 + h), 6, fill=ROJO)
    x = 56
    if icono:
        cy = 20 + h / 2; icono(d, x + 26, cy); x += iw
    if sub:
        d.text((x, 32), texto, font=f, fill=BLANCO); d.text((x, 88), sub, font=fs, fill=(225, 225, 225))
    else:
        d.text((x, 20 + (h - 56) / 2 - 2), texto, font=f, fill=BLANCO)
    return sombra(im, 18, 0.45)

def ico_pin(d, cx, cy):
    d.ellipse((cx - 20, cy - 30, cx + 20, cy + 10), fill=ROJO); d.polygon([(cx - 17, cy - 2), (cx + 17, cy - 2), (cx, cy + 30)], fill=ROJO)
    d.ellipse((cx - 8, cy - 18, cx + 8, cy - 2), fill=(10, 10, 10))
def ico_reloj(d, cx, cy):
    d.ellipse((cx - 27, cy - 27, cx + 27, cy + 27), outline=ROJO, width=6); d.line((cx, cy, cx, cy - 16), fill=BLANCO, width=6); d.line((cx, cy, cx + 13, cy + 6), fill=BLANCO, width=6)
def ico_p(d, cx, cy):
    d.rounded_rectangle((cx - 27, cy - 27, cx + 27, cy + 27), 10, fill=(40, 110, 230)); d.text((cx, cy + 1), "P", font=mont(42, 900), fill=BLANCO, anchor="mm")
def ico_ig(d, cx, cy):
    d.rounded_rectangle((cx - 27, cy - 27, cx + 27, cy + 27), 15, outline=ROJO, width=6); d.ellipse((cx - 12, cy - 12, cx + 12, cy + 12), outline=BLANCO, width=6); d.ellipse((cx + 12, cy - 21, cx + 20, cy - 13), fill=BLANCO)
def ico_tel(d, cx, cy):
    d.rounded_rectangle((cx - 17, cy - 29, cx + 17, cy + 29), 8, outline=ROJO, width=6); d.line((cx - 6, cy + 19, cx + 6, cy + 19), fill=BLANCO, width=5)

CHIPS = [  # (desde, hasta, imagen) en segundos
    (T("a1", 15), E("a1", 17) + 0.6, chip("Lavalle 3288", ico_pin)),
    (T("a1", 19), E("a1", 29) + 0.15, chip("De lunes a lunes", ico_reloj, "desde las 19 h")),
    (T("a2", 19), E("a2", 25) + 0.4, chip("Estacionamiento enfrente", ico_p)),
]
def chip_tel(num):
    """número de teléfono destacado: fondo rojo, cifras grandes."""
    f = mont(84, 900); fs = mont(30, 700)
    d0 = ImageDraw.Draw(Image.new("RGB", (1, 1))); tw = d0.textlength(num, font=f)
    w, h = int(tw + 190), 168
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), 34, fill=ROJO + (255,), outline=BLANCO, width=4)
    cx, cy = 20 + 62, 20 + h / 2       # ícono de teléfono
    d.rounded_rectangle((cx - 24, cy - 40, cx + 24, cy + 40), 11, outline=BLANCO, width=7)
    d.line((cx - 9, cy + 26, cx + 9, cy + 26), fill=BLANCO, width=6)
    d.text((20 + 122, 20 + 22), "RESERVAS Y CONSULTAS", font=fs, fill=(255, 225, 225))
    d.text((20 + 118, 20 + 58), num, font=f, fill=BLANCO)
    return sombra(im, 22, 0.6)
TEL_IMG = chip_tel(TELEFONO) if TELEFONO else None
TEL_T = (T("a5", 0), E("a5", 14) + 0.4)
if TELEFONO:
    pass
else:
    CHIPS.append((T("a5", 0), E("a5", 14) + 0.3, chip("@rabbit.posadas", ico_ig, "Escribinos por mensaje")))
CHIP_Y = 1450                        # debajo de los subtítulos: nada tapa la cara del dueño

# título "¡Tenemos EVENTOS!"
def titulo_eventos():
    im = Image.new("RGBA", (W, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((W / 2, 120), "también tenemos", font=play(92), fill=BLANCO, anchor="mm")
    d.text((W / 2, 290), "EVENTOS", font=mont(190, 900), fill=BLANCO, anchor="mm")
    d.rounded_rectangle((W / 2 - 150, 410, W / 2 - 20, 422), 6, fill=VERDE); d.rounded_rectangle((W / 2 + 20, 410, W / 2 + 150, 422), 6, fill=ROJO)
    return sombra(im, 24, 0.75)
TIT = titulo_eventos(); TIT_T = (T("a3", 8), E("a3", 10) + 0.1)

# contador "15 cumpleaños en 7 días"
CONT_T = (T("a3", 13), E("a3", 22) + 0.45)
def contador(t):
    k = ease((t - (T("a3", 19))) / 0.9); num = int(round(15 * k)) if t >= T("a3", 19) else 0
    im = Image.new("RGBA", (W, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((W / 2, 80), "EN 7 DÍAS", font=mont(54, 800), fill=BLANCO, anchor="mm")
    d.text((W / 2, 270), str(num), font=mont(300, 900), fill=ROJO, anchor="mm")
    d.text((W / 2, 455), "cumpleaños", font=play(96), fill=BLANCO, anchor="mm")
    return sombra(im, 24, 0.8)

# lista de eventos que nombra el dueño
LISTA = [("Cumpleaños", T("a5", 15)), ("Despedida de año", T("a5", 19))]
LISTA_FIN = E("a5", 21) - 0.1                    # se van antes de volver al dueño
def item(txt):
    f = mont(56, 800); tw = ImageDraw.Draw(Image.new("RGB", (1, 1))).textlength(txt, font=f)
    im = Image.new("RGBA", (int(tw) + 150, 140), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, int(tw) + 130, 120), 50, fill=(255, 255, 255, 240))
    d.ellipse((46, 56, 74, 84), fill=ROJO); d.text((96, 70), txt, font=f, fill=NEGRO, anchor="lm")
    return sombra(im, 16, 0.45)
ITEMS = [item(t) for t, _ in LISTA]

# subtítulos
F_SUB = mont(68, 800)
def subtitulo(gr, t):
    palabras = [p["texto"].upper() for p in gr]
    d0 = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    ws = [d0.textlength(w, font=F_SUB) for w in palabras]; esp = 22
    tot = sum(ws) + esp * (len(ws) - 1)
    im = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    x = (W - tot) / 2
    for w, ancho, p in zip(palabras, ws, gr):
        if p["t0"] <= t < max(p["t1"], p["t0"] + 0.12):
            d.rounded_rectangle((x - 14, 52, x + ancho + 14, 150), 18, fill=ROJO)
        d.text((x, 100), w, font=F_SUB, fill=BLANCO, anchor="lm"); x += ancho + esp
    return sombra(im, 10, 0.85)
SUB_Y = 1300

def entrada(t, t0, t1, dur=0.35):
    return ease((t - t0) / dur) * (1 - ease((t - t1) / 0.25))

# placa final
logo = Image.open(f"{AQUI}/logo.png").convert("RGBA"); LW = 780
logo = logo.resize((LW, round(logo.height * LW / logo.width)), Image.LANCZOS)
def placa_txt():
    im = Image.new("RGBA", (W, 580), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((W / 2, 70), "¡Te esperamos!", font=play(104), fill=BLANCO, anchor="mm")
    d.text((W / 2, 200), "CUMPLEAÑOS · REUNIONES · EVENTOS", font=mont(36, 700), fill=(235, 235, 235), anchor="mm")
    d.rounded_rectangle((W / 2 - 260, 270, W / 2 + 260, 360), 45, fill=ROJO)
    d.text((W / 2, 315), "@rabbit.posadas", font=mont(46, 800), fill=BLANCO, anchor="mm")
    d.text((W / 2, 440), TELEFONO, font=mont(64, 900), fill=BLANCO, anchor="mm")
    d.text((W / 2, 510), "Lavalle 3288", font=mont(34, 600), fill=(225, 225, 225), anchor="mm")
    return sombra(im, 20, 0.7)
PLACA = placa_txt()
GRAD = np.zeros((H, W, 4), np.uint8); GRAD[..., 3] = (np.clip((np.arange(H) - 950) / 700, 0, 1) ** 1.2 * 170)[:, None]
GRAD = Image.fromarray(GRAD, "RGBA")

# ---------------- 6. Render ----------------
def fuente_cuadro(n):
    for a, b, s, st in BROLL:
        if a <= n < b:
            j = round(st * FPS) + (n - a); im = LB.get(s, j)
            z = 1.0 + 0.06 * (n - a) / max(1, b - a)                  # empuje suave
            return zoom(im, z, W / 2, H / 2)
    if n < N_VOZ:
        for k, (c, f0, nf, o) in enumerate(SEGF):
            if o <= n < o + nf:
                im = LA.get(c, f0 + n - o)
                z = 1.0 if k % 2 == 0 else 1.12                         # salto de plano en cada corte
                return zoom(im, z, *FOCO[c])
    j = n - N_VOZ
    return LB.get("b_pared", 30 + j)

enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", f"{SDR}/_video.mp4"], stdin=subprocess.PIPE)
fin_t0 = N_VOZ / FPS
for n in range(TOTAL):
    t = n / FPS
    base = fuente_cuadro(n)
    if n >= N_VOZ:
        base = base.filter(ImageFilter.GaussianBlur(14 * ease((t - fin_t0) / 0.5)))
    fr = Image.fromarray(grade(base)).convert("RGBA")
    if n < N_VOZ:
        fr.alpha_composite(GRAD)
        en_tit = TIT_T[0] - 0.05 <= t <= TIT_T[1] + 0.25
        # título EVENTOS
        a = entrada(t, TIT_T[0], TIT_T[1], 0.3)
        if a > 0:
            s = 0.75 + 0.25 * back((t - TIT_T[0]) / 0.45); tw, th = int(W * s), int(520 * s)
            im = alfa(TIT.resize((tw, th), Image.BICUBIC), a); fr.alpha_composite(im, ((W - tw) // 2, 700 - th // 2))
        # contador
        a = entrada(t, CONT_T[0], CONT_T[1])
        if a > 0: fr.alpha_composite(alfa(contador(t), a), (0, 330 + int(40 * (1 - ease((t - CONT_T[0]) / 0.35)))))
        # lista de eventos
        for k, (img, (_, t0)) in enumerate(zip(ITEMS, LISTA)):
            a = entrada(t, t0, LISTA_FIN, 0.3)
            if a > 0:
                dx = int(-120 * (1 - ease((t - t0) / 0.35)))
                fr.alpha_composite(alfa(img, a), ((W - img.width) // 2 + dx, 560 + k * 150))
        # etiquetas
        for t0, t1, img in CHIPS:
            a = entrada(t, t0, t1)
            if a > 0:
                dy = int(40 * (1 - ease((t - t0) / 0.35))); fr.alpha_composite(alfa(img, a), ((W - img.width) // 2, CHIP_Y + dy))
        # teléfono destacado (con un leve pulso)
        if TEL_IMG is not None:
            a = entrada(t, TEL_T[0], TEL_T[1], 0.3)
            if a > 0:
                s = (0.7 + 0.3 * back((t - TEL_T[0]) / 0.45)) * (1 + 0.025 * np.sin(2 * np.pi * 1.4 * max(0, t - TEL_T[0] - 0.5)))
                im = alfa(TEL_IMG.resize((int(TEL_IMG.width * s), int(TEL_IMG.height * s)), Image.BICUBIC), a)
                fr.alpha_composite(im, ((W - im.width) // 2, 1525 - im.height // 2))
        # subtítulos
        if not en_tit:
            for k, gr in enumerate(GRUPOS):
                g0 = gr[0]["t0"] - 0.05; g1 = GRUPOS[k + 1][0]["t0"] - 0.05 if k + 1 < len(GRUPOS) else gr[-1]["t1"] + 0.3
                g1 = min(g1, gr[-1]["t1"] + 0.6)
                if g0 <= t < g1:
                    s = 0.9 + 0.1 * back((t - g0) / 0.18); im = subtitulo(gr, t)
                    if s < 0.999:
                        im = im.resize((int(W * s), int(200 * s)), Image.BICUBIC)
                    sy = SUB_Y - 55 if TEL_IMG is not None and TEL_T[0] - 0.1 <= t <= TEL_T[1] + 0.3 else SUB_Y
                    fr.alpha_composite(im, ((W - im.width) // 2, sy + (200 - im.height) // 2)); break
    else:
        p = ease((t - fin_t0 - 0.15) / 0.6)
        if p > 0:
            s = 0.85 + 0.15 * back((t - fin_t0 - 0.15) / 0.7); lw, lh = int(logo.width * s), int(logo.height * s)
            fr.alpha_composite(alfa(logo.resize((lw, lh), Image.LANCZOS), p), ((W - lw) // 2, 640 - lh // 2))
        a = ease((t - fin_t0 - 0.6) / 0.5)
        if a > 0: fr.alpha_composite(alfa(PLACA, a), (0, 960 + int(40 * (1 - a))))
    if n >= TOTAL - 10:
        fr = Image.blend(fr, Image.new("RGBA", (W, H), (0, 0, 0, 255)), (n - (TOTAL - 10)) / 10)
    enc.stdin.write(fr.convert("RGB").tobytes())
enc.stdin.close(); enc.wait()

# ---------------- 7. Audio: voz limpia cortada igual que la imagen ----------------
def leer(c):
    w = wave.open(f"{SDR}/{c}_clean.wav"); return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
voz = np.zeros(TOTAL * SPF, np.float32); cache = {}
for c, f0, nf, o in SEGF:
    a = cache.setdefault(c, leer(c)); x = a[f0 * SPF:(f0 + nf) * SPF].copy()
    r = min(240, len(x) // 2); x[:r] *= np.linspace(0, 1, r); x[-r:] *= np.linspace(1, 0, r)
    voz[o * SPF:o * SPF + len(x)] = x
tmp = f"{SDR}/_voz.wav"
with wave.open(tmp, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(voz, -1, 1) * 32767).astype(np.int16).tobytes())
d_fin = FIN_CARD
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{SDR}/_video.mp4", "-i", tmp, "-ss", "1", "-i", f"{SDR}/b_pared.mov",
                "-filter_complex",
                f"[1:a]loudnorm=I=-14:TP=-1.5:LRA=7[v];"
                f"[2:a]aformat=channel_layouts=mono,highpass=f=100,volume=0.18,afade=t=in:d=0.6,afade=t=out:st={d_fin - 1.0:.2f}:d=1.0,adelay={int(fin_t0 * 1000)}[amb];"
                f"[v][amb]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={TOTAL / FPS - 0.4:.2f}:d=0.4[a]",
                "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart", SALIDA], check=True)
print("listo", SALIDA, round(TOTAL / FPS, 2), "s")
