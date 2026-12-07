"""Select the final 5000-word list from the candidate pool.

Signals used to reject entries:
  * proper nouns   - every Chinese headword is a name in CC-CEDICT
  * English words  - the string is an English gloss token, has little support in
                     the Indonesian dictionary and never occurs in the
                     Indonesian sentence corpus
  * clitic forms   - "menjaganya" is "menjaga" plus -nya, not a vocabulary item
"""
import bz2
import gzip
import json
import re
import sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")

RAW = r"D:\kataid-workspace\kataid-data\raw"
OUT = r"D:\kataid-workspace\kataid-data\build"
TARGET = 5000
MAX_HEADWORD_LEN = 4

ENTRY_RE = re.compile(r"^(\S+)\s+(\S+)\s+\[\[(.+?)\]\]\s+/(.+)/\s*$")
CEDICT_RE = re.compile(r"^(\S+)\s+(\S+)\s+\[(.+?)\]\s+/(.+)/\s*$")
TOKEN_RE = re.compile(r"[a-zA-Z][a-zA-Z'-]*")

NAME_RE = re.compile(
    r"\b(surname|place name|given name|county|city|province|prefecture|river|"
    r"mountain|lake|district|island|country|capital|town|village|dynasty|"
    r"deity|saint|emperor|queen|prince|princess|brand|airport|avenue)\b",
    re.I,
)

# loanwords that are spelled the same in English and are worth keeping
KEEP_LOANWORDS = {
    "air", "bus", "hotel", "radio", "video", "internet", "email", "film",
    "musik", "bank", "golf", "tenis", "program", "komputer", "sistem", "posisi",
    "politik", "ekonomi", "bisnis", "kamera", "laptop", "software", "data",
    "file", "website", "online", "mal", "mobil", "motor", "truk", "taksi",
    "bensin", "mesin", "teknologi", "informasi", "komunikasi", "organisasi",
    "pendidikan", "kesehatan", "lingkungan", "pemerintah", "perusahaan",
    "industri", "produksi", "ekspor", "impor", "transaksi", "investasi", "akun",
    "server", "jaringan", "aplikasi", "smartphone", "tablet", "baterai", "kabel",
    "layar", "tombol", "speaker", "keyboard", "mouse", "printer", "monitor",
    "memori", "kartu", "pulsa", "kuota", "sinyal", "wifi", "bluetooth", "gps",
    "navigasi", "lokasi", "alamat", "kode", "pos", "nomor", "identitas",
    "paspor", "visa", "tiket", "reservasi", "jadwal", "agenda", "kalender",
    "proyek", "laporan", "presentasi", "kontrak", "proposal", "budget", "biaya",
    "harga", "diskon", "promo", "transfer", "atm", "rekening", "tabungan",
    "pinjaman", "bunga", "pajak", "kurs", "dolar", "euro", "rupiah", "yen",
    "pound", "kredit", "debit", "asuransi", "pensiun", "gaji", "bonus",
    "konsumen", "pelanggan", "produk", "merek", "kualitas", "standar",
    "proses", "prosedur", "sistem", "metode", "strategi", "manajemen",
    "administrasi", "operasional", "teknis", "praktis", "logis", "fakta",
    "konsep", "ide", "solusi", "target", "fokus", "prioritas", "krisis",
    "risiko", "peluang", "persaingan", "inovasi", "kreatif", "efektif",
    "efisien", "produktif", "optimal", "maksimal", "minimal", "normal",
    "standar", "resmi", "legal", "ilegal", "kriminal", "polisi", "tentara",
    "senjata", "bom", "pistol", "planet", "astronot", "roket", "satelit",
    "galaksi", "atmosfer", "energi", "listrik", "baterai", "sel", "virus",
    "bakteri", "kanker", "vaksin", "obat", "dosis", "vitamin", "protein",
    "karbon", "oksigen", "nitrogen", "mineral", "logam", "plastik", "kaca",
    "beton", "semen", "kayu", "baja", "emas", "perak", "tembaga", "besi",
    "aluminium", "industri", "pabrik", "mesin", "robot", "sensor", "chip",
    "sirkuit", "koneksi", "jaringan", "internet", "digital", "analog",
    "elektronik", "mekanik", "otomatis", "manual", "remote", "kontrol",
    "monitor", "kamera", "foto", "video", "audio", "frekuensi", "gelombang",
    "sinyal", "antena", "satelit", "orbit", "ruang", "waktu", "massa", "gaya",
    "kecepatan", "percepatan", "tekanan", "suhu", "volume", "dimensi", "ukuran",
    "skala", "persen", "rasio", "statistik", "grafik", "tabel", "diagram",
    "angka", "nomor", "kode", "simbol", "tanda", "label", "kategori", "kelas",
    "grup", "tim", "anggota", "pemimpin", "manajer", "direktur", "ceo",
    "presiden", "menteri", "gubernur", "bupati", "walikota", "camat",
    "lurah", "kades", "rapat", "sidang", "voting", "suara", "partai",
    "oposisi", "koalisi", "pemilu", "demokrasi", "republik", "monarki",
    "kerajaan", "kekaisaran", "koloni", "merdeka", "kemerdekaan", "revolusi",
    "demonstrasi", "protes", "unjuk rasa", "kerusuhan", "konflik", "perang",
    "damai", "perjanjian", "traktat", "aliansi", "blok", "pakta", "sanksi",
    "embargo", "diplomasi", "negosiasi", "kompromi", "konsensus", "voting",
    "referendum", "konstitusi", "uud", "hukum", "undang", "peraturan",
    "pasal", "ayat", "saksi", "bukti", "sidang", "pengadilan", "hakim",
    "jaksa", "pengacara", "tersangka", "terdakwa", "korban", "pelaku",
    "kejahat", "pencurian", "perampokan", "pembunuhan", "korupsi", "suap",
    "penipuan", "pemalsuan", "narkoba", "ganja", "kokain", "heroin", "morfin",
    "alkohol", "rokok", "tembakau", "kafein", "gula", "garam", "lemak",
    "kalori", "diet", "vegetarian", "vegan", "organik", "genetik", "kromosom",
    "dna", "rna", "sel", "jaringan", "organ", "otak", "jantung", "paru",
    "hati", "ginjal", "lambung", "usus", "darah", "tulang", "otot", "saraf",
    "kulit", "rambut", "kuku", "mata", "telinga", "hidung", "mulut", "lidah",
    "gigi", "tenggorokan", "leher", "bahu", "lengan", "siku", "pergelangan",
    "tangan", "jari", "kuku", "dada", "perut", "pinggang", "punggung",
    "pinggul", "paha", "lutut", "betis", "kaki", "telapak", "tumit",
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
            _t, simp, _p, gloss = m.groups()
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
            _t, simp, _p, gloss = m.groups()
            out[simp] = gloss
    return out


def tatoeba_lowercase(path, words):
    low = Counter()
    tok = re.compile(r"[A-Za-z][A-Za-z'-]*")
    with bz2.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            text = line.split("\t", 2)[-1]
            for t in tok.findall(text):
                tl = t.lower()
                if t[0].islower() and tl in words:
                    low[tl] += 1
    return low


def main():
    pool = json.load(open(OUT + r"\candidates_pool.json", encoding="utf-8"))
    print("pool:", len(pool))
    idn = parse_id(RAW + r"\CC-CPLUSDICT_id.u8")
    ced = parse_cedict(RAW + r"\cedict.txt.gz")

    english_tokens = set()
    name_head = set()
    for simp, gloss in ced.items():
        for t in TOKEN_RE.findall(gloss):
            english_tokens.add(t.lower())
        first = gloss.split("/")[0].strip()
        if first[:1].isupper() and first[:1] != "I":
            name_head.add(simp)
        elif NAME_RE.search(gloss):
            name_head.add(simp)
    print("english tokens:", len(english_tokens), "name headwords:", len(name_head))

    pool_words = {c["word"].lower() for c in pool}
    low = tatoeba_lowercase(RAW + r"\ind_sentences.tsv.bz2", pool_words)

    kept, dropped = [], []
    for c in pool:
        w = c["word"].lower()
        heads = [h for h in c["zh"] if len(h) <= MAX_HEADWORD_LEN]
        if not heads:
            dropped.append((w, "no-headword"))
            continue
        if all(h in name_head for h in heads):
            dropped.append((w, "name"))
            continue
        if c["sources"] < 2:
            dropped.append((w, "weak"))
            continue
        if w.endswith("nya") and w[:-3] in pool_words:
            dropped.append((w, "clitic"))
            continue
        if (w in english_tokens and w not in KEEP_LOANWORDS
                and c["sources"] < 300 and low.get(w, 0) == 0):
            dropped.append((w, "english"))
            continue
        kept.append(c)

    print("kept:", len(kept), "dropped:", len(dropped))
    by_reason = defaultdict(list)
    for w, r in dropped:
        by_reason[r].append(w)
    for r, ws in by_reason.items():
        print(f"  {r}: {len(ws)}")

    with open(OUT + r"\dropped_review.txt", "w", encoding="utf-8") as f:
        for r, ws in by_reason.items():
            f.write(f"## {r}\n")
            f.write(" ".join(ws) + "\n\n")

    final = kept[:TARGET]
    for i, c in enumerate(final, 1):
        c["id"] = i
    with open(OUT + r"\words5k_candidates.json", "w", encoding="utf-8") as f:
        json.dump(final, f, ensure_ascii=False, indent=1)
    print("final:", len(final), "rank range:", final[0]["rank"], "-", final[-1]["rank"])


if __name__ == "__main__":
    main()
