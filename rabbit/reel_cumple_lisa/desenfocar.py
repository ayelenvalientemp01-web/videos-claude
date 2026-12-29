"""Desenfoca las caras de los chicos (menos la cumpleañera) en clips/ y fotos/ -> clips_blur/, fotos_blur/.
Detección: YuNet; reconocimiento de la cumpleañera: SFace comparando con su cara en fotos/p4.jpg.
En los videos se mantienen las cajas unos cuadros antes/después para que no 'parpadee'."""
import os, sys, glob, cv2, numpy as np
M = sys.argv[1]  # carpeta con yunet.onnx y sface.onnx
det = cv2.FaceDetectorYN.create(f"{M}/yunet.onnx", "", (320, 320), 0.5, 0.3, 5000)
rec = cv2.FaceRecognizerSF.create(f"{M}/sface.onnx", "")
def caras(img):
    h, w = img.shape[:2]; det.setInputSize((w, h)); _, f = det.detect(img); return [] if f is None else list(f)
def emb(img, f): return rec.feature(rec.alignCrop(img, f))
ref_img = cv2.imread("fotos/p4.jpg"); fs = caras(ref_img)
ref = min(fs, key=lambda f: (f[0] + f[2] / 2 - 432) ** 2 + (f[1] + f[3] / 2 - 693) ** 2); REF = emb(ref_img, ref)
print("referencia", ref[:4])
def puntaje(img, f):
    if f[3] < 28: return -1
    return rec.match(REF, emb(img, f), cv2.FaceRecognizerSF_FR_COSINE)
def marcar(img, fs):
    """solo una cara por cuadro puede ser ella: la de mayor parecido, si supera el umbral."""
    p = [puntaje(img, f) for f in fs]; k = int(np.argmax(p)) if p else -1
    return [(tuple(f[:4]), i == k and p[i] > 0.42) for i, f in enumerate(fs)]
def borrar(img, cajas):
    out = img.copy(); h, w = img.shape[:2]
    for (x, y, bw, bh) in cajas:
        cx, cy = x + bw / 2, y + bh / 2; rx, ry = bw * .75, bh * .85
        x0, y0, x1, y1 = int(max(0, cx - rx)), int(max(0, cy - ry)), int(min(w, cx + rx)), int(min(h, cy + ry))
        if x1 <= x0 or y1 <= y0: continue
        roi = img[y0:y1, x0:x1]; k = max(15, int(bw * .5) | 1)
        bl = cv2.GaussianBlur(cv2.resize(cv2.resize(roi, (max(1, roi.shape[1] // 14), max(1, roi.shape[0] // 14)), interpolation=cv2.INTER_AREA), (roi.shape[1], roi.shape[0])), (k * 2 + 1, k * 2 + 1), 0)
        m = np.zeros(roi.shape[:2], np.float32); cv2.ellipse(m, (int(cx - x0), int(cy - y0)), (int(rx * .92), int(ry * .92)), 0, 0, 360, 1, -1)
        m = cv2.GaussianBlur(m, (31, 31), 0)[..., None]
        out[y0:y1, x0:x1] = (roi * (1 - m) + bl * m).astype(np.uint8)
    return out
def proc_img(img):
    return [b for b, e in marcar(img, caras(img)) if not e]
os.makedirs("fotos_blur", exist_ok=True)
for p in glob.glob("fotos/*.jpg"):
    img = cv2.imread(p); c = proc_img(img); print(p, len(c)); cv2.imwrite(p.replace("fotos/", "fotos_blur/"), borrar(img, c), [cv2.IMWRITE_JPEG_QUALITY, 95])
for d in sorted(glob.glob("clips/*")):
    n = os.path.basename(d); fr = sorted(glob.glob(f"{d}/*.jpg")); os.makedirs(f"clips_blur/{n}", exist_ok=True)
    C = []; ELLA = []
    for p in fr:
        img = cv2.imread(p); C.append(marcar(img, caras(img)))
    # si una cara fue reconocida como ella en la mayoría de cuadros vecinos, se respeta; el resto se desenfoca
    for i, p in enumerate(fr):
        cajas = []
        for j in range(max(0, i - 6), min(len(fr), i + 7)):
            for (b, ella) in C[j]:
                if ella: continue
                # no desenfocar si cerca hay una detección de ella en este cuadro
                cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2
                if any(e and abs(cx - (bb[0] + bb[2] / 2)) < bb[2] and abs(cy - (bb[1] + bb[3] / 2)) < bb[3] for k in range(max(0, i - 8), min(len(fr), i + 9)) for (bb, e) in C[k]): continue
                cajas.append(b)
        img = cv2.imread(p); cv2.imwrite(p.replace("clips/", "clips_blur/"), borrar(img, cajas), [cv2.IMWRITE_JPEG_QUALITY, 95])
    print(n, len(fr), sum(1 for c in C for b, e in c if e), "detecciones de ella")
