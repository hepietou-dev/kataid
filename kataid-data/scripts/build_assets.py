"""Build the bundled image assets: assets/images/<id>.webp (512x512) + manifest.json (array).

Reads kataid-images/manifest_l1.json (produced by fetch_images2.py) and an optional
drop-id file. For every kept word it re-downloads a larger thumbnail from Wikimedia
Commons so the bundled image is 512x512 instead of the 256x256 review copy.
"""
import io
import json
import os
import sys
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")

IMG = r"D:\kataid-workspace\kataid-images"
WEBP = os.path.join(IMG, "webp")
MANIFEST = os.path.join(IMG, "manifest_l1.json")
OUT = r"D:\kataid-workspace\kataid-android\app\src\main\assets\images"
SIZE = 512

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "kataid-dict-builder/2.0 (Indonesian learning app; local build)"}

COLOR_SWATCH = {
    "merah": (211, 47, 47), "putih": (250, 250, 250), "hitam": (33, 33, 33),
    "biru": (25, 118, 210), "hijau": (56, 142, 60), "kuning": (251, 192, 45),
    "cokelat": (121, 85, 72), "abu-abu": (158, 158, 158), "ungu": (123, 31, 162),
    "oranye": (245, 124, 0),
}


def get(url, tries=4):
    delay = 3
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(delay)
            delay *= 2


def thumb_url(title, width=900):
    url = API + "?" + urllib.parse.urlencode({
        "action": "query", "format": "json", "formatversion": "2",
        "titles": title, "prop": "imageinfo", "iiprop": "url", "iiurlwidth": str(width),
    })
    d = json.loads(get(url))
    pages = (d.get("query") or {}).get("pages") or []
    if not pages:
        return None
    ii = (pages[0].get("imageinfo") or [{}])[0]
    return ii.get("thumburl")


def to_square(data, size=SIZE):
    img = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    img = img.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=80, method=6)
    return buf.getvalue()


def swatch(rgb, size=SIZE):
    img = Image.new("RGB", (size, size), rgb)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, size - 1, size - 1], outline=(0, 0, 0), width=8)
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=90, method=6)
    return buf.getvalue()


def main():
    drop = set()
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        drop = {int(x) for x in open(sys.argv[1], encoding="utf-8").read().split() if x.strip()}

    manifest = json.load(open(MANIFEST, encoding="utf-8"))
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))

    entries = []
    fallback = upgraded = 0
    for key in sorted(manifest, key=lambda k: int(k)):
        wid = int(key)
        if wid in drop:
            continue
        entry = manifest[key]
        out_file = os.path.join(OUT, f"{wid}.webp")

        if entry["w"] in COLOR_SWATCH:
            with open(out_file, "wb") as f:
                f.write(swatch(COLOR_SWATCH[entry["w"]]))
            entries.append(entry)
            continue

        old = os.path.join(WEBP, f"{wid}.webp")
        if not os.path.exists(old):
            continue
        data = None
        try:
            url = thumb_url(entry["title"])
            if url:
                data = to_square(get(url))
                upgraded += 1
        except Exception as e:
            print(f"[WARN] {entry['w']} 高清获取失败({type(e).__name__})，使用 256 版本", flush=True)
        if data is None:
            with open(old, "rb") as f:
                data = f.read()
            fallback += 1
        with open(out_file, "wb") as f:
            f.write(data)
        entries.append(entry)
        print(f"[OK] {entry['w']:<18} {os.path.getsize(out_file)//1024} KB", flush=True)
        time.sleep(0.4)

    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(entries, f, ensure_ascii=False, indent=1)

    total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
    print(f"\n图片 {len(entries)} 张（高清 {upgraded}，回退 {fallback}）  丢弃 {len(drop)}")
    print(f"assets/images 体积: {total/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
