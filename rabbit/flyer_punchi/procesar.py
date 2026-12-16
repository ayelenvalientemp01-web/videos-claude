# Prepara la foto: orientación, grade suave, fondo levemente desenfocado y máscara del cantante
import numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
im=ImageOps.exif_transpose(Image.open('foto.jpg')).convert('RGB')
W,H=im.size
m=Image.open('mask_u2net_human_seg.png').convert('L').resize((W,H))
ma=np.array(m).astype(np.float32)/255
# quedarse solo con el cantante: transición suave en x (el baterista queda a la izquierda)
xs=np.arange(W)[None,:]; ys=np.arange(H)[:,None]
corte=np.clip((xs-560)/60,0,1)
ma=ma*corte
ma=np.array(Image.fromarray((ma*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32)/255
Image.fromarray((ma*255).astype(np.uint8)).save('mask_cantante.png')
# grade: contraste, un poco menos de azul, cálido en piel
a=np.array(im).astype(np.float32)/255
a=np.clip((a-0.5)*1.08+0.5+0.01,0,1)
a[...,0]*=1.03; a[...,2]*=0.96
g=Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8))
g=ImageEnhance.Color(g).enhance(0.92)
fondo=g.filter(ImageFilter.GaussianBlur(5))
fondo=ImageEnhance.Brightness(fondo).enhance(0.75)
# historia: ambos músicos nítidos (cantante + baterista)
ambos=np.array(m.filter(ImageFilter.GaussianBlur(4))).astype(np.float32)/255
out=Image.composite(g,fondo,Image.fromarray((np.clip(ambos*1.4,0,1)*255).astype(np.uint8)))
out.save('foto_pro.jpg',quality=95)
# capa recortada (solo cantante) para el efecto de profundidad con el nombre
rgba=out.convert('RGBA'); rgba.putalpha(Image.fromarray((ma*255).astype(np.uint8))); rgba.save('cantante.png')
