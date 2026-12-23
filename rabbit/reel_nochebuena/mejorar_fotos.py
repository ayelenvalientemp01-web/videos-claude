"""Mejora de las fotos del evento: reducción de ruido suave, contraste local, color cálido y nitidez.
No se retoca ninguna cara: solo ajustes globales de imagen. Uso: python3 mejorar_fotos.py src fotos"""
import sys, os, glob, cv2, numpy as np
src, dst = sys.argv[1:3]; os.makedirs(dst, exist_ok=True)
for p in sorted(glob.glob(f"{src}/p*.jpg")):
    im = cv2.imread(p)
    im = cv2.fastNlMeansDenoisingColored(im, None, 4, 5, 7, 21)
    lab = cv2.cvtColor(im, cv2.COLOR_BGR2LAB); L, A, B = cv2.split(lab)
    L = cv2.createCLAHE(clipLimit=1.35, tileGridSize=(8, 8)).apply(L)
    f = L.astype(np.float32) / 255
    f = f + 0.10 * f * (1 - f) * 2 * (f < .5)          # levanta un poco las sombras
    L = np.clip(f * 255, 0, 255).astype(np.uint8)
    im = cv2.cvtColor(cv2.merge([L, A, B]), cv2.COLOR_LAB2BGR).astype(np.float32)
    im[..., 2] *= 1.035; im[..., 0] *= 0.975               # cálido
    g = im.mean(2, keepdims=True); im = g + (im - g) * 1.06  # saturación
    bl = cv2.GaussianBlur(im, (0, 0), 1.3); im = im + 0.55 * (im - bl)   # nitidez
    cv2.imwrite(f"{dst}/{os.path.basename(p)}", np.clip(im, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
    print(os.path.basename(p))
