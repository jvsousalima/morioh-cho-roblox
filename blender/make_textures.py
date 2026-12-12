# Gera texturas em tons de cinza (multiplicam a cor da peça no Roblox) estilo cenário de anime.
#   wall_paint.png : 4 m (U) x 8 m (V), degradê, manchas de chuva, sujeira no rodapé
#   roof_tiles.png : 2 m x 2 m, fileiras de telhas com sombra suave
# Uso: python make_textures.py <pasta_saida>
import sys, os, math
import numpy as np
from PIL import Image, ImageFilter

out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "textures")
os.makedirs(out, exist_ok=True)
rng = np.random.default_rng(7)


def tile_noise(h, w, scale, octaves=3):
    """Ruído periódico (repete nas bordas) somando senos de frequências inteiras."""
    yy, xx = np.mgrid[0:h, 0:w]
    acc = np.zeros((h, w))
    amp = 1.0
    for o in range(octaves):
        f = scale * (2 ** o)
        for _ in range(6):
            kx = rng.integers(1, max(2, int(f)) + 1)
            ky = rng.integers(1, max(2, int(f * h / w)) + 1)
            ph = rng.uniform(0, 2 * math.pi)
            acc += amp * np.sin(2 * math.pi * kx * xx / w + ph) * np.sin(2 * math.pi * ky * yy / h + ph * 1.7)
        amp *= 0.5
    acc -= acc.min()
    return acc / max(acc.max(), 1e-6)


# ---------------- parede ----------------
W, H = 512, 1024          # 128 px por metro; linha 0 = topo da imagem = 8 m de altura
PX = 128
img = np.ones((H, W))
z = (H - 1 - np.arange(H)) / PX                     # altura em metros de cada linha
grad = 0.90 + 0.10 * np.clip(z / 6.0, 0, 1) ** 0.8   # mais escuro embaixo
img *= grad[:, None]

# sujeira de rodapé com borda pintada ondulada
xs = np.arange(W)
edge = 0.42 + 0.06 * np.sin(2 * math.pi * 3 * xs / W + 1.3) + 0.03 * np.sin(2 * math.pi * 7 * xs / W)
for x in range(W):
    m = z < edge[x]
    t = np.clip((edge[x] - z[m]) / 0.25, 0, 1)
    img[m, x] *= 1 - 0.09 * t

# manchas de chuva: começam sob alturas típicas de peitoril/beiral
streak = np.zeros((H, W))
for top in (1.05, 2.9, 3.75, 5.6, 6.5):
    for _ in range(3):
        cx = rng.uniform(0, W)
        wid = rng.uniform(10, 26)
        length = rng.uniform(0.5, 1.3)
        strength = rng.uniform(0.035, 0.06)
        for x in range(int(cx - wid * 2), int(cx + wid * 2)):
            xx = x % W
            dx = (x - cx) / wid
            prof = math.exp(-dx * dx * 2.2)
            m = (z <= top) & (z > top - length)
            fade = ((z[m] - (top - length)) / length) ** 1.4 * np.clip((top - z[m]) / 0.12, 0, 1)
            streak[m, xx] = np.maximum(streak[m, xx], strength * prof * fade)
img *= 1 - streak

# manchas largas de pincel (bem sutis)
img *= 1 - 0.035 * tile_noise(H, W, 1.5)
img *= 1 - 0.015 * tile_noise(H, W, 6, 2)

a = (np.clip(img, 0, 1) * 255).astype(np.uint8)
im = Image.fromarray(a, "L").filter(ImageFilter.GaussianBlur(1.2))
im.convert("RGB").save(os.path.join(out, "wall_paint.png"))

# ---------------- telhas ----------------
S = 512                   # 2 m -> 256 px/m
ROW = 64                  # fileira de 0,25 m
COL = 64                  # telha de 0,25 m (divide 512)
t = np.ones((S, S))
for r in range(S // ROW):
    y0 = r * ROW
    off = (COL // 2) * (r % 2)
    yy = np.arange(ROW)
    # cada telha: clara em cima, escurece até a borda de baixo; sombra forte logo abaixo da borda
    shade = 1.0 - 0.10 * (yy / ROW) ** 1.6
    t[y0:y0 + ROW, :] *= shade[:, None]
    t[y0 + ROW - 5:y0 + ROW, :] *= 0.78
    # juntas verticais
    for c in range(S // COL):
        x = c * COL + off
        for dx in range(-2, 3):
            xx = (x + dx) % S
            t[y0:y0 + ROW - 4, xx] *= 0.90 + 0.02 * abs(dx)
    # variação leve por telha
    for c in range(S // COL):
        x0 = c * COL + off
        v = 1 + rng.uniform(-0.035, 0.03)
        for xx in range(x0, x0 + COL):
            t[y0:y0 + ROW, xx % S] *= v
t *= 1 - 0.03 * tile_noise(S, S, 2)
# imagem: linha 0 = topo (cumeeira); fileiras "descem" a imagem
b = (np.clip(t, 0, 1) * 255).astype(np.uint8)
Image.fromarray(b, "L").filter(ImageFilter.GaussianBlur(0.8)).convert("RGB").save(os.path.join(out, "roof_tiles.png"))
print("ok", out)
