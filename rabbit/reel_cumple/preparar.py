"""Paso 1: estabiliza el video, extrae las tomas elegidas y las escala a 1080x1920 con Real-ESRGAN.

Uso: python3 preparar.py <video.mov> <modelo.onnx> <dir_trabajo>
"""
import os, subprocess, sys
import numpy as np
import onnxruntime as ort
from PIL import Image

VIDEO, MODELO, TRAB = sys.argv[1:4]
# (inicio, duración) en segundos del video original
TOMAS = [(1.0, 4.6), (6.0, 2.0), (12.6, 4.2), (24.8, 3.2), (35.4, 2.2), (46.0, 3.5), (54.0, 2.5)]

os.makedirs(TRAB, exist_ok=True)
stab = f"{TRAB}/stab.mp4"
if not os.path.exists(stab):
    trf = f"{TRAB}/t.trf"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", VIDEO, "-vf", f"vidstabdetect=shakiness=6:accuracy=15:result={trf}", "-f", "null", "-"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", VIDEO, "-vf",
                    f"vidstabtransform=input={trf}:smoothing=18:zoom=4:optzoom=0,hqdn3d=2:1.5:3:3",
                    "-r", "30", "-c:v", "libx264", "-crf", "8", "-preset", "slow", "-an", stab], check=True)

ses = ort.InferenceSession(MODELO, providers=["CPUExecutionProvider"])
for i, (t0, d) in enumerate(TOMAS):
    raw = f"{TRAB}/raw{i}"; out = f"{TRAB}/hd{i}"
    os.makedirs(raw, exist_ok=True); os.makedirs(out, exist_ok=True)
    if not os.listdir(raw):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t0), "-i", stab, "-t", str(d), f"{raw}/%04d.png"], check=True)
    for f in sorted(os.listdir(raw)):
        dst = f"{out}/{f[:-4]}.jpg"
        if os.path.exists(dst):
            continue
        im = Image.open(f"{raw}/{f}").convert("RGB")
        x = np.asarray(im, np.float32).transpose(2, 0, 1)[None] / 255
        y = ses.run(None, {"input": x})[0][0].transpose(1, 2, 0)
        sr = Image.fromarray((y.clip(0, 1) * 255).round().astype("uint8")).resize((1080, 1920), Image.LANCZOS)
        lz = im.resize((1080, 1920), Image.LANCZOS)
        # mezcla: nitidez del modelo + textura natural del original (evita piel "plástica")
        Image.blend(lz, sr, 0.68).save(dst, quality=96)
    print("toma", i, "lista", flush=True)
