"""Build the 5000-word Indonesian->Chinese candidate list.

Word selection: OpenSubtitles frequency list (real usage), restricted to words
that CC-CPLUSDICT actually glosses, so proper nouns and typos drop out.

Chinese gloss ranking: the inverted dictionary gives every Chinese headword
whose Indonesian definition contains the word. Ranking those headwords by how
often they occur in a Chinese sentence corpus keeps common meanings on top and
pushes archaic ones (咱家, 侬, 朕) down.
"""
import bz2
import json
import math
import re
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")

RAW = r"D:\kataid-workspace\kataid-data\raw"
OUT = r"D:\kataid-workspace\kataid-data\build"

ENTRY_RE = re.compile(r"^(\S+)\s+(\S+)\s+\[\[(.+?)\]\]\s+/(.+)/\s*$")
TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z'-]*")
TARGET = 5000
MAX_HEADWORD_LEN = 4
# possessive clitics inflate subtitle frequency but are not vocabulary items
BAD_SUFFIX = ("mu", "ku")


def parse_dict(path):
    entries = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            m = ENTRY_RE.match(line)
            if not m:
                continue
            _trad, simp, _pinyin, gloss = m.groups()
            senses = [s.strip() for s in gloss.split("/") if s.strip()]
            entries.append((simp, senses))
    return entries


def clean_sense(s):
    s = re.sub(r"\([^)]*\)", " ", s)
    s = re.sub(r"CL:[^/]*", " ", s)
    return s.replace(";", ",")


def build_inverted(entries):
    inv = defaultdict(lambda: defaultdict(int))
    for simp, senses in entries:
        for sense in senses:
            sense = clean_sense(sense)
            for part in sense.split(","):
                part = part.strip().lower()
                if not part:
                    continue
                tokens = TOKEN_RE.findall(part)
                if not tokens:
                    continue
                phrase = " ".join(tokens)
                if len(tokens) <= 4:
                    inv[phrase][simp] += 2
                for t in tokens:
                    inv[t][simp] += 1
    return inv


def load_freq(path):
    freq = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            parts = line.split()
            if len(parts) != 2:
                continue
            freq.append((parts[0], int(parts[1])))
    return freq


def chinese_freq(path, headwords):
    """Occurrence count of each headword in a Chinese sentence corpus."""
    counts = defaultdict(int)
    maxlen = max(len(h) for h in headwords)
    with bz2.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            text = line.split("\t", 2)[-1]
            n = len(text)
            for i in range(n):
                for l in range(1, min(maxlen, n - i) + 1):
                    sub = text[i:i + l]
                    if sub in headwords:
                        counts[sub] += 1
    return counts


def main():
    entries = parse_dict(RAW + r"\CC-CPLUSDICT_id.u8")
    print("dict entries:", len(entries))
    inv = build_inverted(entries)
    print("inverted keys:", len(inv))

    freq = load_freq(RAW + r"\id_50k.txt")
    print("freq words:", len(freq))

    # first pass: which headwords do we care about
    pool = []
    for rank, (word, count) in enumerate(freq[:14000], 1):
        key = word.lower()
        if len(key) < 2 or key.endswith(BAD_SUFFIX):
            continue
        glosses = inv.get(key)
        if not glosses:
            continue
        pool.append((rank, word, count, glosses))
    print("pool with gloss:", len(pool))

    headwords = set()
    for _r, _w, _c, glosses in pool:
        for h in glosses:
            if len(h) <= MAX_HEADWORD_LEN:
                headwords.add(h)
    print("headwords to score:", len(headwords))

    zf = chinese_freq(RAW + r"\cmn_sentences.tsv.bz2", headwords)
    print("headwords seen in corpus:", len(zf))

    rows = []
    for rank, word, count, glosses in pool:
        scored = []
        for h, hits in glosses.items():
            if len(h) > MAX_HEADWORD_LEN:
                continue
            score = hits * (1.0 + math.log10(1.0 + zf.get(h, 0)))
            scored.append((score, h))
        scored.sort(reverse=True)
        if not scored:
            continue
        rows.append({
            "rank": rank,
            "word": word,
            "count": count,
            "zh": [h for _s, h in scored[:4]],
            "score": round(scored[0][0], 2),
            "sources": len(glosses),
        })

    rows.sort(key=lambda r: r["rank"])
    for i, r in enumerate(rows, 1):
        r["id"] = i

    with open(OUT + r"\candidates_pool.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print("pool:", len(rows), "rank range:", rows[0]["rank"], "-", rows[-1]["rank"])

    for r in rows[:60]:
        print(f"{r['id']:>5} {r['word']:<14} {'|'.join(r['zh'][:3])}")
    print("...")
    for r in rows[2500:2515]:
        print(f"{r['id']:>5} {r['word']:<14} {'|'.join(r['zh'][:3])}")


if __name__ == "__main__":
    main()
