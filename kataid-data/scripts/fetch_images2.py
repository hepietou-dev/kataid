"""Fetch one openly licensed photo per word from Wikimedia Commons (v2).

v2 changes vs v1:
  * search restricted to filemime:image/jpeg (real photos, no diagrams/svgs)
  * rejects files sitting in artwork/maps/diagrams/heraldry categories
  * requires the keyword head token to appear in the file title
  * retries with backoff on HTTP errors
  * numbers get no image, colours get a generated swatch instead
Output: webp/<id>.webp (256x256 centre crop) + manifest_l1.json
"""
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw

sys.stdout.reconfigure(encoding="utf-8")

BASE = r"D:\kataid-workspace\kataid-data"
WORDS = os.path.join(BASE, "build", "out", "words_l1.json")
WEBP = r"D:\kataid-workspace\kataid-images\webp"
MANIFEST = r"D:\kataid-workspace\kataid-images\manifest_l1.json"

API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "kataid-dict-builder/2.0 (Indonesian learning app; local build)"}

BLOCK = ("by-sa", "sharealike", "share-alike", "nc", "noncommercial", "non-commercial",
         "nd", "noderivs", "gfdl", "fair use", "copyright")
BAD_TITLE = ("map", "logo", "diagram", "chart", "coat of arms", "flag", "seal",
             "signature", "stamp", "graph", "icon", "svg", "screenshot", "poster",
             "locator", "blank", "orthographic", "cover", "page", "plate", "fig",
             "painting", "drawing", "sketch", "illustration", "engraving", "woodcut",
             "lithograph", "etching", "manuscript", "coin", "banknote", "newspaper",
             "advert", "album", "print of", "portrait of",
             "nude", "naked", "nudity", "erotic", "topless", "genital", "penis",
             "vagina", "sexual", "prostitut", "stripper",
             "statue", "sculpture", "bust", "monument", "memorial", "artwork",
             "museum", "figurine", "doll", "toy", "cartoon", "render", "3d model",
             "rp-f-", "rp-p-", "nypl", "yale center", "rijksmuseum", "british art",
             "study of a", "portrait study", "boek", "scène", "unknown date",
             "cockpit", "control panel", "warning sign", "shuttle bus", "film still")
BAD_CAT = re.compile(
    r"(paintings|drawings|engravings|illustrations|watercolou?rs|lithograph|etchings|"
    r"maps|diagrams|charts|graphs|heraldry|coats of arms|coins|stamps|manuscripts|"
    r"album covers|logos|posters|screenshots|flags|banners|icons|sculptures|statues|"
    r"reliefs|mosaics|frescoes|tapestries|cartoons|comics|anime|manga|video games|"
    r"film stills|book covers|newspapers|advertisements|postcards|banknotes|"
    r"medals|badges|emblems|seals|typography|fonts|scrolls|woodcuts|linocuts|"
    r"artworks|2d work|digital representation|pd-art|reproductions|"
    r"photographs of paintings|photographs of sculptures)", re.I)

# Extra title tokens accepted for each word, so files whose title uses a synonym
# ("Rooster" for ayam) still match.
SYNONYMS = {
    "ayam": ["chicken", "rooster", "hen", "poultry", "gallus", "broiler"],
    "ikan": ["fish", "ikan", "seafood"],
    "mangga": ["mango", "mangifera"],
    "kue": ["cake", "pastry", "cookie", "bakery", "kue", "dessert"],
    "sate": ["satay", "sate", "skewer", "kebab"],
    "jam": ["clock", "watch"],
    "cuaca": ["weather", "cloud", "sky", "meteorolog"],
    "gelas": ["glass", "cup", "tumbler"],
    "rumah": ["house", "home", "cottage"],
    "rumah sakit": ["hospital", "clinic"],
    "bank": ["bank"],
    "mobil": ["car", "automobile"],
    "motor": ["motorcycle", "motorbike", "scooter"],
    "pesawat": ["airplane", "aircraft", "plane", "boeing", "airbus"],
    "tidur": ["sleep", "sleeping", "asleep", "nap"],
    "belajar": ["study", "studying", "student", "learning"],
    "pakai": ["wear", "wearing", "clothes", "clothing", "dress"],
    "sakit": ["sick", "ill", "patient", "hospital"],
    "air": ["water", "aqua"],
    "teh": ["tea", "teh"],
    "susu": ["milk", "dairy"],
    "nasi": ["rice", "nasi"],
    "mi": ["noodle", "mie", "pasta", "spaghetti"],
    "semangka": ["watermelon", "semangka"],
    "pisang": ["banana", "pisang"],
    "jeruk": ["orange", "citrus", "jeruk", "lime"],
    "orang": ["crowd", "people", "person"],
    "teman": ["friend", "friends", "friendship"],
    "laki-laki": ["man", "men", "male"],
    "perempuan": ["woman", "women", "female"],
    "pria": ["man", "male"],
    "wanita": ["woman", "female"],
    "keluarga": ["family", "families"],
    "anak": ["child", "children", "kid"],
    "anak laki-laki": ["boy"],
    "anak perempuan": ["girl"],
    "ayah": ["father", "dad"],
    "ibu": ["mother", "mom"],
    "kakek": ["grandfather", "old man", "elderly"],
    "nenek": ["grandmother", "old woman", "elderly"],
    "guru": ["teacher", "teaching"],
    "murid": ["student", "pupil", "classroom"],
    "sekolah": ["school"],
    "toko": ["shop", "store"],
    "pasar": ["market", "bazaar"],
    "hotel": ["hotel"],
    "restoran": ["restaurant", "dining"],
    "masjid": ["mosque", "masjid"],
    "gereja": ["church"],
    "stasiun": ["station", "railway"],
    "terminal": ["terminal", "bus"],
    "bandara": ["airport"],
    "pelabuhan": ["harbor", "harbour", "port", "dock"],
    "jalan": ["road", "street", "path"],
    "jalan raya": ["highway", "road", "street"],
    "jembatan": ["bridge"],
    "bus": ["bus", "coach"],
    "kereta": ["train", "railway", "locomotive"],
    "kapal": ["ship", "boat", "vessel"],
    "sepeda": ["bicycle", "bike", "cycling"],
    "taksi": ["taxi", "cab"],
    "becak": ["rickshaw", "becak", "tricycle"],
    "duduk": ["sitting", "sit", "seated"],
    "berdiri": ["standing", "stand"],
    "baca": ["reading", "read", "book"],
    "tulis": ["writing", "write", "pen"],
    "masak": ["cooking", "cook", "kitchen", "pot"],
    "cuci": ["washing", "wash", "dishes", "laundry"],
    "tertawa": ["laugh", "laughing", "laughter"],
    "menangis": ["crying", "cry", "tears"],
    "senyum": ["smile", "smiling"],
    "lari": ["running", "run", "runner", "marathon"],
    "hujan": ["rain", "raining", "rainy"],
    "angin": ["wind", "windy"],
    "petir": ["lightning", "thunder"],
    "bintang": ["star", "stars", "starry"],
    "matahari": ["sun", "sunny", "solar"],
    "langit": ["sky", "clouds"],
    "bumi": ["earth", "planet", "globe"],
    "bayi": ["baby", "infant", "newborn"],
    "menikah": ["wedding", "marriage", "bride", "groom"],
    "tamu": ["guest", "visitor"],
    "desa": ["village", "rural", "countryside"],
    "kota": ["city", "skyline", "urban", "downtown"],
    "makan": ["eating", "eat", "meal"],
    "minum": ["drinking", "drink"],
    "kopi": ["coffee", "espresso", "latte"],
    "roti": ["bread", "bakery", "loaf"],
    "telur": ["egg", "eggs"],
    "daging": ["meat", "beef", "steak"],
    "sapi": ["cow", "cattle", "bull"],
    "babi": ["pig", "pork", "hog"],
    "sayur": ["vegetable", "vegetables", "greens"],
    "buah": ["fruit", "fruits"],
    "apel": ["apple", "apples"],
    "bakso": ["meatball", "bakso"],
    "nasi goreng": ["fried rice", "nasi goreng"],
    "gado-gado": ["gado", "salad"],
    "rendang": ["rendang"],
    "sambal": ["sambal", "chili", "sauce"],
    "kecap": ["soy sauce", "kecap"],
    "garam": ["salt"],
    "gula": ["sugar"],
    "merica": ["pepper", "peppercorn"],
    "pedas": ["chili", "chilli", "pepper", "spicy"],
    "lapar": ["hungry", "hunger", "eating"],
    "haus": ["thirsty", "drinking", "drink"],
    "sarapan": ["breakfast"],
    "bayar": ["pay", "paying", "payment", "cash"],
    "harga": ["price", "tag", "sale"],
    "uang": ["money", "cash", "banknote"],
    "piring": ["plate", "dish"],
    "kantor": ["office"],
    "bertemu": ["handshake", "meeting", "greeting"],
    "selamat ulang tahun": ["birthday", "cake"],
    "hari": ["calendar", "day"],
    "jalan kaki": ["walking", "walk", "pedestrian"],
    "masuk": ["door", "entrance", "entry"],
    "keluar": ["exit", "door"],
    "mandi": ["bath", "shower", "bathing"],
    "lihat": ["eye", "eyes", "looking"],
    "dengar": ["ear", "listening"],
    "beli": ["shopping", "buy", "purchase"],
    "tunggu": ["waiting", "queue"],
    "kerja": ["work", "working", "office", "desk"],
    "mengajar": ["teaching", "teacher", "classroom"],
    "main": ["playing", "play", "children"],
    "panas": ["desert", "hot", "heat", "dunes"],
    "dingin": ["ice", "snow", "cold", "frost"],
    "cerah": ["sunny", "clear"],
    "mendung": ["overcast", "cloudy", "clouds"],
    "pagi": ["sunrise", "morning", "dawn"],
    "siang": ["noon", "midday", "day"],
    "sore": ["sunset", "afternoon", "dusk"],
    "malam": ["night", "evening"],
}

WORD_BAN = {
    "matahari": ("sunset", "sun set", "sunrise", "sun rise", "dawn", "dusk", "night"),
    "siang": ("sunset", "sunrise", "night", "dawn", "dusk"),
    "pagi": ("sunset", "night"),
    "sore": ("sunrise", "night"),
    "malam": ("day", "noon"),
    "panas": ("sunset", "night", "sun"),
    "cerah": ("night", "sunset"),
    "langit": ("night", "sunset"),
    "bintang": ("day"),
    "hitam": (),
    "teman": ("sky", "hand", "hands", "sunset", "thomas", "engine", "tank", "turns",
              "circle", "silhouette", "star", "shadow", "nebraska", "police", "station",
              "town", "city", "county"),
    "kakek": ("visit to the", "rp-p-", "rp-f-"),
    "keluarga": ("portrait", "painting", "jean-baptiste", "debret", "rio"),
    "lapar": ("jack", "burgers", "smithfield", "eyes", "1918", "1922", "film", "hearts"),
    "anak perempuan": ("unknown date", "courtyard"),
    "pria": ("study", "yale", "drawing"),
    "menikah": ("balinese", "ceremonial", "p44"),
    "roti": ("navy", "uss", "carrier", "culinary"),
    "ayam": ("nypl", "two hens"),
    "garam": ("sign", "brazil", "warning"),
    "rumah": ("street", "poland", "graniczna"),
    "toko": ("empty", "willow bend"),
    "hotel": ("bus", "shuttle", "macau", "window"),
    "pesawat": ("control panel", "cockpit", "interior"),
    "lihat": ("shrimp", "shrimps", "view"),
}

NO_IMAGE_WORDS = {
    "satu", "dua", "tiga", "empat", "lima", "enam", "tujuh", "delapan", "sembilan",
    "sepuluh", "nol",
}

# Tokens that MUST appear (word-boundary) in the file title for the word to be
# accepted. Stops substring hits such as "car" -> "Cartwheel galaxy".
MUST = {
    "pagi": ("sunrise", "morning", "dawn"),
    "siang": ("noon", "midday"),
    "teman": ("friend", "friends", "friendship"),
    "ayah": ("father", "dad"),
    "ibu": ("mother", "mom"),
    "kakek": ("grandfather", "grandpa"),
    "nenek": ("grandmother", "grandma"),
    "anak perempuan": ("girl",),
    "laki-laki": ("man", "men"),
    "perempuan": ("woman", "women"),
    "pria": ("man", "men"),
    "wanita": ("woman", "women"),
    "keluarga": ("family", "families"),
    "menikah": ("wedding", "bride", "groom", "marriage"),
    "tamu": ("guest", "guests", "visitor"),
    "guru": ("teacher", "teaching"),
    "desa": ("village",),
    "nasi": ("rice", "nasi"),
    "air": ("water",),
    "susu": ("milk",),
    "roti": ("bread",),
    "ayam": ("chicken", "rooster", "hen", "poultry"),
    "pisang": ("banana",),
    "semangka": ("watermelon",),
    "mi": ("noodle", "noodles", "mie", "pasta", "spaghetti"),
    "garam": ("salt",),
    "lapar": ("hungry", "hunger", "eating", "eat", "food", "meal"),
    "uang": ("money", "banknote", "cash", "currency"),
    "gelas": ("glass", "tumbler"),
    "rumah": ("house", "home", "cottage"),
    "toko": ("shop", "store"),
    "pasar": ("market", "bazaar"),
    "hotel": ("hotel",),
    "mobil": ("car", "automobile"),
    "bus": ("bus", "coach"),
    "pesawat": ("airplane", "aircraft", "plane", "boeing", "airbus"),
    "kapal": ("ship", "boat", "vessel"),
    "keluar": ("exit",),
    "lihat": ("eye", "eyes"),
    "beli": ("shopping", "shop", "buy", "purchase", "supermarket"),
    "mengajar": ("teaching", "teacher", "classroom"),
    "cuci": ("washing", "wash", "laundry", "dishes"),
    "senyum": ("smile", "smiling"),
    "bintang": ("star", "stars", "starry"),
    "ikan": ("fish",),
    "piring": ("plate", "dish"),
}

COLOR_SWATCH = {
    "merah": (211, 47, 47), "putih": (250, 250, 250), "hitam": (33, 33, 33),
    "biru": (25, 118, 210), "hijau": (56, 142, 60), "kuning": (251, 192, 45),
    "cokelat": (121, 85, 72), "abu-abu": (158, 158, 158), "ungu": (123, 31, 162),
    "oranye": (245, 124, 0),
}

KEYWORDS = {
    "pagi": "sunrise over mountains morning", "siang": "noon midday sun sky",
    "sore": "sunset afternoon",
    "malam": "night city skyline", "bertemu": "handshake greeting",
    "selamat ulang tahun": "birthday cake", "orang": "crowd of people street",
    "teman": "friends girls together", "hari": "wall calendar", "jam": "clock",
    "cuaca": "clouds sky weather", "hujan": "rain falling", "panas": "desert sand dunes",
    "dingin": "ice snow cold", "angin": "wind blowing trees", "cerah": "clear blue sky sunny",
    "mendung": "overcast cloudy sky", "petir": "lightning storm", "matahari": "sun sky",
    "bintang": "starry night sky", "langit": "blue sky clouds", "bumi": "earth from space",
    "ayah": "father with son", "ibu": "mother with baby",
    "kakek": "elderly man grandfather portrait", "nenek": "grandmother with grandchild",
    "anak": "child playing", "anak laki-laki": "boy child",
    "anak perempuan": "girl child playing park outdoors", "laki-laki": "man portrait photo",
    "perempuan": "woman portrait photo",
    "pria": "man face portrait photo", "wanita": "woman face portrait",
    "keluarga": "family parents children picnic",
    "bayi": "baby infant", "menikah": "wedding couple bride groom",
    "tamu": "guests dinner table", "guru": "teacher blackboard classroom",
    "murid": "students classroom", "desa": "village houses rural",
    "kota": "city skyline", "makan": "person eating meal", "minum": "person drinking water",
    "nasi": "cooked white rice bowl", "air": "glass of water drinking", "teh": "cup of tea",
    "kopi": "cup of coffee", "susu": "glass of milk", "roti": "sliced bread loaf on table",
    "telur": "eggs in bowl", "ayam": "rooster hen farm", "ikan": "fish underwater",
    "daging": "raw meat", "sapi": "cow", "babi": "pig", "sayur": "vegetables market",
    "buah": "fruits assortment",
    "apel": "apple fruit", "pisang": "banana fruit", "jeruk": "orange fruit",
    "mangga": "mango fruit", "semangka": "sliced watermelon", "kue": "cake pastry",
    "mi": "noodle soup bowl",
    "bakso": "meatball soup", "sate": "satay skewers", "nasi goreng": "fried rice",
    "gado-gado": "gado gado", "rendang": "rendang", "sambal": "chili sauce",
    "kecap": "soy sauce", "garam": "salt shaker table", "gula": "sugar",
    "merica": "black pepper", "pedas": "chili peppers",
    "lapar": "person eating food plate", "haus": "person drinking",
    "sarapan": "breakfast table", "bayar": "paying cash money", "harga": "price tag",
    "uang": "money banknotes cash", "piring": "plate dish food",
    "gelas": "drinking glass tumbler",
    "rumah": "house exterior garden", "sekolah": "school building",
    "kantor": "office building",
    "toko": "shop interior shelves goods", "pasar": "market stalls vendors",
    "rumah sakit": "hospital building",
    "bank": "bank building", "hotel": "hotel building exterior",
    "restoran": "restaurant interior",
    "masjid": "mosque", "gereja": "church", "stasiun": "train station",
    "terminal": "bus terminal", "bandara": "airport terminal", "pelabuhan": "harbor port",
    "jalan": "road street", "jalan raya": "highway", "gang": "narrow alley",
    "jembatan": "bridge", "mobil": "car automobile parked", "motor": "motorcycle",
    "bus": "bus coach vehicle",
    "kereta": "train", "pesawat": "airplane parked runway", "kapal": "ship boat vessel sea",
    "sepeda": "bicycle",
    "taksi": "taxi cab", "ojek": "motorbike taxi", "becak": "rickshaw tricycle",
    "jalan kaki": "people walking street", "masuk": "door entrance", "keluar": "exit door sign",
    "duduk": "person sitting chair", "berdiri": "person standing",
    "tidur": "person sleeping bed", "bangun": "waking up morning bed",
    "mandi": "shower bathing", "lihat": "human eye closeup", "dengar": "ear listening",
    "baca": "person reading book", "tulis": "writing pen paper",
    "beli": "shopping cart supermarket",
    "tunggu": "people waiting queue", "kerja": "office worker desk",
    "belajar": "student studying desk", "mengajar": "teacher teaching classroom",
    "main": "children playing", "masak": "cooking pot stove", "cuci": "washing dishes sink",
    "pakai": "person wearing clothes", "tertawa": "laughing people",
    "menangis": "crying baby", "senyum": "smiling woman portrait", "lari": "runner running",
    "sakit": "sick person bed",
}


def api(params, tries=4):
    url = API + "?" + urllib.parse.urlencode(params)
    delay = 3
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=45) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if i == tries - 1:
                raise
            time.sleep(delay)
            delay *= 2
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(delay)
            delay *= 2


def license_rank(short):
    s = (short or "").lower()
    if any(b in s for b in BLOCK):
        return None
    if "cc0" in s or "public domain" in s or s.startswith("pd"):
        return 0
    if re.search(r"cc by \d", s):
        return 1
    return None


def strip_html(s):
    return re.sub(r"<[^>]+>", "", s or "").strip()


def tokens_of(keyword):
    return [t for t in re.findall(r"[a-z]+", keyword.lower()) if len(t) > 2]


def in_title(token, title_low):
    t = token.lower()
    if len(t) < 3:
        return False
    return re.search(r"\b" + re.escape(t) + r"s?\b", title_low) is not None


def search(keyword, word="", limit=60, lic=""):
    filt = f"haslicense:{lic} " if lic else ""
    d = api({
        "action": "query", "format": "json", "formatversion": "2",
        "generator": "search",
        "gsrsearch": f"filemime:image/jpeg {filt}{keyword}",
        "gsrnamespace": "6", "gsrlimit": str(limit),
        "prop": "imageinfo|categories",
        "iiprop": "url|extmetadata|size|mime",
        "iiurlwidth": "320",
        "cllimit": "max",
    })
    pages = (d.get("query") or {}).get("pages") or []
    ktok = tokens_of(keyword)
    syn = [t for s in SYNONYMS.get(word, []) for t in re.findall(r"[a-z]+", s.lower())]
    accepted = ktok + syn
    ban = WORD_BAN.get(word, ())
    out = []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        rank = license_rank((meta.get("LicenseShortName") or {}).get("value", ""))
        if rank is None:
            continue
        title = p.get("title", "")
        low = title.lower()
        if any(b in low for b in BAD_TITLE):
            continue
        if any(re.search(r"\b" + re.escape(b) + r"\b", low) for b in ban):
            continue
        cats = [c.get("title", "") for c in (p.get("categories") or [])]
        if any(BAD_CAT.search(c) for c in cats):
            continue
        if ii.get("mime") != "image/jpeg":
            continue
        w, h = ii.get("width", 0), ii.get("height", 0)
        if w < 400 or h < 400:
            continue
        score = sum(1 for t in accepted if in_title(t, low))
        if score < 1:
            continue
        must = MUST.get(word)
        if must and not any(in_title(t, low) for t in must):
            continue
        if any(re.search(r"photograph", c, re.I) for c in cats):
            score += 1
        out.append({
            "title": title, "rank": rank, "score": score,
            "order": p.get("index", 99), "thumb": ii.get("thumburl"),
            "page": ii.get("descriptionurl"),
            "author": strip_html((meta.get("Artist") or {}).get("value", "")),
            "license": (meta.get("LicenseShortName") or {}).get("value", ""),
            "licenseurl": (meta.get("LicenseUrl") or {}).get("value", ""),
        })
    out.sort(key=lambda x: (-x["score"], x["rank"], x["order"]))
    top = [c for c in out if c["score"] >= 2]
    return top or out


def search_all(keyword, word):
    """Commons ranks CC BY-SA files highest, so search the free-licence pools first."""
    for lic, limit in (("unrestricted", 60), ("attribution", 60), ("", 200)):
        cands = search(keyword, word, limit=limit, lic=lic)
        if cands:
            return cands
    return []


def fetch(url, tries=4):
    delay = 3
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception:
            if i == tries - 1:
                raise
            time.sleep(delay)
            delay *= 2


def to_square_webp(data, size=256):
    img = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    img = img.crop((left, top, left + side, top + side)).resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=75, method=6)
    return buf.getvalue()


def swatch_webp(rgb, size=256):
    img = Image.new("RGB", (size, size), rgb)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, size - 1, size - 1], outline=(0, 0, 0), width=4)
    buf = io.BytesIO()
    img.save(buf, "WEBP", quality=90, method=6)
    return buf.getvalue()


def main():
    os.makedirs(WEBP, exist_ok=True)
    db = json.load(open(WORDS, encoding="utf-8"))
    targets = []
    for unit in db["units"]:
        for w in unit["words"]:
            if w["i"]:
                targets.append(w)

    manifest = {}
    if os.path.exists(MANIFEST):
        manifest = json.load(open(MANIFEST, encoding="utf-8"))

    redo_file = os.path.join(os.path.dirname(MANIFEST), "redo_ids.txt")
    if os.path.exists(redo_file):
        for tok in open(redo_file, encoding="utf-8").read().split():
            manifest.pop(tok, None)
            f = os.path.join(WEBP, f"{tok}.webp")
            if os.path.exists(f):
                os.remove(f)

    done = skipped = failed = 0
    for w in targets:
        key = str(w["id"])
        out_file = os.path.join(WEBP, f"{w['id']}.webp")
        word = w["w"]

        if word in NO_IMAGE_WORDS:
            if os.path.exists(out_file):
                os.remove(out_file)
            manifest.pop(key, None)
            skipped += 1
            continue

        if word in COLOR_SWATCH:
            with open(out_file, "wb") as f:
                f.write(swatch_webp(COLOR_SWATCH[word]))
            manifest[key] = {
                "w": word, "kw": "color swatch", "title": "自制色卡",
                "author": "kataid", "license": "CC0", "licenseurl": "", "page": "",
            }
            done += 1
            print(f"[SWATCH] {word}", flush=True)
            continue

        if key in manifest and os.path.exists(out_file):
            done += 1
            continue

        keyword = KEYWORDS.get(word, w["i"])
        try:
            cands = search_all(keyword, word)
            if not cands:
                alt = SYNONYMS.get(word)
                if alt:
                    cands = search_all(alt[0], word)
        except Exception as e:
            print(f"[ERR] {word} search failed: {type(e).__name__}", flush=True)
            failed += 1
            time.sleep(2)
            continue
        if not cands:
            print(f"[MISS] {word} ({keyword})", flush=True)
            if os.path.exists(out_file):
                os.remove(out_file)
            manifest.pop(key, None)
            skipped += 1
            continue
        best = cands[0]
        try:
            data = fetch(best["thumb"])
            webp = to_square_webp(data)
        except Exception as e:
            print(f"[ERR] {word} download failed: {type(e).__name__}", flush=True)
            failed += 1
            continue
        with open(out_file, "wb") as f:
            f.write(webp)
        manifest[key] = {
            "w": word, "kw": keyword, "title": best["title"],
            "author": best["author"], "license": best["license"],
            "licenseurl": best["licenseurl"], "page": best["page"],
        }
        done += 1
        print(f"[OK] {word:<18} {best['license']:<14} {best['title'][:55]}", flush=True)
        json.dump(manifest, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        time.sleep(0.5)

    json.dump(manifest, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    files = [f for f in os.listdir(WEBP) if f.endswith(".webp")]
    total_bytes = sum(os.path.getsize(os.path.join(WEBP, f)) for f in files)
    print(f"\n完成: {done}  未找到: {skipped}  失败: {failed}  目标: {len(targets)}")
    print(f"webp 文件数: {len(files)}  总体积: {total_bytes/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
