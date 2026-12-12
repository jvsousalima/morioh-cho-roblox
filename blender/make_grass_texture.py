# Grama pintada estilo cenário de anime (tons de cinza claros; a cor vem do terreno).
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
out = sys.argv[1] if len(sys.argv) > 1 else "textures"
rng = np.random.default_rng(4)
S = 1024
base = np.full((S, S), 0.9)
yy, xx = np.mgrid[0:S, 0:S]
for _ in range(10):
    kx, ky = rng.integers(1, 5, 2); ph = rng.uniform(0, 6.28, 2)
    base += 0.025 * np.sin(2 * math.pi * kx * xx / S + ph[0]) * np.sin(2 * math.pi * ky * yy / S + ph[1])
img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8), "L")
d = ImageDraw.Draw(img)
# pinceladas curtas (tufos) claras e escuras, repetindo nas bordas
for _ in range(2600):
    x, y = rng.uniform(0, S, 2)
    L = rng.uniform(6, 16); a = rng.uniform(-0.5, 0.5) - math.pi / 2
    v = int(rng.choice([200, 212, 246, 252]))
    for ox in (-S, 0, S):
        for oy in (-S, 0, S):
            d.line([(x + ox, y + oy), (x + ox + math.cos(a) * L, y + oy + math.sin(a) * L)], fill=v, width=3)
img = img.filter(ImageFilter.GaussianBlur(1.4))
img.convert("RGB").save(os.path.join(out, "grass_paint.png"))
print("ok")
