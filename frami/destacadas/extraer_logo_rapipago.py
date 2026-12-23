"""Extrae el logo de Rapipago (blanco + rojo) del fondo violeta y lo deja en PNG transparente.

Uso: python3 extraer_logo_rapipago.py <imagen> <x4v3.onnx> <salida.png>
"""
import os
import sys

import numpy as np
import onnxruntime as ort
from PIL import Image

src, modelo, salida = sys.argv[1:4]
BG = np.array((34, 20, 79), np.float32)
ROJO_L = np.array((214, 40, 78), np.float32)

im = Image.open(src).convert("RGB").crop((170, 330, 650, 480))
ses = ort.InferenceSession(modelo, providers=["CPUExecutionProvider"])
a = np.asarray(im, np.float32)[None].transpose(0, 3, 1, 2) / 255
out = ses.run(None, {ses.get_inputs()[0].name: a})[0][0].transpose(1, 2, 0)
a = np.clip(out, 0, 1) * 255  # x4

# descomposición: pixel = bg*(1-aw-ar) + blanco*aw + rojo*ar
G, R = a[..., 1], a[..., 0]
aw = np.clip((G - BG[1] - 0) / (255 - BG[1]), 0, 1)
ar = np.clip((R - BG[0] - aw * (255 - BG[0])) / (ROJO_L[0] - BG[0]), 0, 1)
# bordes nítidos: suavizado leve + umbral suave
import cv2
def nitido(x, lo, hi):
    x = cv2.GaussianBlur(x.astype(np.float32), (0, 0), 1.6)
    t = np.clip((x - lo) / (hi - lo), 0, 1)
    return t * t * (3 - 2 * t)
aw = nitido(aw, 0.38, 0.62)
ar = nitido(ar, 0.30, 0.60) * (1 - aw)
alfa = np.clip(aw + ar, 0, 1)
col = (np.array((255, 255, 255), np.float32) * aw[..., None] + ROJO_L * ar[..., None]) / np.maximum(alfa, 1e-4)[..., None]
rgba = np.dstack([np.clip(col, 0, 255), alfa * 255]).astype(np.uint8)
img = Image.fromarray(rgba, "RGBA")
img = img.crop(img.getbbox())
img.save(salida)
print(salida, img.size)
