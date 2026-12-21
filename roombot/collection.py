"""Сборка коллекции: обзорная картинка 3x3 и архив слоёв для игры."""
from __future__ import annotations

import io
import zipfile

from PIL import Image, ImageDraw, ImageFont

CELL, PAD, LABEL = 480, 16, 52
BG, INK, DIM = (13, 22, 48), (240, 240, 248), (120, 130, 160)


def _font(size: int):
    for name in ("DejaVuSans.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size)       # встроенный шрифт Pillow (кириллицы может не быть — подписи дублируются в сообщении)


def contact_sheet(rooms, cols: int = 3) -> bytes:
    rows = -(-len(rooms) // cols)
    sheet = Image.new("RGB", (cols * (CELL + PAD) + PAD, rows * (CELL + LABEL + PAD) + PAD), BG)
    d, font = ImageDraw.Draw(sheet), _font(24)
    for n, (_, title, img) in enumerate(rooms):
        x, y = PAD + n % cols * (CELL + PAD), PAD + n // cols * (CELL + LABEL + PAD)
        if img is None:
            d.rounded_rectangle((x, y, x + CELL, y + CELL), 16, outline=DIM, width=2)
            d.text((x + CELL / 2, y + CELL / 2), "?", font=_font(96), fill=DIM, anchor="mm")
        else:
            w, h = img.size; top = (h - w) // 2
            sheet.paste(img.crop((0, top, w, top + w)).resize((CELL, CELL), Image.LANCZOS), (x, y))
        d.text((x + CELL / 2, y + CELL + LABEL / 2), f"{n + 1}. {title}", font=font, fill=INK if img else DIM, anchor="mm")
    buf = io.BytesIO(); sheet.save(buf, "JPEG", quality=90)
    return buf.getvalue()


def pack(rooms, views) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED) as z:      # PNG уже сжаты
        for folder, items in (("rooms", rooms), ("windows", views)):
            for name, img in items:
                b = io.BytesIO(); img.save(b, "PNG"); z.writestr(f"{folder}/{name}.png", b.getvalue())
    return buf.getvalue()
