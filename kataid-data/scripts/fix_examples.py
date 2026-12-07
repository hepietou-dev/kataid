import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

L1 = r"D:\kataid-workspace\kataid-data\build\l1"

FIX = {
    "sapa": ("Sapa dia dulu sebelum masuk.", "先跟他打个招呼再进去。"),
    "tiga": ("Ada tiga buku di atas meja.", "桌上有三本书。"),
    "hitung": ("Ayo hitung jumlah uang ini.", "来数一下这笔钱。"),
    "angin": ("Angin hari ini kencang sekali.", "今天风很大。"),
    "langit": ("Langit hari ini biru sekali.", "今天的天空很蓝。"),
    "suami": ("Suami saya bekerja di luar kota.", "我丈夫在外地工作。"),
    "umur": ("Berapa umur dia?", "他多大年纪？"),
    "sambal": ("Sambal ini pedas sekali.", "这个辣椒酱很辣。"),
    "harga": ("Harga buku ini terlalu mahal.", "这本书太贵了。"),
    "piring": ("Piring ini kosong.", "这个盘子是空的。"),
    "sepeda": ("Dia naik sepeda ke sekolah.", "他骑自行车上学。"),
    "beri": ("Tolong beri saya air.", "请给我水。"),
    "sebab": ("Apa sebab dia tidak datang?", "他为什么不来？"),
}

changed = 0
for name in sorted(os.listdir(L1)):
    if not name.endswith(".json"):
        continue
    path = os.path.join(L1, name)
    data = json.load(open(path, encoding="utf-8"))
    dirty = False
    for w in data:
        if w["w"] in FIX and not re.search(r"\b" + re.escape(w["w"]) + r"\b", w["ex"], re.I):
            w["ex"], w["exz"] = FIX[w["w"]]
            dirty = True
            changed += 1
    if dirty:
        json.dump(data, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("patched", name)

print("修改词条:", changed)
