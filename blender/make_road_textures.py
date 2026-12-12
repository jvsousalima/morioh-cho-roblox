# Texturas das ruas (estilo anime: limpas, contraste baixo).
#  asphalt.png  : cinza claro com granulado e rachaduras finas (tingido por Texture.Color3)
#  roadmarks.png: RGBA, faixa central tracejada + bordas contínuas (1 tile = largura x 24 studs)
#  zebra.png    : RGBA, faixa de pedestre
#  sidewalk.png : placas de calçada com juntas
#  manhole.png  : RGBA, tampa de bueiro redonda
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out = sys.argv[1] if len(sys.argv) > 1 else "textures"
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(11)

# asfalto 512x512 (= 16x16 studs)
S = 512
a = np.full((S, S), 0.93)
a *= 1 - 0.06 * rng.random((S, S))
img = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(0.7))
d = ImageDraw.Draw(img)
for _ in range(3):                                   # rachaduras finas
    x, y = rng.uniform(0, S, 2)
    ang = rng.uniform(0, math.pi)
    pts = [(x, y)]
    for _ in range(rng.integers(5, 10)):
        ang += rng.uniform(-0.7, 0.7)
        x += math.cos(ang) * rng.uniform(10, 26)
        y += math.sin(ang) * rng.uniform(10, 26)
        pts.append((x % S, y % S) if 0 <= x < S and 0 <= y < S else (min(max(x, 0), S - 1), min(max(y, 0), S - 1)))
    d.line(pts, fill=178, width=2)
for _ in range(0):                                   # remendos (desligado)
    x, y, w, h = rng.uniform(40, 400), rng.uniform(40, 400), rng.uniform(40, 90), rng.uniform(30, 70)
    d.rectangle([x, y, x + w, y + h], fill=205)
img.filter(ImageFilter.GaussianBlur(0.6)).convert("RGB").save(os.path.join(out, "asphalt.png"))

# marcações: 256 (largura) x 512 (24 studs de comprimento)
W, H = 256, 512
m = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(m)
white = (248, 246, 238, 235)
d.rectangle([W / 2 - 4, 40, W / 2 + 4, 300], fill=white)      # tracejado central
for x in (14, W - 22):                                     # bordas contínuas
    d.rectangle([x, 0, x + 8, H], fill=white)
m.save(os.path.join(out, "roadmarks.png"))

# zebra 512x256: listras transversais
z = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
d = ImageDraw.Draw(z)
n = 8
for i in range(n):
    x0 = i * 512 / n + 10
    d.rectangle([x0, 8, x0 + 512 / n - 26, 248], fill=white)
z.save(os.path.join(out, "zebra.png"))

# calçada 512x512 (= 8x8 studs): placas 2x2 studs com juntas
c = np.full((S, S), 0.96)
c *= 1 - 0.04 * rng.random((S, S))
cimg = Image.fromarray((c * 255).astype(np.uint8), "L")
d = ImageDraw.Draw(cimg)
for i in range(0, S, 128):
    d.line([(i, 0), (i, S)], fill=185, width=3)
    d.line([(0, i), (S, i)], fill=185, width=3)
cimg.filter(ImageFilter.GaussianBlur(0.8)).convert("RGB").save(os.path.join(out, "sidewalk.png"))

# tampa de bueiro 256x256
mh = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
d = ImageDraw.Draw(mh)
d.ellipse([8, 8, 248, 248], fill=(70, 72, 78, 255))
d.ellipse([22, 22, 234, 234], fill=(92, 94, 100, 255))
for k in range(-4, 5):
    d.line([(128 + k * 22 - 70, 50), (128 + k * 22 + 70, 206)], fill=(70, 72, 78, 255), width=5)
d.ellipse([22, 22, 234, 234], outline=(60, 62, 68, 255), width=6)
mask = Image.new("L", (256, 256), 0)
ImageDraw.Draw(mask).ellipse([8, 8, 248, 248], fill=255)
mh.putalpha(mask)
mh.save(os.path.join(out, "manhole.png"))
print("ok")
