"""Filter proper nouns and compositional forms out of the candidate pool.

A Chinese headword is a transliterated name when the Spanish and the Indonesian
dictionaries gloss it with the same Latin string (林肯 -> Lincoln / lincoln).
Common loanwords such as hotel also match across languages, so a headword only
counts as a name when it is rare in the Chinese sentence corpus.
"""
import bz2
import json
import re
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")

RAW = r"D:\kataid-workspace\kataid-data\raw"
OUT = r"D:\kataid-workspace\kataid-data\build"

ENTRY_RE = re.compile(r"^(\S+)\s+(\S+)\s+\[\[(.+?)\]\]\s+/(.+)/\s*$")
TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z'-]*")
MAX_HEADWORD_LEN = 4
NAME_ZH_FREQ = 25


def parse_dict(path):
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            m = ENTRY_RE.match(line)
            if not m:
                continue
            _trad, simp, _pinyin, gloss = m.groups()
            out[simp] = gloss
    return out


def gloss_tokens(gloss):
    gloss = re.sub(r"\([^)]*\)", " ", gloss)
    gloss = re.sub(r"CL:[^/]*", " ", gloss)
    toks = set()
    for part in gloss.replace(";", ",").split(","):
        for t in TOKEN_RE.findall(part.strip().lower()):
            toks.add(t)
    return toks


def chinese_freq(path, headwords):
    counts = Counter()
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
    cands = json.load(open(OUT + r"\candidates5k.json", encoding="utf-8"))
    print("candidates:", len(cands))

    es = parse_dict(RAW + r"\CC-CPLUSDICT_es.u8")
    idn = parse_dict(RAW + r"\CC-CPLUSDICT_id.u8")
    print("es entries:", len(es), "id entries:", len(idn))

    headwords = {h for c in cands for h in c["zh"] if len(h) <= MAX_HEADWORD_LEN}
    zf = chinese_freq(RAW + r"\cmn_sentences.tsv.bz2", headwords)

    translit = set()
    for h in headwords:
        if h not in es or h not in idn:
            continue
        if zf.get(h, 0) >= NAME_ZH_FREQ:
            continue
        shared = gloss_tokens(es[h]) & gloss_tokens(idn[h])
        if shared:
            translit.add(h)
    print("transliterated headwords:", len(translit))

    pool_words = {c["word"].lower() for c in cands}
    kept, dropped = [], []
    for c in cands:
        w = c["word"].lower()
        hits = [h for h in c["zh"] if len(h) <= MAX_HEADWORD_LEN]
        name_hits = [h for h in hits if h in translit]
        if hits and len(name_hits) * 2 >= len(hits):
            dropped.append((w, "name", hits[:3]))
            continue
        # "menjaganya" is "menjaga" plus the -nya clitic, not a vocabulary item
        if w.endswith("nya") and w[:-3] in pool_words:
            dropped.append((w, "clitic", hits[:3]))
            continue
        kept.append(c)

    print("kept:", len(kept), "dropped:", len(dropped))
    with open(OUT + r"\dropped.json", "w", encoding="utf-8") as f:
        json.dump(dropped, f, ensure_ascii=False, indent=1)
    print("dropped sample:", [d[0] for d in dropped[:60]])

    # refill from the wider pool if we fell short
    if len(kept) < 5000:
        print("SHORT by", 5000 - len(kept))
    with open(OUT + r"\candidates5k_filtered.json", "w", encoding="utf-8") as f:
        json.dump(kept, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
