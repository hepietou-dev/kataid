"""Check every token in the L1 example sentences against the Indonesian frequency list.

Tokens missing from the list are either proper nouns, numbers, or possible typos.
"""
import glob
import json
import os
import re
import sys
from collections import Counter

sys.stdout.reconfigure(encoding="utf-8")

L1 = r"D:\kataid-workspace\kataid-data\build\l1"
RAW = r"D:\kataid-workspace\kataid-data\raw"

PROPER = {
    "budi", "jakarta", "bandung", "surabaya", "padang", "bali", "indonesia", "beijing",
    "shanghai", "bu", "pak", "mary", "bahasa", "inggris", "cina", "senin", "selasa",
    "rabu", "kamis", "jumat", "sabtu", "minggu",
}


def load_vocab():
    vocab = set()
    with open(RAW + r"\id_50k.txt", encoding="utf-8") as f:
        for line in f:
            p = line.split()
            if len(p) == 2:
                vocab.add(p[0].lower())
    return vocab


def main():
    vocab = load_vocab()
    unknown = Counter()
    where = {}
    total_tokens = 0

    for path in sorted(glob.glob(os.path.join(L1, "u*.json"))):
        for item in json.load(open(path, encoding="utf-8")):
            ex = item["ex"]
            for tok in re.findall(r"[A-Za-z][A-Za-z'-]*", ex):
                total_tokens += 1
                low = tok.lower()
                if low in vocab or low in PROPER:
                    continue
                base = low
                for suf in ("nya", "ku", "mu", "kan", "an", "i", "lah", "kah", "pun"):
                    if base.endswith(suf) and base[: -len(suf)] in vocab:
                        base = base[: -len(suf)]
                        break
                if base in vocab:
                    continue
                unknown[low] += 1
                where.setdefault(low, f"{item['w']} -> {ex}")

    print(f"例句总词次: {total_tokens}")
    print(f"词频表外的词形: {len(unknown)}")
    for w, c in unknown.most_common():
        print(f"  {w} x{c}   ({where[w]})")


if __name__ == "__main__":
    main()
