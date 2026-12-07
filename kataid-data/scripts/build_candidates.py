"""Build Indonesian->Chinese candidate word list.

Word selection comes from the OpenSubtitles frequency list (real usage).
Chinese glosses come from inverting CC-CPLUSDICT (Chinese->Indonesian, CC BY-SA 4.0).
The output is a review sheet: final L1 curation is done by hand.
"""
import re
import sys
import json
from collections import defaultdict

RAW = r"D:\kataid-workspace\kataid-data\raw"
OUT = r"D:\kataid-workspace\kataid-data\build"

ENTRY_RE = re.compile(r"^(\S+)\s+(\S+)\s+\[\[(.+?)\]\]\s+/(.+)/\s*$")
TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z'-]*")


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
            trad, simp, pinyin, gloss = m.groups()
            senses = [s.strip() for s in gloss.split("/") if s.strip()]
            entries.append((simp, senses))
    return entries


def clean_sense(s):
    s = re.sub(r"\([^)]*\)", " ", s)          # drop (slang), (colloquial) markers
    s = re.sub(r"CL:[^/]*", " ", s)           # drop classifier notes
    s = s.replace(";", ",")
    return s


def build_inverted(entries):
    """indonesian key -> {chinese headword: hits}"""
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


def main():
    top = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
    entries = parse_dict(RAW + r"\CC-CPLUSDICT_id.u8")
    print("dict entries:", len(entries))
    inv = build_inverted(entries)
    print("inverted keys:", len(inv))

    freq = load_freq(RAW + r"\id_50k.txt")
    print("freq words:", len(freq))

    rows = []
    for rank, (word, count) in enumerate(freq[:top], 1):
        key = word.lower()
        glosses = inv.get(key)
        if not glosses:
            continue
        ranked = sorted(glosses.items(), key=lambda kv: (-kv[1], len(kv[0])))
        rows.append({
            "rank": rank,
            "word": word,
            "count": count,
            "zh": [h for h, _ in ranked[:6]],
            "hits": ranked[0][1],
            "sources": len(ranked),
        })

    with open(OUT + r"\candidates.tsv", "w", encoding="utf-8", newline="") as f:
        f.write("rank\tword\tcount\tzh\tsources\n")
        for r in rows:
            f.write(f"{r['rank']}\t{r['word']}\t{r['count']}\t{'|'.join(r['zh'])}\t{r['sources']}\n")

    with open(OUT + r"\candidates.json", "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)

    covered = len(rows)
    print(f"candidates with chinese gloss: {covered}/{top}")
    for r in rows[:40]:
        print(f"{r['rank']:>5} {r['word']:<12} {'|'.join(r['zh'][:4])}")


if __name__ == "__main__":
    main()
