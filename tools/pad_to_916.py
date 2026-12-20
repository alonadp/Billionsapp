#!/usr/bin/env python3
"""Дополняет картинку фоном до формата 9:16 (по умолчанию 1080x1920), не искажая её.
Фон по краям продолжается из цветов углов исходника (плавный градиент), стык растушёвывается.
Использование: python3 tools/pad_to_916.py in.png out.png [--w 1080] [--h 1920]"""
import argparse
import numpy as np
from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--w', type=int, default=1080); ap.add_argument('--h', type=int, default=1920)
a = ap.parse_args()

im = Image.open(a.src).convert('RGB')
s = a.w / im.width
im = im.resize((a.w, round(im.height * s)), Image.LANCZOS)
px = np.asarray(im).astype(np.float32)
H0, W0 = px.shape[:2]
top = (a.h - H0) // 2
patch = lambda y, x: px[max(0, y - 12):y + 12, max(0, x - 12):x + 12].reshape(-1, 3).mean(0)
# Цвет фона продолжаем из самой верхней/нижней строки исходника (с горизонтальным сглаживанием),
# дальше плавно затемняем к краю кадра — шва нет.
def edge_row(row):
    k = 61
    ker = np.ones(k, np.float32) / k
    pad = np.pad(row, ((k // 2, k // 2), (0, 0)), mode='edge')
    return np.stack([np.convolve(pad[:, c], ker, mode='valid') for c in range(3)], axis=1)
topc = edge_row(px[2:6].mean(0)); botc = edge_row(px[H0 - 6:H0 - 2].mean(0))
ys = np.arange(a.h, dtype=np.float32)
out = np.zeros((a.h, a.w, 3), np.float32)
for y in range(a.h):
    if y < top:
        d = (top - y) / max(top, 1); out[y] = topc * (1 - 0.45 * d ** 1.2)
    elif y >= top + H0:
        d = (y - (top + H0)) / max(a.h - top - H0, 1); out[y] = botc * (1 - 0.45 * d ** 1.2)
out[top:top + H0] = px
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(a.dst)
print(f'{a.dst}: {a.w}x{a.h}, картинка {a.w}x{H0} со сдвигом сверху {top}px (в долях: {top / a.h:.3f}..{(top + H0) / a.h:.3f})')
