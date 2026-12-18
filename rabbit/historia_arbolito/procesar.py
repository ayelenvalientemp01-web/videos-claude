# Foto del arbolito a pantalla completa (1080x1920): encuadre sobre el árbol, color cálido,
# fondo levemente desenfocado, viñeta y brillo en las luces del arbolito.
import numpy as np
from PIL import Image, ImageOps, ImageFilter, ImageEnhance
im = ImageOps.exif_transpose(Image.open('arbolito.jpg')).convert('RGB')
S = 1.4; x0, y0 = 54, 169
im = im.resize((round(im.width * S), round(im.height * S)), Image.LANCZOS)
im = im.crop((round(x0 * S), round(y0 * S), round(x0 * S) + 1080, round(y0 * S) + 1920))
W, H = im.size
# color: cálido, más contraste, sombras profundas
a = np.asarray(im).astype(np.float32) / 255
a = np.clip((a - 0.5) * 1.12 + 0.5, 0, 1)
a[..., 0] = a[..., 0] ** 0.96; a[..., 2] = a[..., 2] ** 1.06
lum = a @ np.array([.299, .587, .114]); a = lum[..., None] + (a - lum[..., None]) * 1.12
base = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
# foco en el arbolito: el resto se desenfoca un poco
yy, xx = np.mgrid[0:H, 0:W]
cx, cy = (440 - x0) * S, (930 - y0) * S
d = np.sqrt(((xx - cx) / 330) ** 2 + ((yy - cy) / 640) ** 2)
foco = np.clip((d - 0.85) / 0.9, 0, 1)
borroso = base.filter(ImageFilter.GaussianBlur(6))
m = Image.fromarray((foco * 255).astype(np.uint8))
img = Image.composite(borroso, base, m)
# brillo de las luces del árbol (pixeles muy claros dentro del árbol)
arb = np.asarray(img).astype(np.float32)
l2 = arb @ np.array([.299, .587, .114])
zona = (np.abs(xx - cx) < 230) & (yy > (505 - y0) * S - 40) & (yy < (1110 - y0) * S)
luz = np.where(zona & (l2 > 200), 1.0, 0.0).astype(np.float32)
g1 = np.asarray(Image.fromarray((luz * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10))).astype(np.float32) / 255
g2 = np.asarray(Image.fromarray((luz * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(28))).astype(np.float32) / 255
glow = np.clip(g1 * 2.2 + g2 * 2.5, 0, 1)[..., None] * np.array([255, 190, 110], np.float32)
arb = 255 - (255 - arb) * (1 - glow / 255 * 0.55)          # screen
# viñeta + oscurecido arriba a la izquierda (texto) y abajo
vig = np.clip(1 - 0.55 * (((xx - cx) / 900) ** 2 + ((yy - cy) / 1300) ** 2), 0.35, 1)
arriba = 1 - 0.8 * np.clip(1 - yy / 900, 0, 1) ** 0.9 * np.clip(1.15 - xx / 900, 0.25, 1)
abajo = 1 - 0.82 * np.clip((yy - 1540) / 380, 0, 1) ** 1.1
arb = arb * (vig * arriba * abajo)[..., None]
out = Image.fromarray(np.clip(arb, 0, 255).astype(np.uint8))
out = ImageEnhance.Sharpness(out).enhance(1.15)
out.save('fondo.jpg', quality=95)
