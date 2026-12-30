"""Limpia los textos de ejemplo de la plantilla 2027 (captura de Canva) y la escala x4.

Uso: python3 preparar_plantilla_2027.py <modelo_x4.onnx>
Salida: frami/recursos/anio_nuevo/plantilla_2027_limpia.png
"""
import os
import sys

import cv2
import numpy as np
import onnxruntime as ort
from PIL import Image

AQUI = os.path.dirname(os.path.abspath(__file__))
REC = os.path.join(AQUI, "..", "recursos", "anio_nuevo")

im = Image.open(os.path.join(REC, "plantilla_2027_captura.jpg")).convert("RGB").crop((48, 522, 1236, 2106))
a = np.asarray(im).copy()
m = np.zeros(a.shape[:2], np.uint8)
for (x0, y0, x1, y1) in [(108, 848, 597, 1012), (108, 1025, 436, 1162), (108, 1192, 694, 1345), (108, 1405, 410, 1455)]:
    m[y0:y1, x0:x1] = 255
# solo pixeles de texto (dorados) dentro de las cajas, dilatados
dor = (a.astype(int).max(axis=2) > 48).astype(np.uint8) * 255
m = cv2.dilate(cv2.bitwise_and(m, dor), np.ones((7, 7), np.uint8))
a = cv2.inpaint(a, m, 9, cv2.INPAINT_TELEA)
# fondo plano en las cajas para evitar manchas
fondo = np.median(a[1500:1580, 40:400].reshape(-1, 3), axis=0)
for (x0, y0, x1, y1) in [(108, 848, 597, 1012), (108, 1025, 436, 1162), (108, 1192, 694, 1345), (108, 1405, 410, 1455)]:
    zona = a[y0:y1, x0:x1].astype(float)
    dif = np.abs(zona - fondo).max(axis=2)
    zona[dif < 40] = fondo
    a[y0:y1, x0:x1] = zona.astype(np.uint8)

ses = ort.InferenceSession(sys.argv[1], providers=["CPUExecutionProvider"])
nombre = ses.get_inputs()[0].name
x = a.astype(np.float32).transpose(2, 0, 1)[None] / 255.0
salida = []
T = 400
H, W = a.shape[:2]
out = np.zeros((H * 4, W * 4, 3), np.float32)
P = 16
for ty in range(0, H, T):
    for tx in range(0, W, T):
        y0, x0 = max(ty - P, 0), max(tx - P, 0)
        y1, x1 = min(ty + T + P, H), min(tx + T + P, W)
        r = ses.run(None, {nombre: x[:, :, y0:y1, x0:x1]})[0][0].transpose(1, 2, 0)
        oy, ox = (ty - y0) * 4, (tx - x0) * 4
        hh, ww = min(T, H - ty) * 4, min(T, W - tx) * 4
        out[ty * 4:ty * 4 + hh, tx * 4:tx * 4 + ww] = r[oy:oy + hh, ox:ox + ww]
res = Image.fromarray(np.clip(out * 255, 0, 255).astype(np.uint8))
res.save(os.path.join(REC, "plantilla_2027_limpia.png"))
print(res.size)
