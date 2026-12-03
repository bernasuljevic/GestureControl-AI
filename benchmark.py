"""
Hız ölçümü: Roboflow Inference ve yerel model (ultralytics) bu bilgisayarda ne kadar hızlı?

    python benchmark.py                       # kendi_veri/ görüntüleriyle
    python benchmark.py --kamera              # canlı kamerayla
    python benchmark.py --isi                 # ısı haritasının maliyetini de ölç

Sonuç: sonuclar/benchmark.csv (her çalıştırma eklenir) ve ekrana tablo.
"""
import argparse
import csv
import platform
import statistics
import time
from datetime import datetime
from pathlib import Path

import cv2
import yaml

from dedektor import RoboflowDedektor, YerelDedektor

PROJE = Path(__file__).resolve().parent


def kareleri_al(args, ayar):
    if args.kamera:
        kamera = cv2.VideoCapture(ayar["kamera"], cv2.CAP_DSHOW)
        if not kamera.isOpened():
            kamera = cv2.VideoCapture(ayar["kamera"])
        kareler = []
        while len(kareler) < args.adet:
            ok, k = kamera.read()
            if not ok:
                break
            kareler.append(k)
        kamera.release()
        return kareler
    yollar = sorted(p for p in (PROJE / args.klasor).rglob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    return [cv2.imread(str(p)) for p in yollar[: args.adet]]


def olc(ad, fonksiyon, kareler, isinma=5):
    for k in kareler[:isinma]:
        fonksiyon(k)
    sureler = []
    for k in kareler:
        t = time.perf_counter()
        fonksiyon(k)
        sureler.append((time.perf_counter() - t) * 1000)
    sureler.sort()
    ort = statistics.mean(sureler)
    return {"yontem": ad, "ortalama_ms": round(ort, 1), "medyan_ms": round(statistics.median(sureler), 1),
            "p95_ms": round(sureler[int(0.95 * (len(sureler) - 1))], 1), "fps": round(1000 / ort, 1),
            "kare": len(sureler)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--klasor", default="kendi_veri")
    ap.add_argument("--kamera", action="store_true")
    ap.add_argument("--adet", type=int, default=100)
    ap.add_argument("--isi", action="store_true")
    args = ap.parse_args()

    ayar = yaml.safe_load(open(PROJE / "config.yaml", encoding="utf-8"))
    kareler = kareleri_al(args, ayar)
    if not kareler:
        raise SystemExit("Görüntü bulunamadı.")
    esik = float(ayar["guven_esigi"])
    sonuclar = []

    model_yolu = PROJE / ayar["model"]
    if model_yolu.exists():
        d = YerelDedektor(model_yolu, esik)
        sonuclar.append(olc("Yerel (ultralytics, best.pt)", d.tespit, kareler))
    try:
        d = RoboflowDedektor(ayar["roboflow_model_id"], esik)
        sonuclar.append(olc("Roboflow Inference", d.tespit, kareler))
    except Exception as hata:
        print(f"Roboflow Inference ölçülemedi: {hata}")
    if args.isi and model_yolu.exists():
        from isi_haritasi import IsiHaritasi
        ih = IsiHaritasi(model_yolu)
        sonuclar.append(olc("Isı haritası (EigenCAM)", lambda k: ih.uret(k), kareler[:30]))

    cikti = PROJE / "sonuclar" / "benchmark.csv"
    cikti.parent.mkdir(parents=True, exist_ok=True)
    yeni = not cikti.exists()
    with open(cikti, "a", newline="", encoding="utf-8") as f:
        alanlar = ["tarih", "bilgisayar", "yontem", "ortalama_ms", "medyan_ms", "p95_ms", "fps", "kare"]
        yazici = csv.DictWriter(f, fieldnames=alanlar)
        if yeni:
            yazici.writeheader()
        for s in sonuclar:
            yazici.writerow({"tarih": datetime.now().isoformat(timespec="seconds"),
                             "bilgisayar": platform.processor() or platform.machine(), **s})

    print(f"\n{'Yöntem':<32}{'ort ms':>8}{'p95 ms':>8}{'FPS':>8}")
    for s in sonuclar:
        print(f"{s['yontem']:<32}{s['ortalama_ms']:>8}{s['p95_ms']:>8}{s['fps']:>8}")
    print(f"\nKaydedildi: {cikti}")


if __name__ == "__main__":
    main()
