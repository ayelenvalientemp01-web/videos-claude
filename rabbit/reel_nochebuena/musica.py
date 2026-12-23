"""Música navideña instrumental sintetizada: "Deck the Halls" (villancico tradicional galés, dominio público).
Celesta suave + bajo + pad + cascabeles. Uso: python3 musica.py salida.wav [segundos]"""
import sys, wave, numpy as np
SR = 48000; BPM = float(sys.argv[3]) if len(sys.argv) > 3 else 116; BEAT = 60 / BPM
DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 32
N = lambda n: 440 * 2 ** ((n - 69) / 12)
G4, A4, B4, C5, D5, E5, Fs4, D4, Cs5, Fs5, G5 = 67, 69, 71, 72, 74, 76, 66, 62, 73, 78, 79
L1 = [(D5,1.5),(C5,.5),(B4,1),(A4,1),(G4,1),(A4,1),(B4,1),(G4,1)]
L2 = [(A4,.5),(B4,.5),(C5,.5),(A4,.5),(B4,1.5),(A4,.5),(G4,1),(Fs4,1),(G4,4)]
BR = [(A4,1.5),(B4,.5),(C5,1),(A4,1),(B4,1.5),(C5,.5),(D5,1),(A4,1),(B4,.5),(Cs5,.5),(D5,1),(E5,.5),(Fs5,.5),(G5,1),(Fs5,1),(E5,1),(D5,2)]
LF = [(D5,1.5),(C5,.5),(B4,1),(A4,1),(G4,1),(A4,1),(B4,1),(G4,1),(E5,.5),(E5,.5),(E5,.5),(E5,.5),(D5,1.5),(C5,.5),(B4,1),(A4,1),(G4,4)]
MEL = L1 + L2 + L1 + L2 + BR + LF
# acordes cada 2 tiempos
ACO = ["G","D","G","G", "D","G","D","G","G", "G","D","G","G", "D","G","D","G","G",
       "D","D","G","D","A","A","D","D", "G","D","G","G","C","G","D","G","G"]
CH = {"G":[43,55,59,62],"C":[48,55,60,64],"A":[45,57,61,64],"D":[38,54,57,62]}
n = int(DUR * SR); L = np.zeros(n); R = np.zeros(n); t_all = np.arange(n) / SR

def add(buf, x, i0, g=1.0):
    i1 = min(n, i0 + len(x))
    if i1 > i0: buf[i0:i1] += g * x[:i1 - i0]

def celesta(f, d):
    m = int(min(d + 1.6, 3) * SR); t = np.arange(m) / SR
    env = (1 - np.exp(-t / 0.004)) * np.exp(-t / 0.55)
    x = np.sin(2*np.pi*f*t) + 0.35*np.sin(2*np.pi*2*f*t)*np.exp(-t/0.25) + 0.12*np.sin(2*np.pi*3.98*f*t)*np.exp(-t/0.12)
    return x * env

def bajo(f, d):
    m = int(d * SR); t = np.arange(m) / SR
    env = (1 - np.exp(-t / 0.01)) * np.exp(-t / 0.9) * np.minimum(1, (d - t) / 0.05).clip(0)
    return (np.sin(2*np.pi*f*t) + 0.25*np.sin(2*np.pi*2*f*t)) * env

def pad(fs, d):
    m = int(d * SR); t = np.arange(m) / SR
    env = np.minimum(1, t / 0.35) * np.minimum(1, (d - t) / 0.4).clip(0)
    x = sum(np.sin(2*np.pi*f*t + k) + 0.5*np.sin(2*np.pi*f*1.003*t) for k, f in enumerate(fs))
    return x * env / len(fs)

rng = np.random.default_rng(3)
def cascabel():
    m = int(0.18 * SR); t = np.arange(m) / SR
    ruido = rng.standard_normal(m)
    # filtro pasa-altos simple + resonancias metálicas
    x = np.diff(np.concatenate([[0], ruido]))
    x += 0.6*sum(np.sin(2*np.pi*f*t) for f in (5200, 6800, 8100, 9400))
    return x * np.exp(-t / 0.045) * (1 - np.exp(-t / 0.002))

# melodía
t = 0.0
while t < DUR:
    for nota, d in MEL:
        if t >= DUR: break
        x = celesta(N(nota + 12), d * BEAT)
        i = int(t * SR); add(L, x, i, 0.22); add(R, x, i + 180, 0.20)
        t += d * BEAT
# armonía, bajo y cascabeles
comp = 2 * BEAT; k = 0; t = 0.0
while t < DUR:
    c = CH[ACO[k % len(ACO)]]; i = int(t * SR)
    p = pad([N(x) for x in c[1:]], comp); add(L, p, i, 0.07); add(R, p, i, 0.07)
    for b in (0,):
        bx = bajo(N(c[0]), 1.8 * BEAT); add(L, bx, i + int(b * BEAT * SR), 0.16); add(R, bx, i + int(b * BEAT * SR), 0.16)
    for b in range(4):
        cx = cascabel(); g = 0.05 if b % 2 else 0.028
        add(L, cx, i + int(b * BEAT / 2 * SR), g); add(R, cx, i + int(b * BEAT / 2 * SR) + 90, g * 0.9)
    t += comp; k += 1
# reverb simple (ecos difusos)
for buf in (L, R):
    y = buf.copy()
    for dly, g in ((0.031, .35), (0.047, .3), (0.071, .25), (0.113, .2), (0.167, .15)):
        s = int(dly * SR); y[s:] += g * buf[:-s]
    buf[:] = y
st = np.stack([L, R], 1); st /= np.abs(st).max() / 0.8
fade = int(2.0 * SR); st[-fade:] *= np.linspace(1, 0, fade)[:, None]
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
