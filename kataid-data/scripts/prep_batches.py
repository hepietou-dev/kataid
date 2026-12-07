"""Prepare authoring batches for the 5000-word database.

Words already curated by hand in L1 are reused verbatim. Everything else is
handed to authoring agents that fix the auto-gloss and write a POS tag plus an
example sentence with its Chinese translation.
"""
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

BASE = r"D:\kataid-workspace\kataid-data"
OUT = os.path.join(BASE, "build")
BATCH_DIR = os.path.join(OUT, "batches")
BATCH_SIZE = 250


def load_l1():
    l1 = json.load(open(os.path.join(OUT, "out", "words_l1.json"), encoding="utf-8"))
    m = {}
    for u in l1["units"]:
        for w in u["words"]:
            m[w["w"].lower()] = {
                "w": w["w"], "z": w["z"], "p": w["p"],
                "e": w["e"], "ez": w["ez"], "n": w["n"],
            }
    return m


def main():
    os.makedirs(BATCH_DIR, exist_ok=True)
    cands = json.load(open(os.path.join(OUT, "words5k_candidates.json"), encoding="utf-8"))
    l1 = load_l1()

    cw = {c["word"].lower() for c in cands}
    l1_only = [l1[w] for w in sorted(l1) if w not in cw]
    print("L1-only curated words:", len(l1_only))

    reused = [c for c in cands if c["word"].lower() in l1]
    todo = [c for c in cands if c["word"].lower() not in l1]
    print("reused from L1:", len(reused), "to author:", len(todo))

    # keep the frequency order but drop the tail so the total stays at 5000
    keep_n = 5000 - len(l1_only) - len(reused)
    todo = todo[:keep_n]
    print("authoring after trim:", len(todo), "total:", len(l1_only) + len(reused) + len(todo))

    batches = []
    for i in range(0, len(todo), BATCH_SIZE):
        chunk = todo[i:i + BATCH_SIZE]
        idx = len(batches) + 1
        path = os.path.join(BATCH_DIR, f"in_{idx:02d}.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(
                [{"id": c["id"], "w": c["word"], "auto": "|".join(c["zh"][:3])}
                 for c in chunk],
                f, ensure_ascii=False, indent=1)
        batches.append({"batch": idx, "in": path,
                        "out": os.path.join(BATCH_DIR, f"out_{idx:02d}.json"),
                        "count": len(chunk)})
    print("batches:", len(batches))

    with open(os.path.join(BATCH_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(batches, f, ensure_ascii=False, indent=1)

    with open(os.path.join(OUT, "l1_only.json"), "w", encoding="utf-8") as f:
        json.dump(l1_only, f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "reused_from_l1.json"), "w", encoding="utf-8") as f:
        json.dump([l1[c["word"].lower()] for c in reused], f, ensure_ascii=False, indent=1)
    with open(os.path.join(OUT, "todo_words.json"), "w", encoding="utf-8") as f:
        json.dump(todo, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
