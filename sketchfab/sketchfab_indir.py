#!/usr/bin/env python3
"""Car for Sale Simulator araclarinin gercek isimlerini Sketchfab'ta arar,
indirilebilir olan en uygun modeli indirir. Token: SKETCHFAB_TOKEN ortam degiskeni.
Cikti: out/<oyun_adi>/ (model + INFO.json) ve out/RAPOR.md (kaynak/lisans/yazar)."""
import os, re, sys, json, time, zipfile, urllib.request, urllib.parse, urllib.error

TOKEN = os.environ.get("SKETCHFAB_TOKEN", "").strip()
LIMIT = int(os.environ.get("LIMIT", "0") or 0)
ONLY = os.environ.get("ONLY", "").strip().lower()
OUT = "out"
MAX_MB = 150

# oyundaki taklit ad -> gercek arac adi
CARS = [
("Aodi A88","Audi A8"),("Aodi B3","Audi A3"),("Aodi B3 Sport","Audi A3 Sportback"),
("Aodi Kabri","Audi A5 Cabriolet"),("Aodi Q2","Audi Q2"),("Aodi RS6","Audi RS6 Avant"),
("BMM E30","BMW E30 M3"),("BMM N2","BMW M2"),("BMM N3 GT","BMW M3 GTR"),("BMM T5","BMW X5"),
("BMM Z4","BMW Z4"),("Buck GNU","Buick Grand National GNX"),("Burgati Chorin","Bugatti Chiron"),
("Caliddac BTS-V","Cadillac CTS-V"),("Caliddac CT","Cadillac CT5"),("Caliddac DoVille","Cadillac DeVille"),
("Caliddac Escade","Cadillac Escalade"),("Chevlet Insala","Chevrolet Impala"),("Chevlet Silverade","Chevrolet Silverado"),
("Doge Challangar","Dodge Challenger"),("Doge Chargar","Dodge Charger"),("Doge Chargar 69","Dodge Charger 1969"),
("Doge Chargar 69 DT Edition","Dodge Charger 1969 General Lee"),("GMS 4x4","GMC Sierra 4x4 pickup"),
("Hunda CRX","Honda CRX"),("Hunday Taskon","Hyundai Tucson"),("Kiya Sporter","Kia Sportage"),
("Lala Nuva 4x4","Lada Niva"),("Lamrgoni Avantokar","Lamborghini Aventador"),("Lamrgoni Gollard","Lamborghini Gallardo"),
("Lamrgoni Murcela","Lamborghini Murcielago"),("Lamrgoni Usur","Lamborghini Urus"),
("Lande Ruver Defender","Land Rover Defender"),("Lande Ruver Sport","Range Rover Sport"),
("Londra Taks","London Taxi black cab"),("Lord Crown Victor","Ford Crown Victoria"),("Lord Everest","Ford Everest"),
("Lord Explorer","Ford Explorer"),("Lord Fiyesta","Ford Fiesta"),("Lord Mustarag","Ford Mustang"),
("Lord Mustarag E","Ford Mustang Mach-E"),("Lord Rapkor","Ford F-150 Raptor"),("Lord Shel Mustarag","Ford Shelby Mustang GT500"),
("Lord Taurus","Ford Taurus"),("Lord Transer","Ford Transit"),("Matzerati GrandTuris","Maserati GranTurismo"),
("Motorbike","Motorbike motorcycle"),("Mummer EV","Hummer EV"),("Mutsibisi Evol","Mitsubishi Lancer Evolution X"),
("Nercedes C201","Mercedes 190E W201"),("Nercedes E Cuope","Mercedes E-Class Coupe"),("Nercedes SRL","Mercedes SLR McLaren"),
("Nercedes Sprint","Mercedes Sprinter van"),("Nini BNC","Mini Classic"),("Nini Coper","Mini Cooper"),
("PG86 Drift","Toyota AE86 drift"),("PG86 Stock","Toyota AE86"),("Poncitak Fire Formul","Pontiac Firebird Formula"),
("Porch 911","Porsche 911"),("Porch 930","Porsche 930 Turbo"),("Renolt Kilio","Renault Clio"),
("Renolt William Kilio","Renault Clio Williams"),("Rissan 350S","Nissan 350Z"),("Rissan 350S UG Edition","Nissan 350Z"),
("Rissan GR34","Nissan Skyline GT-R R34"),("Rissan GR34 Nixmo Edition","Nissan Skyline GT-R R34 Nismo"),
("Rissan GR35","Nissan GT-R R35"),("Rissan Kaskai","Nissan Qashqai"),("Rissan Silver SR15","Nissan Silvia S15"),
("Rissan T22","Nissan Navara D22 pickup"),("S34 Race","Nissan Skyline R34 race"),("S34 Stock","Nissan Skyline R34"),
("Saburu Impres TRX ST","Subaru Impreza WRX STI"),("Tesra M3","Tesla Model 3"),("Tofask Sahin","Tofas Sahin"),
("Truck","Truck semi tractor"),("Volksgan Gofe 6","Volkswagen Golf 6"),("Volksgan Pola","Volkswagen Polo"),
("Yotaya A486","Toyota AE86"),("Yotaya Cammy","Toyota Camry"),("Yotaya Corolla","Toyota Corolla"),
("Yotaya G86","Toyota GR86"),("Yotaya GT86","Toyota GT86"),("Yotaya Hybrit","Toyota Prius"),
("Yotaya JF Cruzer","Toyota FJ Cruiser"),("Yotaya Land","Toyota Land Cruiser Prado"),("Yotaya Lander","Toyota Land Cruiser 70"),
("Yotaya Ovolan","Toyota Avalon"),("Yotaya Run4","Toyota RAV4"),("Yotaya SUV","Toyota Highlander"),
("Yotaya Supprrr","Toyota GR Supra"),("Yotaya Yaras","Toyota Yaris"),("Yotoya MK4 Supprrr","Toyota Supra MK4"),
("Yotoya MK4 Supprrr PW Edition","Toyota Supra MK4"),
]

def api(url, auth=False, retries=4):
    for i in range(retries):
        req = urllib.request.Request(url, headers={"User-Agent": "car-model-fetch/1.0"})
        if auth: req.add_header("Authorization", "Token " + TOKEN)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After", "15")); print("  429, bekleniyor", wait); time.sleep(wait + 1); continue
            if e.code in (401, 403): print("  yetki hatasi", e.code, url[:80]); return None
            if e.code == 404: return None
            time.sleep(3)
        except Exception as e:
            time.sleep(3)
    return None

def norm(s): return re.sub(r"[^a-z0-9]+", " ", s.lower()).split()

def score(query, name):
    q, n = norm(query), set(norm(name))
    if not q: return 0
    hit = sum(1 for t in q if t in n)
    return hit / len(q)

def search(query):
    u = "https://api.sketchfab.com/v3/search?" + urllib.parse.urlencode(
        {"type": "models", "q": query, "downloadable": "true", "count": 24, "sort_by": "-likeCount"})
    d = api(u)
    return (d or {}).get("results", [])

def download(uid, dest):
    d = api(f"https://api.sketchfab.com/v3/models/{uid}/download", auth=True)
    if not d: return None
    for key in ("glb", "gltf", "source"):
        if key in d and d[key].get("url"):
            if d[key].get("size", 0) > MAX_MB * 1024 * 1024: continue
            ext = {"glb": ".glb", "gltf": ".zip", "source": ".zip"}[key]
            path = dest + "_" + key + ext
            try:
                with urllib.request.urlopen(urllib.request.Request(d[key]["url"], headers={"User-Agent": "car-model-fetch/1.0"}), timeout=300) as r, open(path, "wb") as f:
                    while True:
                        b = r.read(1 << 20)
                        if not b: break
                        f.write(b)
                return path, key
            except Exception as e:
                print("  indirme hatasi", e); continue
    return None

def main():
    if not TOKEN: sys.exit("SKETCHFAB_TOKEN yok (repo Settings > Secrets).")
    os.makedirs(OUT, exist_ok=True)
    cars = CARS
    if ONLY: cars = [c for c in cars if ONLY in c[0].lower()]
    if LIMIT: cars = cars[:LIMIT]
    report, found, missed = [], 0, []
    cache = {}
    for game, real in cars:
        print(f"== {game}  ->  {real}")
        folder = os.path.join(OUT, re.sub(r"[^\w\-]+", "_", game))
        if real in cache and cache[real]:
            m, info = cache[real]
            print("  ayni model yeniden kullaniliyor:", m["name"])
        else:
            cands = search(real) + search(real + " car")
            seen, uniq = set(), []
            for c in cands:
                if c["uid"] not in seen: seen.add(c["uid"]); uniq.append(c)
            ranked = sorted(uniq, key=lambda c: (-score(real, c["name"]), -(c.get("likeCount") or 0)))
            ranked = [c for c in ranked if score(real, c["name"]) >= 0.6 and (c.get("faceCount") or 0) < 1_500_000][:5]
            m = info = None
            os.makedirs(folder, exist_ok=True)
            for c in ranked:
                res = download(c["uid"], os.path.join(folder, "model"))
                if res:
                    m, info = c, res; break
                time.sleep(1)
            cache[real] = (m, info) if m else None
        if not m:
            print("  BULUNAMADI"); missed.append(game); continue
        os.makedirs(folder, exist_ok=True)
        if real in cache and cache[real] and info and not os.path.exists(os.path.join(folder, os.path.basename(info[0]))):
            import shutil; shutil.copy(info[0], folder)
        meta = {"oyun_adi": game, "aranan": real, "model_adi": m["name"], "yazar": (m.get("user") or {}).get("displayName"),
                "lisans": (m.get("license") or {}).get("label") if isinstance(m.get("license"), dict) else m.get("license"),
                "url": m.get("viewerUrl"), "yuz_sayisi": m.get("faceCount"), "format": info[1]}
        json.dump(meta, open(os.path.join(folder, "INFO.json"), "w"), ensure_ascii=False, indent=1)
        report.append(meta); found += 1
        time.sleep(1.5)
    with open(os.path.join(OUT, "RAPOR.md"), "w") as f:
        f.write(f"# Sketchfab indirme raporu\n\nBulunan: {found} / {len(cars)}\n\n")
        for r in report:
            f.write(f"- **{r['oyun_adi']}** -> {r['model_adi']} | {r['yazar']} | {r['lisans']} | {r['url']}\n")
        f.write("\n## Bulunamayan\n" + "\n".join(f"- {x}" for x in missed) + "\n")
    print(f"\nBitti: {found}/{len(cars)} bulundu, {len(missed)} bulunamadi")

if __name__ == "__main__":
    main()
