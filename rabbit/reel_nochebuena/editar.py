"""Reel de Nochebuena de Rabbit: fotos y videos del evento con Papá Noel y Mamá Noel,
textos navideños, nieve suave, destellos dorados y música.

Uso: python3 editar.py salida.mp4   (usa fotos/, clips/, outro/outro.png, fuentes/)
"""
import os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = sys.argv[1]
W, H, FPS = 1080, 1920, 30
XF = 0.32                                   # duración de los fundidos entre tomas
CREMA, ORO = (251, 240, 228), (246, 213, 138)

# ---------------- tomas: (tipo, archivo, duración, modo, centro_x) ----------------
TOMAS = [
    ("foto", "p31", 3.4, "fit", None),      # Papá y Mamá Noel con los chicos frente al cartel de Rabbit
    ("foto", "p09", 2.5, "fit", None),
    ("clip", "c_mama", 2.4, None, None),
    ("foto", "p14", 2.4, "fit", None),
    ("clip", "c_selfie", 2.6, None, None),
    ("foto", "p15", 2.9, "fit", None),     # caja de los deseos
    ("foto", "p18", 2.4, "cover", .42),
    ("clip", "c_abrazo", 2.4, None, None),
    ("foto", "p12", 2.4, "cover", .56),     # Papá y Mamá Noel con los dos nenes
    ("foto", "p25", 2.4, "cover", .50),
    ("clip", "c_nene", 2.6, None, None),
    ("clip", "c_kids", 2.8, None, None),    # zona kids
    ("foto", "p08", 2.4, "cover", .55),     # Papá Noel con la nena
    ("foto", "p26", 2.7, "fit", None),      # mesas: amigos y familias
    ("foto", "p28", 2.4, "fit", None),
    ("foto", "p29", 2.3, "fit", None),
    ("clip", "c_banda", 2.5, None, None),   # música en vivo
    ("foto", "p13", 2.5, "fit", None),
    ("clip", "c_banda2", 2.4, None, None),
    ("foto", "p16", 2.9, "fit", None),      # los dueños y el equipo de Rabbit con Papá y Mamá Noel
    ("outro", "outro", 5.6, None, None),
]
# inicio de cada toma (se solapan XF segundos)
INI = []; t = 0.0
for k, tm in enumerate(TOMAS):
    INI.append(t); t += tm[2] - (XF if k < len(TOMAS) - 1 else 0)
DUR = t; NF = int(round(DUR * FPS))

# ---------------- textos (línea manuscrita, línea serif, línea chica opcional) ----------------
def fuente_playfair(sz):
    f = ImageFont.truetype(f"{AQUI}/fuentes/PlayfairDisplay.ttf", sz)
    try: f.set_variation_by_axes([500])
    except Exception: pass
    return f
SCRIPT = lambda sz: ImageFont.truetype(f"{AQUI}/fuentes/Ephesis-Regular.ttf", sz)
MONT = lambda sz: ImageFont.truetype(f"{AQUI}/fuentes/Montserrat.ttf", sz)

def tarjeta(l1, l2, l3=None, s1=150, s2=104):
    im = Image.new("RGBA", (W, 430), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.text((W / 2 - 8, 120), l1, font=SCRIPT(s1), fill=CREMA, anchor="ms")
    d.text((W / 2, 238), l2, font=fuente_playfair(s2), fill=CREMA, anchor="ms")
    if l3:
        f = MONT(34)
        try: f.set_variation_by_axes([700])
        except Exception: pass
        d.text((W / 2, 300), l3, font=f, fill=CREMA, anchor="ms", spacing=4)
    a = im.getchannel("A")
    sh = Image.new("RGBA", im.size, (40, 0, 0, 0)); sh.putalpha(a.filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .85)))
    sh2 = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh2.putalpha(a.filter(ImageFilter.GaussianBlur(3)).point(lambda v: int(v * .5)))
    out = Image.alpha_composite(sh, sh2); return Image.alpha_composite(out, im)

def rango(i0, i1, a=0.25, b=0.15): return (INI[i0] + a, INI[i1] + TOMAS[i1][2] - XF - b)
TEXTOS = [
    (tarjeta("Así vivimos", "la Navidad en Rabbit", s2=92), rango(0, 0, .35, .05), 255),
    (tarjeta("nos visitaron", "Papá y Mamá Noel", s2=98), rango(1, 2), 1270),
    (tarjeta("con la", "Caja de los Deseos", "PARA LOS MÁS CHICOS", s2=96), rango(5, 6), 1335),
    (tarjeta("comida entre", "amigos y en familia", s2=92), rango(13, 15), 255),
    (tarjeta("y mucha", "música en vivo", s2=104), rango(16, 18), 255),
    (tarjeta("gracias por", "acompañarnos", s2=104), rango(19, 19, .3, .1), 255),
]
TXT_Y = 255

# ---------------- utilidades ----------------
def ease(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def alfa(im, a):
    if a >= 0.999: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a))); return im

def cubrir(im, cx):
    s = max(W / im.width, H / im.height); w, h = int(im.width * s + .5), int(im.height * s + .5)
    im = im.resize((w, h), Image.LANCZOS); x0 = int(min(max(cx * w - W / 2, 0), w - W)); y0 = (h - H) // 2
    return im.crop((x0, y0, x0 + W, y0 + H))

def encajar(im, alto=None, cx=.5):
    """foto completa (sin cortar a nadie) a todo el ancho; arriba y abajo se completa la pantalla con la
    misma foto desenfocada, fundida sin bordes, para que no queden franjas vacías."""
    fondo = cubrir(im, .5).filter(ImageFilter.GaussianBlur(36))
    fondo = Image.blend(fondo, Image.new("RGB", (W, H), (14, 4, 4)), 0.18)
    s = W / im.width if alto is None else alto / im.height; h = int(im.height * s)
    w = int(im.width * s); f = im.resize((w, h), Image.LANCZOS)
    if w > W:
        x0 = int(min(max(cx * w - W / 2, 0), w - W)); f = f.crop((x0, 0, x0 + W, h)); w = W
    y = (H - h) // 2
    m = np.ones((h, w), np.float32); fe = min(170, h // 4)
    r = np.linspace(0, 1, fe) ** 1.2; m[:fe] *= r[:, None]; m[-fe:] *= r[::-1][:, None]
    fondo.paste(f, ((W - w) // 2, y), Image.fromarray((m * 255).astype(np.uint8))); return fondo

BASE = {}
for k, (tipo, nombre, d, modo, cx) in enumerate(TOMAS):
    if tipo == "foto":
        im = Image.open(f"{AQUI}/fotos/{nombre}.jpg").convert("RGB")
        im = cubrir(im, cx) if modo == "cover" else encajar(im, 1300, cx) if modo == "medio" else encajar(im)
        BASE[k] = im.resize((int(W * 1.1), int(H * 1.1)), Image.LANCZOS)   # margen para el zoom lento

def kenburns(k, u):
    """zoom lento hacia adentro o afuera (alternado), con un leve paneo."""
    im = BASE[k]; z0, z1 = (1.0, 1.08) if k % 2 == 0 else (1.08, 1.0)
    if TOMAS[k][0] == "outro": z0, z1 = 1.0, 1.05
    z = z0 + (z1 - z0) * (u * u * (3 - 2 * u)); s = 1.1 / z
    w, h = W * s, H * s; px = (0.5 + (0.03 if k % 3 == 0 else -0.03) * (u - .5))
    x0 = (im.width - w) * px; y0 = (im.height - h) * 0.5
    return im.resize((W, H), Image.BICUBIC, box=(x0, y0, x0 + w, y0 + h))

class Clip:
    def __init__(self, ruta): self.ruta = ruta; self.p = None; self.n = -1; self.last = None
    def frame(self, i):
        if self.p is None or i != self.n + 1:
            if self.p: self.p.kill()
            self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", f"{i / FPS:.4f}", "-i", self.ruta, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
        b = self.p.stdout.read(W * H * 3); self.n = i
        if len(b) == W * H * 3: self.last = Image.frombytes("RGB", (W, H), b)
        return self.last
CLIPS = {k: Clip(f"{AQUI}/clips/{n}.mp4") for k, (tp, n, *_ ) in enumerate(TOMAS) if tp == "clip"}

def toma(k, t):
    tl = t - INI[k]; u = min(max(tl / TOMAS[k][2], 0), 1)
    if TOMAS[k][0] == "clip":
        im = CLIPS[k].frame(int(tl * FPS))
        z = 1.0 + 0.04 * u; w, h = W / z, H / z
        return im.resize((W, H), Image.BICUBIC, box=((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2))
    return kenburns(k, u)

# color común + viñeta
yy, xx = np.mgrid[0:H, 0:W]
VIG = np.clip(1 - 0.28 * (((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H * 0.5) / (H * 0.72)) ** 2), 0.62, 1)[..., None].astype(np.float32)
GRAD = (np.clip(1 - yy / 820.0, 0, 1) ** 1.6)[..., None].astype(np.float32)     # oscurece arriba para los textos
GRADB = (np.clip((yy - 1050) / 870.0, 0, 1) ** 1.3)[..., None].astype(np.float32)  # y abajo

# nieve y destellos
rng = np.random.default_rng(7)
NIEVE = [dict(x=rng.uniform(0, W), y=rng.uniform(-H, H), v=rng.uniform(50, 110), r=int(rng.integers(3, 8)),
              a=rng.uniform(0.35, 0.75), w=rng.uniform(0.3, 0.9), fa=rng.uniform(0, 6.28)) for _ in range(40)]
def copo(r):
    im = Image.new("RGBA", (r * 6, r * 6), (0, 0, 0, 0)); ImageDraw.Draw(im).ellipse((r * 2, r * 2, r * 4, r * 4), fill=(255, 255, 255, 255))
    return im.filter(ImageFilter.GaussianBlur(r * 0.45))
COPOS = {r: copo(r) for r in range(3, 8)}
def destello(r):
    s_ = r * 4; im = Image.new("RGBA", (s_, s_), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = s_ / 2; pts = []
    for q in range(8):
        ang = q * np.pi / 4 - np.pi / 2; rr = r * 1.7 if q % 2 == 0 else r * 0.16
        pts.append((c + rr * np.cos(ang), c + rr * np.sin(ang)))
    d.polygon(pts, fill=ORO + (255,)); return Image.alpha_composite(im.filter(ImageFilter.GaussianBlur(r * 0.5)), im)
DEST = {r: destello(r) for r in (8, 12, 18, 26)}
PUNTOS = [(250, 300, 18), (835, 285, 26), (880, 420, 12), (205, 470, 12), (540, 222, 8), (760, 520, 8)]


# ---------------- cierre animado: el logo entra con rebote, cae el gorro, aparecen los textos ----------------
def _capa(n): return Image.open(f"{AQUI}/outro/capas/{n}.png").convert("RGBA")
CAP = {n: _capa(n) for n in ("fondo", "ramas", "luces", "logo", "gorro", "destellos", "feliz", "noche", "gracias", "delante")}
def _recorte(im):
    b = im.getbbox(); return im.crop(b), b
LOGO, LB = _recorte(CAP["logo"]); GORRO, GB = _recorte(CAP["gorro"])
LC = ((LB[0] + LB[2]) / 2, (LB[1] + LB[3]) / 2)
def back(x, c=1.9):
    x = min(max(x, 0), 1); return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def rebote(x):
    x = min(max(x, 0), 1); n, d = 7.5625, 2.75
    if x < 1 / d: return n * x * x
    if x < 2 / d: x -= 1.5 / d; return n * x * x + .75
    if x < 2.5 / d: x -= 2.25 / d; return n * x * x + .9375
    x -= 2.625 / d; return n * x * x + .984375
def pegar(fr, im, a, dx, dy):
    """pega una capa a pantalla completa desplazada (dx, dy), recortando lo que sale."""
    if a <= .01: return
    im = alfa(im, a) if a < .999 else im
    c = Image.new("RGBA", (W, H), (0, 0, 0, 0)); c.paste(im, (int(dx), int(dy))); fr.alpha_composite(c)
yo, xo = np.mgrid[0:H, 0:W]; DIST = np.hypot(xo - LC[0], yo - LC[1]).astype(np.float32)
CHISPAS = [dict(ang=q * 2 * np.pi / 14 + rng.uniform(-.2, .2), v=rng.uniform(260, 420), r=int(rng.choice([8, 12, 18]))) for q in range(14)]

def cierre(tl, previo):
    # fondo rojo que se abre en círculo desde el centro sobre la última foto
    z = 1.06 - 0.06 * ease(tl / 4.5); w_, h_ = W / z, H / z
    fr = CAP["fondo"].convert("RGB").resize((W, H), Image.BICUBIC, box=((W - w_) / 2, (H - h_) / 2, (W + w_) / 2, (H + h_) / 2)).convert("RGBA")
    r = ease(tl / .9) * 1500
    if r < 1500:
        m = np.clip((r - DIST) / 90.0, 0, 1)
        fr = Image.composite(fr, previo.convert("RGBA"), Image.fromarray((m * 255).astype(np.uint8)))
        # aro de luz dorada en el borde del círculo
        ar = np.asarray(fr).astype(np.float32); k_ = np.exp(-((DIST - r + 40) / 22.0) ** 2) * .85 * (1 - ease((tl - .6) / .3))
        ar[..., :3] += (np.array(ORO + (255,))[:3] - ar[..., :3]) * k_[..., None]; fr = Image.fromarray(ar.clip(0, 255).astype(np.uint8))
    pegar(fr, CAP["ramas"], ease((tl - .25) / .5), 0, -320 * (1 - ease((tl - .25) / .9)))
    lu = ease((tl - .6) / .5) * (0.82 + 0.18 * np.sin(7 * tl))
    pegar(fr, CAP["luces"], lu, 0, -60 * (1 - ease((tl - .6) / .7)))
    # brillo suave detrás del logo cuando cae
    g = ease((tl - .9) / .3) * (1 - ease((tl - 1.4) / 1.2)) * .55 + .18 * ease((tl - 1.4) / 1.0)
    if g > .01:
        ar = np.asarray(fr).astype(np.float32); k_ = np.clip(1 - DIST / 520, 0, 1) ** 2 * g
        ar[..., :3] += (255 - ar[..., :3]) * k_[..., None] * np.array([.55, .35, .25]); fr = Image.fromarray(ar.clip(0, 255).astype(np.uint8))
    # logo: entra creciendo con rebote y un leve giro; después flota
    u = (tl - .55) / .75
    if u > 0:
        sc = max(back(u), .01); rot = -14 * (1 - ease(u)); bob = 7 * np.sin(2.4 * (tl - 1.3)) * ease((tl - 1.3) / .4)
        im = LOGO.resize((max(1, int(LOGO.width * sc)), max(1, int(LOGO.height * sc))), Image.BICUBIC).rotate(rot, Image.BICUBIC, expand=True)
        # reflejo de luz que cruza el logo
        sv = (tl - 2.9) / .7
        if 0 < sv < 1:
            a_ = np.asarray(im).astype(np.float32); hh, ww = a_.shape[:2]; yy_, xx_ = np.mgrid[0:hh, 0:ww]
            band = np.clip(1 - np.abs((xx_ + yy_ * .5) - (sv * (ww + hh * .5 + 200) - 100)) / 55, 0, 1) * .6
            a_[..., :3] += (255 - a_[..., :3]) * band[..., None]; im = Image.fromarray(a_.clip(0, 255).astype(np.uint8))
        fr.alpha_composite(alfa(im, ease(u * 3)), (int(LC[0] - im.width / 2), int(LC[1] + bob - im.height / 2)))
        # gorro: cae desde arriba sobre la cabeza del conejo
        gu = (tl - 1.15) / .65
        if gu > 0:
            gx = LC[0] + ((GB[0] + GB[2]) / 2 - LC[0]) * sc; gy = LC[1] + ((GB[1] + GB[3]) / 2 - LC[1]) * sc + bob
            gy -= 620 * (1 - rebote(gu)); gr = 18 * (1 - ease(gu))
            gi = GORRO.resize((max(1, int(GORRO.width * sc)), max(1, int(GORRO.height * sc))), Image.BICUBIC).rotate(gr, Image.BICUBIC, expand=True)
            fr.alpha_composite(alfa(gi, ease(gu * 4)), (int(gx - gi.width / 2), int(gy - gi.height / 2)))
    # chispas doradas que salen del logo
    cu = (tl - 1.1) / 1.0
    if 0 < cu < 1:
        for c in CHISPAS:
            d_ = DEST[c["r"]]; dd = 230 + c["v"] * ease(cu); px = LC[0] + np.cos(c["ang"]) * dd; py = LC[1] + np.sin(c["ang"]) * dd * .9
            fr.alpha_composite(alfa(d_, (1 - cu) ** 1.2), (int(px - d_.width / 2), int(py - d_.height / 2)))
    # textos
    fu = (tl - 1.75) / .85
    if fu > 0:
        im = CAP["feliz"]
        if fu < 1:
            m = np.clip((fu * 1300 - np.arange(W)) / 120.0 + 1, 0, 1).astype(np.float32)
            a_ = np.asarray(im).copy(); a_[..., 3] = (a_[..., 3] * m[None, :]).astype(np.uint8); im = Image.fromarray(a_)
        fr.alpha_composite(im)
    nu = (tl - 2.25) / .6
    pegar(fr, CAP["noche"], ease(nu), 0, 34 * (1 - ease(nu)))
    gu2 = (tl - 2.8) / .6
    pegar(fr, CAP["gracias"], ease(gu2), 0, 24 * (1 - ease(gu2)))
    tw = ease((tl - 2.0) / .5) * (.55 + .45 * np.sin(5 * tl) ** 2)
    pegar(fr, CAP["destellos"], tw, 0, 0)
    pegar(fr, CAP["delante"], ease((tl - .35) / .5), 0, 340 * (1 - ease((tl - .35) / .9)))
    return fr.convert("RGB")

enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", f"{AQUI}/_video.mp4"], stdin=subprocess.PIPE)
for f in range(NF):
    t = f / FPS
    act = [k for k in range(len(TOMAS)) if INI[k] - 1e-6 <= t < INI[k] + TOMAS[k][2]]
    k = act[-1]
    if TOMAS[k][0] == "outro":
        tl = t - INI[k]; previo = toma(k - 1, t) if tl < .95 else None
        if previo is not None:
            pa = np.asarray(previo).astype(np.float32) * VIG; previo = Image.fromarray(pa.clip(0, 255).astype(np.uint8))
        fr = cierre(tl, previo)
    else:
        fr = toma(k, t)
        if len(act) > 1:
            a = ease((t - INI[act[-1]]) / XF); fr = Image.blend(toma(act[0], t), fr, a)
    es_outro = TOMAS[k][0] == "outro"
    arr = np.asarray(fr).astype(np.float32)
    if not es_outro:
        ta = max([ease((t - a0) / .45) * (1 - ease((t - a1) / .3)) for _, (a0, a1), ty in TEXTOS if ty < 900] + [0])
        tb = max([ease((t - a0) / .45) * (1 - ease((t - a1) / .3)) for _, (a0, a1), ty in TEXTOS if ty >= 900] + [0])
        arr = arr * VIG * (1 - 0.5 * ta * GRAD) * (1 - 0.55 * tb * GRADB)
    fr = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    # textos
    for im, (a0, a1), TXT_Y in TEXTOS:
        if a0 - .01 <= t <= a1 + .3:
            a = ease((t - a0) / .5) * (1 - ease((t - a1) / .3)); dy = int(26 * (1 - ease((t - a0) / .6)))
            fr.alpha_composite(alfa(im, a), (0, TXT_Y + dy))
            for q, (px, py, r) in enumerate(PUNTOS):
                ph = (t - a0) * 1.6 + q * 0.29; b = max(0.0, np.sin(np.pi * (ph % 1))) * a
                if b > .05:
                    d_ = DEST[r]; sc = .55 + .45 * b; d_ = d_.resize((max(1, int(d_.width * sc)), max(1, int(d_.height * sc))), Image.BICUBIC)
                    fr.alpha_composite(alfa(d_, b), (int(px - d_.width / 2), int(py + TXT_Y - 255 - d_.height / 2)))
    # nieve
    for c in NIEVE:
        y = (c["y"] + c["v"] * t) % (H + 100) - 50; x_ = c["x"] + 24 * np.sin(c["w"] * t + c["fa"])
        im = COPOS[c["r"]]; fr.alpha_composite(alfa(im, c["a"] * (0.6 if es_outro else 1)), (int(x_ - im.width / 2), int(y - im.height / 2)))
    # fundido a negro final
    out = np.asarray(fr.convert("RGB")).astype(np.float32)
    if t < 0.4: out *= ease(t / 0.4)
    if t > DUR - 0.6: out *= max(0, (DUR - t) / 0.6)
    enc.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
    if f % 150 == 0: print(f"{f}/{NF}", flush=True)
enc.stdin.close(); enc.wait()

# música: el villancico se ajusta para terminar justo antes del final
bpm = 70 * 60 / (DUR - 1.2)
subprocess.run([sys.executable, f"{AQUI}/musica.py", f"{AQUI}/_musica.wav", f"{DUR:.2f}", f"{bpm:.3f}"], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{AQUI}/_video.mp4", "-i", f"{AQUI}/_musica.wav",
                "-af", f"loudnorm=I=-14:TP=-1.5:LRA=7,afade=t=out:st={DUR - 1.6:.2f}:d=1.6", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                "-ar", "48000", "-shortest", "-movflags", "+faststart", SALIDA], check=True)
print("listo", SALIDA, f"{DUR:.1f}s")
