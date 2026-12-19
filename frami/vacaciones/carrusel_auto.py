"""Carrusel FRAMI (5 placas 1080x1350): "Antes de salir de vacaciones, ¿ya revisaste tu auto?".

Adaptación de la idea que pasó la dueña, con identidad FRAMI: azul profundo, acento amarillo en
serif itálica (Fraunces) y Poppins; estética editorial y seria. Hilo conductor: un "checklist de
viaje" con barra de progreso, íconos de línea fina y una ruta en perspectiva en la portada.

Uso: python3 carrusel_auto.py <dir_fuentes> <dir_salida>
"""
import math
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1350
K = 2
AZUL = (10, 12, 82)
AZUL_OSC = (5, 7, 44)
ROJO = (226, 12, 52)
AMARILLO = (247, 200, 30)
BLANCO = (255, 255, 255)
CELESTE = (178, 190, 236)
TENUE = (120, 132, 196)
M = 96


class F:
    ARCH = {"Ser": "Fraunces-BlackItalic.ttf"}

    def __init__(self, d):
        self.d, self.c = d, {}

    def __call__(self, nombre, tam):
        key = (nombre, int(tam * K))
        if key not in self.c:
            self.c[key] = ImageFont.truetype(
                f"{self.d}/{self.ARCH.get(nombre, f'Poppins-{nombre}.ttf')}", int(tam * K))
        return self.c[key]


def k(*v):
    return [x * K for x in v]


def capa():
    return Image.new("RGBA", (W * K, H * K), (0, 0, 0, 0))


YY, XX = np.mgrid[0:H * K, 0:W * K].astype(np.float32)


def fondo(lx, ly, calor=0.0):
    t = YY / (H * K)
    base = np.array(AZUL, np.float32) * (1 - t[..., None]) + np.array(AZUL_OSC, np.float32) * t[..., None]
    g = np.exp(-(((XX - lx * K) / (W * K * 0.55)) ** 2 + ((YY - ly * K) / (H * K * 0.38)) ** 2))
    base = base + (np.array((60, 80, 210), np.float32) - base) * (g * 0.30)[..., None]
    if calor:
        g2 = np.exp(-(((XX - W * K / 2) / (W * K * 0.42)) ** 2 + ((YY - 860 * K) / (H * K * 0.08)) ** 2))
        base = base + (np.array((255, 170, 80), np.float32) - base) * (g2 * calor)[..., None]
    return Image.fromarray(np.clip(base, 0, 255).astype(np.uint8)).convert("RGBA")


def salvar(img, ruta):
    out = img.convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(out, np.float32) + np.random.default_rng(3).normal(0, 1.3, (H, W, 1))
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(ruta)


def espaciado(d, f, x, y, t, tam, color, peso="SemiBold", paso=4.0, anchor="l"):
    fn = f(peso, tam)
    ancho = sum(fn.getlength(c) / K + paso for c in t) - paso
    if anchor == "r":
        x -= ancho
    for c in t:
        d.text(k(x, y), c, font=fn, fill=color, anchor="lm")
        x += fn.getlength(c) / K + paso
    return ancho


def cabecera(d, f, etiqueta, paso=None):
    d.line(k(M, 110, M + 40, 110), fill=AMARILLO, width=int(3 * K))
    espaciado(d, f, M + 56, 110, etiqueta, 24, AMARILLO)
    if paso is not None:                       # barra de progreso de 3 tramos
        x1 = W - M
        for i in range(3):
            xa = x1 - (3 - i) * 74 + 10
            d.rounded_rectangle(k(xa, 106, xa + 62, 114), radius=4 * K,
                                fill=AMARILLO if i <= paso else (60, 70, 140))
        espaciado(d, f, x1 - 3 * 74 - 8, 110, f"0{paso + 1} / 03", 22, CELESTE, "Medium", 2, "r")


def titulo(d, f, x, y, lineas, ancho_max=W - 2 * M, tam=76, inter=1.12):
    """lineas: [(texto, acento)]; el acento va en serif itálica amarilla."""
    fn_n, fn_a = f("Bold", tam), f("Ser", tam * 1.06)
    esc = min(1.0, min(ancho_max / ((fn_a if a else fn_n).getlength(t) / K) for t, a in lineas))
    fn_n, fn_a = f("Bold", tam * esc), f("Ser", tam * 1.06 * esc)
    for t, a in lineas:
        y += tam * esc * inter
        d.text(k(x - (4 if a else 0), y), t, font=fn_a if a else fn_n,
               fill=AMARILLO if a else BLANCO, anchor="ls")
    return y


def deslizar(d, f, y=1262, color=CELESTE):
    x = W - M - 56
    d.text(k(x, y), "Deslizá", font=f("Medium", 28), fill=color, anchor="rm")
    cx, r = x + 34, 26
    d.ellipse(k(cx - r, y - r, cx + r, y + r), outline=color, width=int(2 * K))
    d.line(k(cx - 10, y, cx + 9, y), fill=color, width=int(3 * K))
    d.line(k(cx + 1, y - 8, cx + 10, y, cx + 1, y + 8), fill=color, width=int(3 * K), joint="curve")


def vidrio(img, caja, radio=36, alfa=20):
    L = capa()
    ImageDraw.Draw(L).rounded_rectangle(k(*caja), radius=radio * K, fill=(255, 255, 255, alfa),
                                        outline=(255, 255, 255, 46), width=int(1.5 * K))
    img.alpha_composite(L)


def brillo(img, cx, cy, r, color=AMARILLO, alfa=70):
    L = capa()
    ImageDraw.Draw(L).ellipse(k(cx - r, cy - r, cx + r, cy + r), fill=color + (alfa,))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(r * 0.6 * K)))


# ------------------------------------------------------------------ íconos de línea
LW = 9


def ic_bateria(d, cx, cy):
    w, h = 300, 190
    x0, y0 = cx - w / 2, cy - h / 2 + 20
    for tx in (x0 + 52, x0 + w - 52 - 54):
        d.rounded_rectangle(k(tx, y0 - 34, tx + 54, y0 + 4), radius=8 * K, outline=BLANCO,
                            width=int(LW * K))
    d.rounded_rectangle(k(x0, y0, x0 + w, y0 + h), radius=26 * K, outline=BLANCO, width=int(LW * K))
    d.line(k(x0 + 40, y0 + 46, x0 + 76, y0 + 46), fill=BLANCO, width=int(LW * K))
    d.line(k(x0 + 58, y0 + 28, x0 + 58, y0 + 64), fill=BLANCO, width=int(LW * K))
    d.line(k(x0 + w - 76, y0 + 46, x0 + w - 40, y0 + 46), fill=BLANCO, width=int(LW * K))
    # nivel de carga
    for i in range(4):
        bx = x0 + 44 + i * 56
        d.rounded_rectangle(k(bx, y0 + 98, bx + 40, y0 + 158), radius=7 * K,
                            fill=AMARILLO if i < 3 else None,
                            outline=AMARILLO, width=int(4 * K))


def ic_freno(d, cx, cy):
    R = 150
    d.ellipse(k(cx - R, cy - R, cx + R, cy + R), outline=BLANCO, width=int(LW * K))
    d.ellipse(k(cx - 58, cy - 58, cx + 58, cy + 58), outline=BLANCO, width=int(LW * K))
    d.ellipse(k(cx - 16, cy - 16, cx + 16, cy + 16), fill=BLANCO)
    for i in range(5):
        a = math.radians(-90 + i * 72)
        px, py = cx + 36 * math.cos(a), cy + 36 * math.sin(a)
        d.ellipse(k(px - 6, py - 6, px + 6, py + 6), fill=BLANCO)
    for i in range(14):                               # ventilación del disco
        a = math.radians(i * 360 / 14 + 8)
        p0 = (cx + 86 * math.cos(a), cy + 86 * math.sin(a))
        p1 = (cx + 122 * math.cos(a + 0.18), cy + 122 * math.sin(a + 0.18))
        d.line(k(*p0, *p1), fill=CELESTE, width=int(5 * K))
    # mordaza (pinza) en amarillo, abrazando el disco arriba a la derecha
    pts = []
    for ang in np.linspace(-72, -18, 24):
        a = math.radians(ang)
        pts.append((cx + (R + 14) * math.cos(a), cy + (R + 14) * math.sin(a)))
    for ang in np.linspace(-18, -72, 24):
        a = math.radians(ang)
        pts.append((cx + (R - 30) * math.cos(a), cy + (R - 30) * math.sin(a)))
    d.polygon([(x * K, y * K) for x, y in pts], fill=AMARILLO)


def ic_neumatico(d, cx, cy):
    R = 150
    d.ellipse(k(cx - R, cy - R, cx + R, cy + R), outline=BLANCO, width=int(LW * K))
    d.ellipse(k(cx - 96, cy - 96, cx + 96, cy + 96), outline=BLANCO, width=int(LW * K))
    d.ellipse(k(cx - 26, cy - 26, cx + 26, cy + 26), outline=BLANCO, width=int(7 * K))
    for i in range(5):                                # rayos de la llanta
        a = math.radians(-90 + i * 72)
        d.line(k(cx + 30 * math.cos(a), cy + 30 * math.sin(a), cx + 90 * math.cos(a),
                 cy + 90 * math.sin(a)), fill=BLANCO, width=int(7 * K))
    for i in range(28):                               # dibujo de la banda
        a = math.radians(i * 360 / 28)
        d.line(k(cx + 112 * math.cos(a), cy + 112 * math.sin(a), cx + 136 * math.cos(a + 0.06),
                 cy + 136 * math.sin(a + 0.06)), fill=CELESTE, width=int(5 * K))
    # manómetro
    gx, gy, gr = cx + 118, cy + 112, 46
    d.ellipse(k(gx - gr - 10, gy - gr - 10, gx + gr + 10, gy + gr + 10), fill=AZUL_OSC)
    d.ellipse(k(gx - gr, gy - gr, gx + gr, gy + gr), outline=AMARILLO, width=int(8 * K))
    d.arc(k(gx - 28, gy - 28, gx + 28, gy + 28), 150, 390, fill=(247, 200, 30), width=int(4 * K))
    d.line(k(gx, gy, gx + 22, gy - 17), fill=AMARILLO, width=int(6 * K))
    d.ellipse(k(gx - 8, gy - 8, gx + 8, gy + 8), fill=AMARILLO)


def check(d, cx, cy, r=20, fondo=AMARILLO, tinta=AZUL):
    d.ellipse(k(cx - r, cy - r, cx + r, cy + r), fill=fondo)
    d.line(k(cx - r * 0.45, cy + r * 0.02, cx - r * 0.1, cy + r * 0.38, cx + r * 0.48, cy - r * 0.36),
           fill=tinta, width=int(r * 0.22 * K), joint="curve")


# ------------------------------------------------------------------ portada
def ruta(img):
    """Ruta en perspectiva hacia el horizonte (abajo), con línea central amarilla punteada."""
    L = capa()
    d = ImageDraw.Draw(L)
    vx, vy = W / 2, 860
    d.line(k(0, vy, W, vy), fill=(255, 255, 255, 38), width=int(2 * K))
    asf = [(vx - 6, vy), (vx + 6, vy), (W + 260, H), (-260, H)]
    d.polygon([(x * K, y * K) for x, y in asf], fill=(255, 255, 255, 10))
    for bx in (-260, W + 260):
        d.line(k(vx, vy, bx, H), fill=(255, 255, 255, 150), width=int(4 * K))
    # líneas laterales finas extra (banquinas)
    for bx in (-700, W + 700):
        d.line(k(vx, vy, bx, H), fill=(255, 255, 255, 50), width=int(2 * K))
    # punteado central con perspectiva
    z = 0.0
    for i in range(14):
        t0 = (i * 2) / 26
        t1 = (i * 2 + 1) / 26
        e0, e1 = t0 ** 2.2, t1 ** 2.2
        if e0 > 1:
            break
        y0, y1 = vy + (H - vy) * e0, vy + (H - vy) * min(e1, 1)
        w0, w1 = 2 + 22 * e0, 2 + 22 * min(e1, 1)
        d.polygon(k(vx - w0 / 2, y0, vx + w0 / 2, y0, vx + w1 / 2, y1, vx - w1 / 2, y1),
                  fill=AMARILLO + (235,))
    img.alpha_composite(L)


def placa1(f, salida):
    img = fondo(820, 240, calor=0.22)
    ruta(img)
    d = ImageDraw.Draw(img)
    cabecera(d, f, "CHECKLIST DE VIAJE")
    y = titulo(d, f, M, 200, [("Antes de salir", False), ("de vacaciones,", False),
                               ("¿ya revisaste", True), ("tu auto?", True)], tam=96, inter=1.1)
    d.line(k(M, y + 54, M + 70, y + 54), fill=ROJO, width=int(5 * K))
    d.text(k(M, y + 120), "3 controles que hacen la", font=f("Medium", 38), fill=CELESTE, anchor="ls")
    d.text(k(M, y + 170), "diferencia en el viaje.", font=f("Medium", 38), fill=CELESTE, anchor="ls")
    deslizar(d, f, 1262, BLANCO)
    salvar(img, f"{salida}/frami_auto_1.png")


# ------------------------------------------------------------------ controles
def control(f, salida, n, nombre, icono, lineas, bajada, items):
    img = fondo(860, 300)
    d = ImageDraw.Draw(img)
    cabecera(d, f, "CHECKLIST DE VIAJE", n)
    # bloque superior: número + rubro (izquierda) / ícono en tarjeta (derecha)
    cx0, cy0, lado = 790, 380, 380
    brillo(img, cx0, cy0, 170, AMARILLO, 40)
    vidrio(img, (cx0 - lado / 2, cy0 - lado / 2, cx0 + lado / 2, cy0 + lado / 2), 48, 18)
    d = ImageDraw.Draw(img)
    icono(d, cx0 - (10 if icono is ic_neumatico else 0), cy0 - (8 if icono is ic_neumatico else 0))
    # número grande en contorno
    fn = f("ExtraBold", 230)
    a1, a2 = Image.new("L", img.size, 0), Image.new("L", img.size, 0)
    ImageDraw.Draw(a1).text(k(M - 8, 400), f"0{n + 1}", font=fn, fill=255, anchor="ls",
                            stroke_width=int(2.5 * K), stroke_fill=255)
    ImageDraw.Draw(a2).text(k(M - 8, 400), f"0{n + 1}", font=fn, fill=255, anchor="ls")
    contorno = Image.fromarray(np.clip(np.asarray(a1, np.int16) - np.asarray(a2, np.int16), 0, 255)
                               .astype(np.uint8))
    L = Image.new("RGBA", img.size, (160, 172, 236, 0))
    L.putalpha(contorno)
    img.alpha_composite(L)
    d = ImageDraw.Draw(img)
    d.line(k(M, 470, M + 40, 470), fill=ROJO, width=int(4 * K))
    espaciado(d, f, M + 56, 470, nombre, 30, BLANCO, "Bold", 5)
    y = titulo(d, f, M, 560, lineas, tam=72, inter=1.12)
    y += 84
    for i, l in enumerate(bajada):
        d.text(k(M, y + i * 50), l, font=f("Medium", 36), fill=CELESTE, anchor="ls")
    # checklist
    ty = 1000
    vidrio(img, (M, ty, W - M, ty + 3 * 76 + 24), 30, 16)
    d = ImageDraw.Draw(img)
    for i, t in enumerate(items):
        cy = ty + 50 + i * 76
        check(d, M + 50, cy, 19)
        d.text(k(M + 92, cy), t, font=f("SemiBold", 32), fill=BLANCO, anchor="lm")
        if i < 2:
            d.line(k(M + 92, cy + 38, W - M - 36, cy + 38), fill=(255, 255, 255, 40),
                   width=int(1.5 * K))
    deslizar(d, f, 1290)
    salvar(img, f"{salida}/frami_auto_{n + 2}.png")


# ------------------------------------------------------------------ cierre
def placa5(f, salida):
    img = fondo(540, 320, calor=0.0)
    d = ImageDraw.Draw(img)
    cabecera(d, f, "LISTO PARA VIAJAR")
    # tres tramos completos + check final
    x = M
    for i, t in enumerate(("Batería", "Frenos", "Neumáticos")):
        check(d, x + 22, 236, 22)
        d.text(k(x + 56, 236), t, font=f("SemiBold", 28), fill=BLANCO, anchor="lm")
        x += 56 + f("SemiBold", 28).getlength(t) / K + 44
    y = titulo(d, f, M, 330, [("Con un auto", False), ("preparado,", False),
                               ("el viaje es más", True), ("tranquilo.", True)], tam=92, inter=1.1)
    d.text(k(M, y + 76), "Hacé los controles con anticipación.", font=f("Medium", 38), fill=CELESTE,
           anchor="ls")
    # tarjeta FRAMI: el seguro también es parte del checklist
    ty = 950
    brillo(img, W - 200, ty + 120, 160, AMARILLO, 30)
    L = capa()
    ImageDraw.Draw(L).rounded_rectangle(k(M, ty, W - M, ty + 300), radius=34 * K, fill=BLANCO)
    img.alpha_composite(L)
    d = ImageDraw.Draw(img)
    d.text(k(M + 48, ty + 82), "Y antes de salir, revisá", font=f("Bold", 42), fill=AZUL, anchor="ls")
    d.text(k(M + 48, ty + 136), "también tu seguro.", font=f("Bold", 42), fill=AZUL, anchor="ls")
    d.text(k(M + 48, ty + 186), "En FRAMI te asesoramos para que viajes cubierto.",
           font=f("Medium", 27), fill=(90, 96, 150), anchor="ls")
    fn = f("Bold", 32)
    t = "3764 886646"
    bw, bh, bx, by = fn.getlength(t) / K + 112, 70, M + 48, ty + 206
    d.rounded_rectangle(k(bx, by, bx + bw, by + bh), radius=bh / 2 * K, fill=ROJO)
    cx, cy, r = bx + 38, by + bh / 2, 17
    d.ellipse(k(cx - r, cy - r, cx + r, cy + r), outline=BLANCO, width=int(3.5 * K))
    d.arc(k(cx - 8, cy - 8, cx + 8, cy + 8), 100, 260, fill=BLANCO, width=int(3.5 * K))
    d.text(k(bx + 70, cy + 1), t, font=fn, fill=BLANCO, anchor="lm")
    d.text(k(W - M - 48, by + bh / 2), "Escribinos", font=f("SemiBold", 28), fill=AZUL, anchor="rm")
    salvar(img, f"{salida}/frami_auto_5.png")


def main():
    fd, salida = sys.argv[1:3]
    f = F(fd)
    placa1(f, salida)
    control(f, salida, 0, "BATERÍA", ic_bateria,
            [("Que el viaje", False), ("no termine", False), ("antes de empezar.", True)],
            ["Revisá el estado de la batería,", "los bornes y su carga."],
            ["Estado general de la batería", "Bornes limpios y ajustados", "Nivel de carga"])
    control(f, salida, 1, "FRENOS", ic_freno,
            [("Si el freno", False), ("responde diferente,", False), ("no lo dejes pasar.", True)],
            ["Hacé revisar pastillas, discos", "y líquido de frenos."],
            ["Pastillas", "Discos", "Líquido de frenos"])
    control(f, salida, 2, "NEUMÁTICOS", ic_neumatico,
            [("Controlá la presión,", False), ("el desgaste y el estado", False),
             ("de tus neumáticos.", True)],
            ["No te olvides de revisar también", "la rueda de auxilio."],
            ["Presión de inflado", "Desgaste de la banda", "Rueda de auxilio"])
    placa5(f, salida)


if __name__ == "__main__":
    main()
