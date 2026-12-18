# Mejora un cuadro del video (720x1280) con Real-ESRGAN por mosaicos y lo lleva a 1080x1920
import sys, numpy as np, onnxruntime as ort
from PIL import Image
src, modelo, dst = sys.argv[1:4]
im = Image.open(src).convert("RGB"); a = np.asarray(im, np.float32) / 255
ses = ort.InferenceSession(modelo, providers=["CPUExecutionProvider"])
H, W = a.shape[:2]; T, P = 256, 16; out = np.zeros((H * 4, W * 4, 3), np.float32)
for y in range(0, H, T):
    for x in range(0, W, T):
        y0, x0 = max(0, y - P), max(0, x - P); y1, x1 = min(H, y + T + P), min(W, x + T + P)
        r = ses.run(None, {"input": np.ascontiguousarray(a[y0:y1, x0:x1].transpose(2, 0, 1)[None])})[0][0].transpose(1, 2, 0)
        oy, ox = (y - y0) * 4, (x - x0) * 4; h, w = min(T, H - y) * 4, min(T, W - x) * 4
        out[y * 4:y * 4 + h, x * 4:x * 4 + w] = r[oy:oy + h, ox:ox + w]
sr = Image.fromarray((out.clip(0, 1) * 255).round().astype("uint8")).resize((1080, 1920), Image.LANCZOS)
Image.blend(im.resize((1080, 1920), Image.LANCZOS), sr, 0.62).save(dst, quality=96)
