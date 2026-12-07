"""Diagnose why a word gets no image: prints how many Commons results survive each filter."""
import re
import sys

import fetch_images2 as F

sys.stdout.reconfigure(encoding="utf-8")


def diagnose(word, keyword, lic="unrestricted", limit=60):
    filt = f"haslicense:{lic} " if lic else ""
    d = F.api({
        "action": "query", "format": "json", "formatversion": "2",
        "generator": "search",
        "gsrsearch": f"filemime:image/jpeg {filt}{keyword}",
        "gsrnamespace": "6", "gsrlimit": str(limit),
        "prop": "imageinfo|categories",
        "iiprop": "url|extmetadata|size|mime",
        "iiurlwidth": "320",
        "cllimit": "max",
    })
    pages = (d.get("query") or {}).get("pages") or []
    ktok = F.tokens_of(keyword)
    syn = [t for s in F.SYNONYMS.get(word, []) for t in re.findall(r"[a-z]+", s.lower())]
    accepted = ktok + syn
    ban = F.WORD_BAN.get(word, ())
    must = F.MUST.get(word)
    print(f"\n=== {word}  kw='{keyword}' lic={lic or 'any'}  raw={len(pages)}")
    counts = {"license": 0, "badtitle": 0, "ban": 0, "badcat": 0, "mime": 0, "size": 0,
              "score": 0, "must": 0, "ok": 0}
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        if F.license_rank((meta.get("LicenseShortName") or {}).get("value", "")) is None:
            counts["license"] += 1
            continue
        title = p.get("title", "")
        low = title.lower()
        if any(b in low for b in F.BAD_TITLE):
            counts["badtitle"] += 1
            continue
        if any(re.search(r"\b" + re.escape(b) + r"\b", low) for b in ban):
            counts["ban"] += 1
            continue
        cats = [c.get("title", "") for c in (p.get("categories") or [])]
        if any(F.BAD_CAT.search(c) for c in cats):
            counts["badcat"] += 1
            continue
        if ii.get("mime") != "image/jpeg":
            counts["mime"] += 1
            continue
        if ii.get("width", 0) < 400 or ii.get("height", 0) < 400:
            counts["size"] += 1
            continue
        score = sum(1 for t in accepted if F.in_title(t, low))
        if score < 1:
            counts["score"] += 1
            continue
        if must and not any(F.in_title(t, low) for t in must):
            counts["must"] += 1
            continue
        counts["ok"] += 1
        print(f"  OK  {score}  {title[:70]}")
    print("  dropped:", {k: v for k, v in counts.items() if v and k != "ok"})


if __name__ == "__main__":
    for arg in sys.argv[1:]:
        kw = F.KEYWORDS.get(arg, arg)
        for lic in ("unrestricted", "attribution", ""):
            try:
                diagnose(arg, kw, lic=lic, limit=60 if lic else 200)
            except Exception as e:
                print(f"[ERR] {arg}: {type(e).__name__} {e}")
            if "--all" not in sys.argv:
                break
