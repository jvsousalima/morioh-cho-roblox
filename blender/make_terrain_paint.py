# Texturas pintadas estilo cenário de anime para o terreno (tons de cinza; a cor vem do material do terreno).
#   rock_paint.png : faces angulosas com sombreamento chapado (cel) + traços de rachadura
#   dirt_paint.png : manchas suaves + pedrinhas
#   sand_paint.png : granulado leve + ondulações
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out = sys.argv[1] if len(sys.argv) > 1 else "textures"
S = 1024


def tile_draw(d, fn):
    for ox in (-S, 0, S):
        for oy in (-S, 0, S):
            fn(d, ox, oy)


def waves(rng, amp, n):
    yy, xx = np.mgrid[0:S, 0:S]
    base = np.zeros((S, S))
    for _ in range(n):
        kx, ky = rng.integers(1, 5, 2)
        ph = rng.uniform(0, 6.28, 2)
        base += amp * np.sin(2 * math.pi * kx * xx / S + ph[0]) * np.sin(2 * math.pi * ky * yy / S + ph[1])
    return base


# ---------- rocha: polígonos chapados (3 tons) + linhas escuras de rachadura
rng = np.random.default_rng(11)
img = Image.new("L", (S, S), 214)
d = ImageDraw.Draw(img)
tones = [190, 205, 222, 236]
for _ in range(240):
    cx, cy = rng.uniform(0, S, 2)
    r = rng.uniform(40, 120)
    k = rng.integers(4, 7)
    a0 = rng.uniform(0, 6.28)
    pts = [(cx + math.cos(a0 + i * 2 * math.pi / k + rng.uniform(-0.3, 0.3)) * r * rng.uniform(0.7, 1.1),
            cy + math.sin(a0 + i * 2 * math.pi / k + rng.uniform(-0.3, 0.3)) * r * rng.uniform(0.7, 1.1)) for i in range(k)]
    t = int(rng.choice(tones))
    tile_draw(d, lambda dd, ox, oy: dd.polygon([(x + ox, y + oy) for x, y in pts], fill=t))
img = img.filter(ImageFilter.GaussianBlur(0.8))
d = ImageDraw.Draw(img)
for _ in range(90):
    x, y = rng.uniform(0, S, 2)
    seg = []
    a = rng.uniform(0, 6.28)
    for i in range(rng.integers(3, 6)):
        seg.append((x, y))
        a += rng.uniform(-0.8, 0.8)
        L = rng.uniform(15, 45)
        x, y = x + math.cos(a) * L, y + math.sin(a) * L
    seg.append((x, y))
    tile_draw(d, lambda dd, ox, oy: dd.line([(px + ox, py + oy) for px, py in seg], fill=150, width=3))
img = img.filter(ImageFilter.GaussianBlur(0.6))
img.convert("RGB").save(os.path.join(out, "rock_paint.png"))

# ---------- terra: manchas suaves + pedrinhas
rng = np.random.default_rng(12)
base = 0.86 + waves(rng, 0.03, 12)
img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8), "L")
d = ImageDraw.Draw(img)
for _ in range(900):
    x, y = rng.uniform(0, S, 2)
    r = rng.uniform(8, 30)
    v = int(rng.choice([200, 208, 236, 244]))
    tile_draw(d, lambda dd, ox, oy: dd.ellipse([x + ox - r, y + oy - r * 0.6, x + ox + r, y + oy + r * 0.6], fill=v))
img = img.filter(ImageFilter.GaussianBlur(5))
d = ImageDraw.Draw(img)
for _ in range(700):
    x, y = rng.uniform(0, S, 2)
    r = rng.uniform(2, 6)
    tile_draw(d, lambda dd, ox, oy: dd.ellipse([x + ox - r, y + oy - r, x + ox + r, y + oy + r * 0.8], fill=176))
    tile_draw(d, lambda dd, ox, oy: dd.ellipse([x + ox - r * 0.6, y + oy - r, x + ox + r * 0.3, y + oy - r * 0.2], fill=250))
img = img.filter(ImageFilter.GaussianBlur(0.8))
img.convert("RGB").save(os.path.join(out, "dirt_paint.png"))

# ---------- areia: granulado + ondulações
rng = np.random.default_rng(13)
yy, xx = np.mgrid[0:S, 0:S]
base = 0.9 + waves(rng, 0.02, 8) + 0.025 * np.sin(2 * math.pi * 12 * (yy + 30 * np.sin(2 * math.pi * 2 * xx / S)) / S)
base += rng.normal(0, 0.03, (S, S))
img = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8), "L").filter(ImageFilter.GaussianBlur(1.2))
img.convert("RGB").save(os.path.join(out, "sand_paint.png"))
print("ok")
