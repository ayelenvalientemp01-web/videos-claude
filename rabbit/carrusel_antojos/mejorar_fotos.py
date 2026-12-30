"""Mejora fotos con Real-ESRGAN (ONNX): x4 por IA, mezcla con lanczos y deja a 2x. Uso: mejorar_fotos.py modelo.onnx entrada salida"""
import sys, numpy as np, onnxruntime as ort
from PIL import Image
m, a, b = sys.argv[1:4]
s = ort.InferenceSession(m, providers=["CPUExecutionProvider"]); n = s.get_inputs()[0].name
im = Image.open(a).convert("RGB"); w, h = im.size
x = np.asarray(im, np.float32).transpose(2, 0, 1)[None] / 255
out = np.zeros((3, h * 4, w * 4), np.float32); T = 320
for y0 in range(0, h, T):
    for x0 in range(0, w, T):
        ya, xa = max(0, y0 - 16), max(0, x0 - 16); yb, xb = min(h, y0 + T + 16), min(w, x0 + T + 16)
        r = s.run(None, {n: x[:, :, ya:yb, xa:xb]})[0][0]
        out[:, y0*4:min(h, y0+T)*4, x0*4:min(w, x0+T)*4] = r[:, (y0-ya)*4:(min(h, y0+T)-ya)*4, (x0-xa)*4:(min(w, x0+T)-xa)*4]
ia = Image.fromarray((np.clip(out, 0, 1).transpose(1, 2, 0) * 255).round().astype(np.uint8)).resize((w*2, h*2), Image.LANCZOS)
la = im.resize((w*2, h*2), Image.LANCZOS)
Image.blend(la, ia, .75).save(b, quality=95)
