#!/usr/bin/env python3
"""Зелёный фон (#00FF00) -> прозрачность, с чисткой зелёной каймы. Размер кадра НЕ меняется.
Использование: python3 tools/chroma_key.py in.png out.png [--tol 70] [--key 00ff00]"""
import argparse
import numpy as np
from PIL import Image, ImageFilter

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--key', default='00ff00'); ap.add_argument('--tol', type=float, default=70)
a = ap.parse_args()

img = Image.open(a.src).convert('RGB')
px = np.asarray(img).astype(np.float32)
key = np.array([int(a.key[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
dist = np.linalg.norm(px - key, axis=2)
# «зелёность»: насколько G доминирует над R и B
greenness = px[..., 1] - np.maximum(px[..., 0], px[..., 2])
alpha = np.clip((dist - a.tol * 0.6) / (a.tol * 0.8), 0, 1)
alpha = np.where(greenness < 25, np.maximum(alpha, 1.0), alpha)  # не зелёное — оставляем целиком
# сгладить край на 1px
al = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
alpha = np.asarray(al).astype(np.float32) / 255
# despill: убрать зелёный отсвет на краях
spill = np.clip(px[..., 1] - np.maximum(px[..., 0], px[..., 2]), 0, None)
px[..., 1] -= spill * (1 - alpha * 0.0) * np.clip(1.2 - alpha, 0, 1)
out = np.dstack([np.clip(px, 0, 255), alpha * 255]).astype(np.uint8)
Image.fromarray(out, 'RGBA').save(a.dst)
print(f'{a.dst}: {img.size[0]}x{img.size[1]}, прозрачных пикселей {(alpha < 0.05).mean() * 100:.0f}%')
