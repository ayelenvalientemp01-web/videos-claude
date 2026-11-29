# Retoque de la foto: fondo con profundidad de campo + oscurecido, sujetos con nitidez, contraste y luz de borde roja.
from PIL import Image, ImageFilter, ImageEnhance, ImageChops
import numpy as np
U='/root/.claude/uploads/29ec98d9-512a-501c-b777-1f92b0b83c15/81ad667e-image.png'
ph=Image.open(U).convert('RGB'); x0=(1284-1176)//2
ph=ph.crop((x0,441,x0+1176,2531)).resize((1080,1920),Image.LANCZOS)
mask=Image.open('mask.png').convert('L')
m=np.asarray(mask.filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(14)),float)/255

# Sujetos: nitidez + contraste suave (sin tocar formas ni rasgos)
sub=ph.filter(ImageFilter.UnsharpMask(radius=2.2,percent=55,threshold=2))
sub=ImageEnhance.Contrast(sub).enhance(1.06); sub=ImageEnhance.Color(sub).enhance(1.05)

# Fondo: desenfoque leve, oscurecido, tono cálido/rojo
bg=ph.filter(ImageFilter.GaussianBlur(2.6))
b=np.asarray(bg,float)/255
b=b**1.08*0.84
H,W=1920,1080; yy,xx=np.mgrid[0:H,0:W]
# haz de luz roja desde la esquina sup. derecha y lateral izquierda
leak=np.clip(1-np.hypot((xx-1080)/700,(yy-650)/900),0,1)**1.6*0.55
leak2=np.clip(1-np.hypot((xx+50)/450,(yy-1250)/700),0,1)**1.8*0.35
red=np.array([1.0,0.08,0.05])
b=1-(1-b)*(1-(leak+leak2)[...,None]*red)
# brillo rojo detrás de los sujetos (rim light)
glow=np.asarray(mask.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(28)),float)/255
glow=np.clip(glow-m,0,1)*0.0
b=1-(1-b)*(1-glow[...,None]*np.array([1,0.12,0.08]))
s=np.asarray(sub,float)/255
# borde rojo leve sobre el contorno externo de los sujetos (lado derecho)
edge=np.clip(m-np.asarray(mask.filter(ImageFilter.MinFilter(7)).filter(ImageFilter.GaussianBlur(3)),float)/255,0,1)
edge*= np.clip((xx-300)/700,0.3,1)
s=1-(1-s)*(1-edge[...,None]*0.0*np.array([1,0.15,0.1]))
out=s*m[...,None]+b*(1-m[...,None])
# viñeta
v=np.clip(1-0.5*(np.hypot((xx-540)/800,(yy-1050)/1200))**2.4,0.4,1)
out=out*v[...,None]
# grano fino
out=out+np.random.default_rng(1).normal(0,0.012,(H,W,1))
Image.fromarray((np.clip(out,0,1)*255).astype('uint8')).save('foto_pro.jpg',quality=96)
