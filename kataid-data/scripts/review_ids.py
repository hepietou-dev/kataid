"""Contact sheets for a specific list of word ids (used to review re-fetched images)."""
import json
import os
import sys
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")

WEBP = r"D:/kataid-workspace/kataid-images/webp"
MANIFEST = r"D:/kataid-workspace/kataid-images/manifest_l1.json"
OUT = r"D:/kataid-workspace/kataid-images/review"
COLS, ROWS = 5, 4
CELL = 200
LABEL = 26

os.makedirs(OUT, exist_ok=True)
manifest = json.load(open(MANIFEST, encoding="utf-8"))
ids = [int(x) for x in open(sys.argv[1], encoding="utf-8").read().split() if x.strip()]
tag = sys.argv[2] if len(sys.argv) > 2 else "redo"

try:
    font = ImageFont.truetype("arialbd.ttf", 18)
except Exception:
    font = ImageFont.load_default()

per = COLS * ROWS
for s in range(0, len(ids), per):
    chunk = ids[s:s + per]
    sheet = Image.new("RGB", (COLS * CELL, ROWS * (CELL + LABEL)), "white")
    draw = ImageDraw.Draw(sheet)
    for i, wid in enumerate(chunk):
        r, c = divmod(i, COLS)
        x, y = c * CELL, r * (CELL + LABEL)
        p = os.path.join(WEBP, f"{wid}.webp")
        if os.path.exists(p):
            sheet.paste(Image.open(p).convert("RGB").resize((CELL, CELL)), (x, y))
        draw.text((x + 4, y + CELL + 3), f"{wid} {manifest[str(wid)]['w']}",
                  fill="black", font=font)
    out = os.path.join(OUT, f"{tag}_{s // per + 1}.png")
    sheet.save(out)
    print(out, len(chunk))
