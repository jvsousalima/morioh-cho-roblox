# Textura de dormentes sobre brita (substitui 1396 parts RailSleepers).
# 1 tile = 16 studs (largura do lastro) x 4 studs (ao longo do trilho), 1 dormente por tile.
import os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1] if len(sys.argv) > 1 else "textures"
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(7)
W, H = 512, 128          # 32 px/stud
base = np.array([122, 110, 98], float)
n = rng.normal(0, 1, (H // 4, W // 4))
n = np.kron(n, np.ones((4, 4)))
g = base[None, None, :] * (1 + 0.10 * n[..., None]) + rng.normal(0, 6, (H, W, 1))
img = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8), "RGB").filter(ImageFilter.GaussianBlur(0.8))
d = ImageDraw.Draw(img)
sw, sl = int(1.2 * 32), int(8.6 * 32)
x0, y0 = (W - sl) // 2, (H - sw) // 2
d.rectangle([x0 + 3, y0 + 5, x0 + sl + 3, y0 + sw + 5], fill=(84, 76, 68))      # sombra
d.rectangle([x0, y0, x0 + sl, y0 + sw], fill=(96, 70, 50))                       # madeira
for k in range(4):                                                                 # veios
    yy = y0 + 6 + k * (sw - 12) // 3
    d.line([x0 + 6, yy, x0 + sl - 6, yy + rng.integers(-2, 3)], fill=(80, 58, 42), width=2)
d.rectangle([x0, y0, x0 + sl, y0 + sw], outline=(52, 38, 28), width=3)            # contorno anime
img.save(os.path.join(out, "sleepers.png"))
print("ok")
