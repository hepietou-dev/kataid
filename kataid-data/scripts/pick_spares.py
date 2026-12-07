"""Dump the kept-but-unselected candidates so dropped ids can be back-filled."""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import select_5000 as s  # noqa: E402

OUT = s.OUT


def main():
    pool = json.load(open(OUT + r"\candidates_pool.json", encoding="utf-8"))
    idn = s.parse_id(s.RAW + r"\CC-CPLUSDICT_id.u8")
    ced = s.parse_cedict(s.RAW + r"\cedict.txt.gz")

    english_tokens = set()
    name_head = set()
    for simp, gloss in ced.items():
        for t in s.TOKEN_RE.findall(gloss):
            english_tokens.add(t.lower())
        first = gloss.split("/")[0].strip()
        if first[:1].isupper() and first[:1] != "I":
            name_head.add(simp)
        elif s.NAME_RE.search(gloss):
            name_head.add(simp)

    pool_words = {c["word"].lower() for c in pool}
    low = s.tatoeba_lowercase(s.RAW + r"\ind_sentences.tsv.bz2", pool_words)

    kept = []
    for c in pool:
        w = c["word"].lower()
        heads = [h for h in c["zh"] if len(h) <= s.MAX_HEADWORD_LEN]
        if not heads:
            continue
        if all(h in name_head for h in heads):
            continue
        if c["sources"] < 2:
            continue
        if w.endswith("nya") and w[:-3] in pool_words:
            continue
        if (w in english_tokens and w not in s.KEEP_LOANWORDS
                and c["sources"] < 300 and low.get(w, 0) == 0):
            continue
        kept.append(c)

    print("kept:", len(kept))
    spares = kept[s.TARGET:]
    print("spares:", len(spares))
    with open(OUT + r"\spares.json", "w", encoding="utf-8") as f:
        json.dump(spares, f, ensure_ascii=False, indent=1)
    for c in spares[:120]:
        print(c["rank"], c["word"], "|", "/".join(c["zh"][:4]), "|", c["sources"])


if __name__ == "__main__":
    main()
