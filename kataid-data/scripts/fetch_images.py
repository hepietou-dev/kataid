"""Fetch one openly licensed photo per word from Wikimedia Commons.

Preference order: CC0 / public domain, then CC BY. BY-SA / NC / ND are skipped.
Output: webp/<id>.webp (256x256 centre crop) + manifest.json with attribution.
"""
import io
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

BASE = r"D:\kataid-workspace\kataid-data"
WORDS = os.path.join(BASE, "build", "out", "words_l1.json")
RAW = r"D:\kataid-workspace\kataid-images\raw"
WEBP = r"D:\kataid-workspace\kataid-images\webp"
MANIFEST = r"D:\kataid-workspace\kataid-images\manifest_l1.json"

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "kataid-dict-builder/1.0 (Indonesian learning app; local build)"}

BLOCK = ("by-sa", "sharealike", "share-alike", "nc", "noncommercial", "non-commercial",
         "nd", "noderivs", "gfdl", "fair use", "copyright")
BAD_TITLE = ("map", "logo", "diagram", "chart", "coat of arms", "flag", "seal",
             "signature", "stamp", "graph", "icon", "svg", "screenshot", "poster",
             "locator", "blank", "orthographic")


def api(params):
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def license_rank(short):
    s = (short or "").lower()
    if any(b in s for b in BLOCK):
        return None
    if "cc0" in s or "public domain" in s or s.startswith("pd"):
        return 0
    if re.search(r"cc by \d", s):
        return 1
    return None


def strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def search(keyword, limit=12):
    d = api({
        "action": "query", "format": "json", "formatversion": "2",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {keyword}",
        "gsrnamespace": "6", "gsrlimit": str(limit),
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size|mime",
        "iiurlwidth": "320",
    })
    pages = (d.get("query") or {}).get("pages") or []
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        short = (meta.get("LicenseShortName") or {}).get("value", "")
        rank = license_rank(short)
        if rank is None:
            continue
        title = p.get("title", "")
        low = title.lower()
        if any(b in low for b in BAD_TITLE):
            continue
        if ii.get("mime") not in ("image/jpeg", "image/png", "image/webp"):
            continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if w < 300 or h < 300:
            continue
        tokens = set(re.findall(r"[a-z]+", keyword.lower()))
        hit = sum(1 for t in tokens if t in low)
        out.append({
            "title": title,
            "rank": rank,
            "score": hit,
            "order": p.get("index", 99),
            "thumb": ii.get("thumburl"),
            "page": ii.get("descriptionurl"),
            "author": strip_html((meta.get("Artist") or {}).get("value", "")),
            "license": short,
            "licenseurl": (meta.get("LicenseUrl") or {}).get("value", ""),
        })
    out.sort(key=lambda x: (-x["score"], x["rank"], x["order"]))
    return out


def fetch(url, retries=3):
    for i in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=45) as r:
                return r.read()
        except Exception:
            if i == retries - 1:
                raise
            time.sleep(2)


def to_square_webp(data, size=256):
    img = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    img = img.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=75, method=6)
    return buf.getvalue()


def main():
    os.makedirs(RAW, exist_ok=True)
    os.makedirs(WEBP, exist_ok=True)

    db = json.load(open(WORDS, encoding="utf-8"))
    targets = []
    for unit in db["units"]:
        for w in unit["words"]:
            if w["i"]:
                targets.append(w)

    manifest = {}
    if os.path.exists(MANIFEST):
        manifest = json.load(open(MANIFEST, encoding="utf-8"))

    done = skipped = failed = 0
    for w in targets:
        key = str(w["id"])
        out_file = os.path.join(WEBP, f"{w['id']}.webp")
        if key in manifest and os.path.exists(out_file):
            done += 1
            continue
        try:
            cands = search(w["i"])
        except Exception as e:
            print(f"[ERR] {w['w']} search failed: {type(e).__name__}")
            failed += 1
            time.sleep(1)
            continue
        if not cands:
            print(f"[MISS] {w['w']} ({w['i']})")
            skipped += 1
            continue
        best = cands[0]
        try:
            data = fetch(best["thumb"])
            webp = to_square_webp(data)
        except Exception as e:
            print(f"[ERR] {w['w']} download failed: {type(e).__name__}")
            failed += 1
            continue
        with open(out_file, "wb") as f:
            f.write(webp)
        manifest[key] = {
            "w": w["w"], "kw": w["i"], "title": best["title"],
            "author": best["author"], "license": best["license"],
            "licenseurl": best["licenseurl"], "page": best["page"],
        }
        done += 1
        print(f"[OK] {w['w']:<18} {best['license']:<14} {best['title'][:50]}")
        json.dump(manifest, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        time.sleep(0.4)

    json.dump(manifest, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    total_bytes = sum(os.path.getsize(os.path.join(WEBP, f)) for f in os.listdir(WEBP))
    print(f"\n完成: {done}  未找到: {skipped}  失败: {failed}  目标: {len(targets)}")
    print(f"webp 总体积: {total_bytes/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
