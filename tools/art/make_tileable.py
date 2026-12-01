"""Make a square texture seamless: blend it with a half-offset copy of itself, weighted so the
original's seams (now in the middle of the copy) are hidden. usage: make_tileable.py in out size"""
import sys, numpy as np
from PIL import Image
src, dst, S = sys.argv[1], sys.argv[2], int(sys.argv[3])
a = np.asarray(Image.open(src).convert('RGB').resize((S, S), Image.LANCZOS)).astype(float)
b = np.roll(a, (S // 2, S // 2), (0, 1))
t = np.abs(np.linspace(-1, 1, S))                       # 1 at the edges of the original, 0 at its centre
w = np.clip((np.maximum(t[:, None], t[None, :]) - .55) / .4, 0, 1) ** 1.5
out = a * (1 - w[..., None]) + b * w[..., None]
# keep contrast where the two copies were averaged
m = out.mean((0, 1)); sd = out.std((0, 1)); sa = a.std((0, 1))
out = (out - m) * (sa / np.maximum(sd, 1)) + m
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(dst, quality=90)
print(dst)
