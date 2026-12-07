"""Build the L1 image pack: webp/*.webp + manifest.json (array) -> packs/l1-images.zip

Usage: python build_pack.py [drop_ids_file]
The optional file lists word ids (one per line) to exclude after manual review.
"""
import json
import os
import sys
import zipfile

sys.stdout.reconfigure(encoding="utf-8")

IMG = r"D:\kataid-workspace\kataid-images"
WEBP = os.path.join(IMG, "webp")
MANIFEST = os.path.join(IMG, "manifest_l1.json")
OUT = os.path.join(IMG, "packs", "l1-images.zip")

drop = set()
if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
    drop = {int(x) for x in open(sys.argv[1], encoding="utf-8").read().split() if x.strip()}

manifest = json.load(open(MANIFEST, encoding="utf-8"))
entries = []
files = []
for key in sorted(manifest, key=lambda k: int(k)):
    wid = int(key)
    if wid in drop:
        continue
    path = os.path.join(WEBP, f"{wid}.webp")
    if not os.path.exists(path):
        continue
    files.append(path)
    entries.append(manifest[key])

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for p in files:
        z.write(p, os.path.basename(p))
    z.writestr("manifest.json", json.dumps(entries, ensure_ascii=False, indent=1))

size = os.path.getsize(OUT)
print(f"图片 {len(files)} 张  丢弃 {len(drop)} 个  压缩包 {size/1024/1024:.2f} MB -> {OUT}")
