"""Portada del reel: Papá Noel, Mamá Noel y un nene + título (dentro del recorte 3:4 de la grilla)."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
AQUI = os.path.dirname(os.path.abspath(__file__)); W, H = 1080, 1920; CREMA = (251, 240, 228)
im = Image.open(f"{AQUI}/fotos/p09.jpg").convert("RGB")
s = H / im.height; im = im.resize((int(im.width * s), H), Image.LANCZOS); x0 = (im.width - W) // 2; im = im.crop((x0, 0, x0 + W, H))
yy = np.mgrid[0:H, 0:W][0]; g = (np.clip((yy - 1000) / 700.0, 0, 1) ** 1.2)[..., None]
a = np.asarray(im).astype(np.float32) * (1 - 0.62 * g); im = Image.fromarray(a.clip(0, 255).astype(np.uint8)).convert("RGBA")
pf = ImageFont.truetype(f"{AQUI}/fuentes/PlayfairDisplay.ttf", 104)
try: pf.set_variation_by_axes([500])
except Exception: pass
t = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(t)
d.text((W / 2 - 8, 1395), "Así vivimos", font=ImageFont.truetype(f"{AQUI}/fuentes/Ephesis-Regular.ttf", 170), fill=CREMA, anchor="ms")
d.text((W / 2, 1520), "la Navidad en Rabbit", font=pf, fill=CREMA, anchor="ms")
sh = Image.new("RGBA", (W, H), (40, 0, 0, 0)); sh.putalpha(t.getchannel("A").filter(ImageFilter.GaussianBlur(14)).point(lambda v: int(v * .85)))
im = Image.alpha_composite(Image.alpha_composite(im, sh), t)
im.convert("RGB").save(f"{AQUI}/entrega/portada_reel_nochebuena.jpg", quality=95)
