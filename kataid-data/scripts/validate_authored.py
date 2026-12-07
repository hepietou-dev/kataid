"""Validate authored content against the candidate list."""
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

BASE = r"D:\kataid-workspace\kataid-data\build\authored"
WORD_RE = re.compile(r"^[a-zA-Z][a-zA-Z'-]*$")
CJK_RE = re.compile(r"[\u4e00-\u9fff]")
ALLOWED_POS = {"n", "v", "adj", "adv", "pron", "prep", "conj", "num", "det", "part", "phr", ""}


def main():
    words = {}
    with open(os.path.join(BASE, "list.txt"), encoding="utf-8") as f:
        for line in f:
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 2:
                words[int(parts[0])] = parts[1]

    seen = set()
    errors = []
    drops = 0
    for path in sorted(glob.glob(os.path.join(BASE, "a_*.txt"))):
        name = os.path.basename(path)
        with open(path, encoding="utf-8") as f:
            for lineno, line in enumerate(f, 1):
                line = line.rstrip("\n")
                if not line.strip():
                    continue
                parts = line.split("|")
                tag = f"{name}:{lineno}"
                if len(parts) == 2 and parts[1] == "DROP":
                    try:
                        seen.add(int(parts[0]))
                    except ValueError:
                        errors.append(f"{tag} bad id {parts[0]!r}")
                        continue
                    drops += 1
                    continue
                if len(parts) != 5:
                    errors.append(f"{tag} field count {len(parts)}")
                    continue
                sid, z, p, e, ez = parts
                try:
                    wid = int(sid)
                except ValueError:
                    errors.append(f"{tag} bad id {sid!r}")
                    continue
                if wid in seen:
                    errors.append(f"{tag} duplicate id {wid}")
                seen.add(wid)
                w = words.get(wid)
                if w is None:
                    errors.append(f"{tag} unknown id {wid}")
                    continue
                if not CJK_RE.search(z):
                    errors.append(f"{tag} {w} z has no CJK: {z!r}")
                if p not in ALLOWED_POS:
                    errors.append(f"{tag} {w} bad pos {p!r}")
                if not CJK_RE.search(ez):
                    errors.append(f"{tag} {w} ez has no CJK: {ez!r}")
                if not re.search(r"\b" + re.escape(w) + r"\b", e, re.IGNORECASE):
                    errors.append(f"{tag} {w} missing headword in sentence: {e!r}")
                if not re.match(r"^[A-Z]", e):
                    errors.append(f"{tag} {w} sentence not capitalised: {e!r}")
                if e[-1] not in ".?!":
                    errors.append(f"{tag} {w} sentence bad ending: {e!r}")
                if not WORD_RE.match(w):
                    errors.append(f"{tag} {w} suspicious headword")

    print(f"authored: {len(seen)}  drops: {drops}  valid: {len(seen) - drops}")
    print(f"errors: {len(errors)}")
    for msg in errors[:60]:
        print(" ", msg)


if __name__ == "__main__":
    main()
