"""Validate the hand-curated L1 word list."""
import glob
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

L1 = r"D:\kataid-workspace\kataid-data\build\l1"
RAW = r"D:\kataid-workspace\kataid-data\raw"

REQUIRED = ["w", "zh", "pos", "unit", "ex", "exz", "img", "note"]
ENGLISH = {"please", "the", "is", "are", "you", "and", "with", "for", "this", "that",
           "very", "good", "morning", "thanks", "sorry", "hello", "ok", "okay", "yes", "no"}
POS_OK = {"n", "v", "adj", "adv", "pron", "prep", "conj", "num", "det", "part", "phr"}


def load_freq():
    rank = {}
    with open(RAW + r"\id_50k.txt", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            p = line.split()
            if len(p) == 2:
                rank[p[0].lower()] = i
    return rank


def main():
    freq = load_freq()
    words = []
    problems = []

    for path in sorted(glob.glob(os.path.join(L1, "u*.json"))):
        name = os.path.basename(path)
        try:
            data = json.load(open(path, encoding="utf-8"))
        except Exception as e:
            problems.append(f"{name}: JSON 解析失败 {e}")
            continue
        if not isinstance(data, list):
            problems.append(f"{name}: 顶层不是数组")
            continue
        for i, item in enumerate(data, 1):
            tag = f"{name}#{i}"
            for k in REQUIRED:
                if k not in item:
                    problems.append(f"{tag}: 缺少字段 {k}")
            if item.get("pos") not in POS_OK:
                problems.append(f"{tag}: 词性异常 {item.get('pos')}")
            ex = item.get("ex", "")
            for tok in re.findall(r"[A-Za-z]+", ex):
                if tok.lower() in ENGLISH:
                    problems.append(f"{tag} {item.get('w')}: 例句疑似混入英文 -> {ex}")
            if not ex.strip() or not item.get("exz", "").strip():
                problems.append(f"{tag} {item.get('w')}: 例句或译文为空")
            words.append(item)

    seen = {}
    for item in words:
        key = item["w"]
        seen.setdefault(key, []).append(item)

    dups = {k: v for k, v in seen.items() if len(v) > 1}
    print(f"总词数: {len(words)}  唯一词数: {len(seen)}")

    if dups:
        print("\n=== 重复词 ===")
        for k, v in dups.items():
            units = [f"u{x['unit']:02d}" for x in v]
            print(f"  {k}: {units}")

    missing = []
    low = []
    for item in words:
        key = item["w"].lower()
        r = freq.get(key)
        if r is None:
            missing.append(item["w"])
        elif r > 5000:
            low.append((item["w"], r))
    if missing:
        print(f"\n=== 不在 5 万词频表中的词 ({len(missing)}) ===")
        print("  " + ", ".join(missing))
    if low:
        print(f"\n=== 词频排名 5000 以外 ({len(low)}) ===")
        print("  " + ", ".join(f"{w}({r})" for w, r in sorted(low, key=lambda x: x[1])))

    if problems:
        print(f"\n=== 字段/内容问题 ({len(problems)}) ===")
        for p in problems:
            print("  " + p)
    else:
        print("\n字段与例句检查通过")

    with_img = sum(1 for x in words if x.get("img"))
    print(f"\n带图片关键词: {with_img}/{len(words)}")


if __name__ == "__main__":
    main()
