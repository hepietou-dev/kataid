"""Merge L1 units + authored frequency words + spares into assets/words.json (5000 words)."""
import glob
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

DATA = r"D:\kataid-workspace\kataid-data"
BUILD = DATA + r"\build"
ASSETS = r"D:\kataid-workspace\kataid-android\app\src\main\assets\words.json"
UNIT_SIZE = 50
TARGET = 5000


def load_l1():
    names = {}
    prev = json.load(io.open(BUILD + r"\out\words_l1.json", encoding="utf-8"))
    for u in prev["units"]:
        names[u["id"]] = u["name"]
    units = []
    for path in sorted(glob.glob(BUILD + r"\l1\u*.json")):
        raw = json.load(io.open(path, encoding="utf-8"))
        uid = raw[0]["unit"]
        name = names.get(uid, "第%d单元" % uid)
        words = [
            {
                "w": r["w"],
                "z": r["zh"],
                "p": r.get("pos", ""),
                "e": r["ex"],
                "ez": r["exz"],
                "n": r.get("note", ""),
            }
            for r in raw
        ]
        units.append((uid, name, words))
    return units


def load_list():
    words = {}
    for line in io.open(BUILD + r"\authored\list.txt", encoding="utf-8"):
        parts = line.rstrip("\n").split("\t")
        if len(parts) >= 2:
            words[int(parts[0])] = parts[1]
    return words


def load_authored():
    head = load_list()
    rows = []
    for path in sorted(glob.glob(BUILD + r"\authored\a_*.txt")):
        for line in io.open(path, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            parts = line.split("|")
            if len(parts) == 2 and parts[1] == "DROP":
                continue
            if len(parts) != 5:
                raise SystemExit("bad line in %s: %r" % (path, line))
            rows.append((int(parts[0]), parts[1], parts[2], parts[3], parts[4]))
    rows.sort(key=lambda r: r[0])
    out = []
    for rid, z, p, e, ez in rows:
        if rid not in head:
            raise SystemExit("id %d not in list.txt" % rid)
        out.append({"w": head[rid], "z": z, "p": p, "e": e, "ez": ez, "n": ""})
    return out

def load_spares():
    words = []
    for line in io.open(BUILD + r"\authored\spares.txt", encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        parts = line.split("|")
        if len(parts) != 5:
            raise SystemExit("bad spare line: %r" % line)
        words.append(
            {"w": parts[0], "z": parts[1], "p": parts[2], "e": parts[3], "ez": parts[4], "n": ""}
        )
    return words


def main():
    l1_units = load_l1()
    tail = load_authored() + load_spares()

    seen = set()
    for _, _, words in l1_units:
        for w in words:
            key = w["w"].lower()
            if key in seen:
                print("note: L1 repeats headword", w["w"])
            seen.add(key)
    for w in tail:
        key = w["w"].lower()
        if key in seen:
            raise SystemExit("duplicate headword: " + w["w"])
        seen.add(key)

    total = sum(len(u[2]) for u in l1_units) + len(tail)
    print("L1 words:", sum(len(u[2]) for u in l1_units), "tail words:", len(tail), "total:", total)
    if total != TARGET:
        raise SystemExit("expected %d words, got %d" % (TARGET, total))

    out_units = []
    wid = 1
    for uid, name, words in l1_units:
        out_units.append(
            {"id": uid, "name": name, "words": [dict(w, id=wid + i) for i, w in enumerate(words)]}
        )
        wid += len(words)

    next_uid = max(u[0] for u in l1_units) + 1
    for start in range(0, len(tail), UNIT_SIZE):
        chunk = tail[start:start + UNIT_SIZE]
        out_units.append(
            {
                "id": next_uid,
                "name": "第%d单元" % next_uid,
                "words": [dict(w, id=wid + i) for i, w in enumerate(chunk)],
            }
        )
        wid += len(chunk)
        next_uid += 1

    doc = {"version": 2, "units": out_units}
    with io.open(ASSETS, "w", encoding="utf-8", newline="\n") as f:
        json.dump(doc, f, ensure_ascii=False, separators=(",", ":"))
    print("units:", len(out_units), "words:", sum(len(u["words"]) for u in out_units))
    print("bytes:", os.path.getsize(ASSETS))

    bad = 0
    for u in out_units:
        for w in u["words"]:
            if not re.search(r"\b" + re.escape(w["w"]) + r"\b", w["e"], re.IGNORECASE):
                print("MISSING HEADWORD:", w["w"], "|", w["e"])
                bad += 1
    print("whole-word failures:", bad)


if __name__ == "__main__":
    main()
