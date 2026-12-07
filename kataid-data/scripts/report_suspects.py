"""Report candidate words that look like English words or proper nouns.

CC-CEDICT's English glosses give two signals:
  * a headword is a proper name when its English gloss starts with a capital
    letter or names a place/person category;
  * an Indonesian candidate is really an English word when the string occurs as
    an English gloss token.
Both lists are printed for manual review before the final drop list is built.
"""
import gzip
import json
import re
import sys
from collections import defaultdict

sys.stdout.reconfigure(encoding="utf-8")

RAW = r"D:\kataid-workspace\kataid-data\raw"
OUT = r"D:\kataid-workspace\kataid-data\build"

ENTRY_RE = re.compile(r"^(\S+)\s+(\S+)\s+\[\[(.+?)\]\]\s+/(.+)/\s*$")
CEDICT_RE = re.compile(r"^(\S+)\s+(\S+)\s+\[(.+?)\]\s+/(.+)/\s*$")
TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z'-]*")
MAX_HEADWORD_LEN = 4

NAME_WORDS = {
    "surname", "place name", "given name", "county", "city", "province",
    "prefecture", "river", "mountain", "lake", "district", "island", "country",
    "capital", "town", "village", "state", "dynasty", "era", "deity", "god",
    "goddess", "saint", "emperor", "king", "queen", "prince", "princess",
    "brand", "company", "team", "club", "party", "university", "college",
    "hospital", "airport", "station", "street", "road", "avenue", "park",
}


def parse_id(path):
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


def parse_cedict(path):
    out = {}
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            m = CEDICT_RE.match(line.rstrip("\n"))
            if not m:
                continue
            _trad, simp, _pinyin, gloss = m.groups()
            out[simp] = gloss
    return out


def main():
    cands = json.load(open(OUT + r"\candidates5k.json", encoding="utf-8"))
    idn = parse_id(RAW + r"\CC-CPLUSDICT_id.u8")
    ced = parse_cedict(RAW + r"\cedict.txt.gz")
    print("id entries", len(idn), "cedict entries", len(ced))

    english_tokens = set()
    name_head = set()
    for simp, gloss in ced.items():
        toks = TOKEN_RE.findall(gloss)
        for t in toks:
            english_tokens.add(t.lower())
        first = gloss.split("/")[0].strip()
        low = gloss.lower()
        if (first[:1].isupper() and first[:1] not in "I") or any(w in low for w in NAME_WORDS):
            name_head.add(simp)
    print("english tokens", len(english_tokens), "name headwords", len(name_head))

    id_index = defaultdict(set)
    for simp, gloss in idn.items():
        g = re.sub(r"\([^)]*\)", " ", gloss)
        g = re.sub(r"CL:[^/]*", " ", g)
        for part in g.replace(";", ",").split(","):
            for t in TOKEN_RE.findall(part.strip().lower()):
                id_index[t].add(simp)

    eng_sus, name_sus = [], []
    for c in cands:
        w = c["word"].lower()
        heads = [h for h in c["zh"] if len(h) <= MAX_HEADWORD_LEN]
        nh = [h for h in heads if h in name_head]
        if heads and len(nh) * 2 >= len(heads):
            name_sus.append(c)
        if w in english_tokens:
            eng_sus.append(c)

    with open(OUT + r"\suspect_english.txt", "w", encoding="utf-8") as f:
        for c in eng_sus:
            f.write(f"{c['rank']}\t{c['word']}\t{c['sources']}\t{'|'.join(c['zh'][:3])}\n")
    with open(OUT + r"\suspect_names.txt", "w", encoding="utf-8") as f:
        for c in name_sus:
            f.write(f"{c['rank']}\t{c['word']}\t{c['sources']}\t{'|'.join(c['zh'][:3])}\n")

    print("english suspects:", len(eng_sus))
    print("name suspects:", len(name_sus))
    print("\n-- english suspects (word/sources) --")
    print(" ".join(f"{c['word']}({c['sources']})" for c in eng_sus[:200]))
    print("\n-- name suspects --")
    print(" ".join(f"{c['word']}" for c in name_sus[:200]))


if __name__ == "__main__":
    main()
