"""Merge curated unit files into the app word database and a review CSV."""
import csv
import glob
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")

BASE = r"D:\kataid-workspace\kataid-data"
L1 = os.path.join(BASE, "build", "l1")
OUT = os.path.join(BASE, "build", "out")

UNIT_NAMES = {
    1: "问候与礼貌",
    2: "人称与指示",
    3: "疑问与应答",
    4: "数字",
    5: "时间与天气",
    6: "家庭与人",
    7: "饮食",
    8: "场所与交通",
    9: "常用动词",
    10: "形容词与颜色",
    11: "连接词与虚词",
}


def main():
    os.makedirs(OUT, exist_ok=True)
    units = []
    wid = 0
    rows = []

    for path in sorted(glob.glob(os.path.join(L1, "u*.json"))):
        data = json.load(open(path, encoding="utf-8"))
        if not data:
            continue
        uid = data[0]["unit"]
        words = []
        for item in data:
            wid += 1
            words.append({
                "id": wid,
                "w": item["w"],
                "z": item["zh"],
                "p": item["pos"],
                "e": item["ex"],
                "ez": item["exz"],
                "i": item["img"] or "",
                "n": item["note"] or "",
            })
            rows.append([wid, uid, UNIT_NAMES.get(uid, ""), item["w"], item["pos"],
                         item["zh"], item["ex"], item["exz"], item["img"], item["note"]])
        units.append({"id": uid, "name": UNIT_NAMES.get(uid, f"单元{uid}"), "words": words})

    db = {"version": 1, "level": 1, "levelName": "L1 入门", "units": units}
    with open(os.path.join(OUT, "words_l1.json"), "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, separators=(",", ":"))

    with open(os.path.join(OUT, "words_l1_review.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "单元", "单元名", "印尼语", "词性", "中文", "例句", "例句译文", "图片关键词", "备注"])
        w.writerows(rows)

    size = os.path.getsize(os.path.join(OUT, "words_l1.json"))
    print(f"词数: {wid}  单元数: {len(units)}  words_l1.json: {size/1024:.1f} KB")
    print("带图片关键词:", sum(1 for r in rows if r[8]))


if __name__ == "__main__":
    main()
