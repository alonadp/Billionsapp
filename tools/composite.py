#!/usr/bin/env python3
"""Собирает слои из манифеста в одну картинку для проверки стыковки: python3 tools/composite.py [manifest] [out]"""
import json, sys, os
from PIL import Image, ImageChops

man_path = sys.argv[1] if len(sys.argv) > 1 else 'assets/layers/manifest.json'
out = sys.argv[2] if len(sys.argv) > 2 else 'art/preview.png'
man = json.load(open(man_path)); base = os.path.dirname(man_path)
W, H = man['canvas']['w'], man['canvas']['h']
canvas = Image.new('RGBA', (W, H), man.get('bg', '#14222E'))
for L in man['layers']:
    p = os.path.join(base, L['src'])
    if not os.path.exists(p): print('нет файла:', p); continue
    im = Image.open(p).convert('RGBA').resize((W, H))
    if L.get('blend') == 'screen':
        rgb = ImageChops.screen(canvas.convert('RGB'), im.convert('RGB')); canvas = rgb.convert('RGBA')
    else:
        canvas = Image.alpha_composite(canvas, im)
canvas.convert('RGB').save(out); print('сохранено', out)
