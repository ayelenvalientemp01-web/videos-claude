#!/bin/bash
# Historia "Días así se disfrutan en Rabbit": video del frente mejorado con IA (src_ia.mp4), color,
# degradés oscuros arriba/abajo y textos que entran con fundido y leve subida.
cd "$(dirname "$0")"
python3 - <<'P'
import numpy as np; from PIL import Image
H,W=1920,1080; y=np.arange(H)[:,None]
a=np.clip(1-y/820,0,1)**1.6*130+np.clip((y-1250)/670,0,1)**1.3*215
Image.fromarray(np.repeat(a,W,1).astype(np.uint8),'L').save('_grad_a.png')
P
ffmpeg -v error -y -i src_ia.mp4 -loop 1 -i _grad_a.png -loop 1 -i capa_titulo.png -loop 1 -i capa_horario.png -filter_complex "
[0:v]tpad=stop_mode=clone:stop_duration=2,eq=contrast=1.05:saturation=1.18:gamma=1.05:brightness=0.015,format=rgba[v];
color=black:s=1080x1920,format=rgba[n];[n][1:v]alphamerge[g];[v][g]overlay[v1];
[2:v]format=rgba,fade=in:st=0.4:d=0.7:alpha=1[t];[3:v]format=rgba,fade=in:st=1.6:d=0.7:alpha=1[h];
[v1][t]overlay=x=0:y='30*max(0,1-(t-0.4)/0.8)':shortest=1[v2];[v2][h]overlay=x=0:y='30*max(0,1-(t-1.6)/0.8)':shortest=1,
fade=out:st=7.45:d=0.45,format=yuv420p[o]" -map "[o]" -t 7.9 -an -c:v libx264 -crf 14 -preset slow -profile:v high -movflags +faststart historia_dias_asi_rabbit.mp4
rm -f _grad_a.png
