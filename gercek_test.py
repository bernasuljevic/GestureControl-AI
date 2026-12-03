"""
Gerçek dünya testi: modeli farklı kişi, ışık ve mesafe koşullarında ölçer.

Etiketleme gerekmez: program hangi hareketi yapmanızı söyler, siz yaparsınız,
program her karede modelin ne dediğini kaydeder. "yok" adımında elinizi indirin;
bu adım yanlış alarm oranını ölçer.

Örnek (her koşul için bir kez çalıştırın):
    python gercek_test.py --kisi berna --isik aydinlik --mesafe 1m
    python gercek_test.py --kisi berna --isik los --mesafe 2m
    python gercek_test.py --kisi ahmet --isik aydinlik --mesafe 1m --arkaplan sinif

Sonuçlar sonuclar/gercek_test/olcumler.csv dosyasına eklenir.
Tablolar ve grafikler için: python analiz.py
"""
import argparse
import csv
import time
from datetime import datetime
from pathlib import Path

import cv2
import numpy as np
import yaml

from arayuz import HAREKET_ADLARI, font, bgr2rgb
from dedektor import dedektor_olustur
from dogruluk import filtrele

PROJE = Path(__file__).resolve().parent
CIKTI = PROJE / "sonuclar" / "gercek_test"
SUTUNLAR = ["oturum", "kisi", "isik", "mesafe", "arkaplan", "motor", "beklenen", "tahmin", "guven", "kare", "zaman"]


def yazi_bas(img, satirlar):
    """[(x, y, metin, boyut, renk_bgr, kalin)] -> PIL ile Türkçe yazı."""
    from PIL import Image, ImageDraw
    pil = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
    d = ImageDraw.Draw(pil)
    for x, y, metin, boyut, renk, kalin in satirlar:
        f = font(boyut, kalin)
        x = x - d.textlength(metin, font=f) / 2  # ortala
        d.text((x, y), metin, font=f, fill=bgr2rgb(renk))
    return cv2.cvtColor(np.asarray(pil), cv2.COLOR_RGB2BGR)


def main():
    ap = argparse.ArgumentParser(description="Yönlendirmeli gerçek dünya testi")
    ap.add_argument("--kisi", required=True)
    ap.add_argument("--isik", default="aydinlik", help="aydinlik / los / dogal ...")
    ap.add_argument("--mesafe", default="1m", help="1m / 2m / 3m ...")
    ap.add_argument("--arkaplan", default="oda")
    ap.add_argument("--sure", type=float, default=4.0, help="Her hareket için kayıt süresi (sn)")
    ap.add_argument("--hazirlik", type=float, default=3.0, help="Her hareketten önce bekleme (sn)")
    ap.add_argument("--motor", choices=["roboflow", "yerel"])
    ap.add_argument("--tekrar", type=int, default=1, help="Hareket listesini kaç tur yapalım")
    args = ap.parse_args()

    ayar = yaml.safe_load(open(PROJE / "config.yaml", encoding="utf-8"))
    if args.motor:
        ayar["motor"] = args.motor
    alt = min([float(ayar["guven_esigi"])] + [float(v) for v in (ayar.get("sinif_esikleri") or {}).values()])
    dedektor = dedektor_olustur(ayar, PROJE, esik=alt)
    siniflar = dedektor.isimler or list(HAREKET_ADLARI)
    adimlar = (list(siniflar) + ["yok"]) * args.tekrar

    kamera = cv2.VideoCapture(ayar["kamera"], cv2.CAP_DSHOW)
    if not kamera.isOpened():
        kamera = cv2.VideoCapture(ayar["kamera"])
    if not kamera.isOpened():
        raise SystemExit("Kamera açılamadı.")
    cv2.namedWindow("Gercek Test", cv2.WINDOW_NORMAL)

    CIKTI.mkdir(parents=True, exist_ok=True)
    csv_yol = CIKTI / "olcumler.csv"
    yeni = not csv_yol.exists()
    oturum = datetime.now().strftime("%Y%m%d-%H%M%S")
    dosya = open(csv_yol, "a", newline="", encoding="utf-8")
    yazici = csv.writer(dosya)
    if yeni:
        yazici.writerow(SUTUNLAR)

    print(f"Oturum {oturum}: {args.kisi}, ışık={args.isik}, mesafe={args.mesafe}, motor={dedektor.ad}")
    dogru = toplam = 0
    iptal = False
    for i, beklenen in enumerate(adimlar, 1):
        ad = "Elinizi indirin (hareket yok)" if beklenen == "yok" else f"{HAREKET_ADLARI.get(beklenen, beklenen)}  ({beklenen})"
        for asama, sure in (("hazirlik", args.hazirlik), ("kayit", args.sure)):
            bas = time.time()
            kare_no = 0
            while time.time() - bas < sure:
                ok, kare = kamera.read()
                if not ok:
                    iptal = True
                    break
                h, w = kare.shape[:2]
                gosterim = cv2.flip(kare, 1)
                kalan = sure - (time.time() - bas)
                if asama == "hazirlik":
                    cv2.rectangle(gosterim, (0, 0), (w, 120), (40, 40, 40), -1)
                    gosterim = yazi_bas(gosterim, [
                        (w / 2, 10, f"Adım {i}/{len(adimlar)} - Hazırlanın", 22, (200, 200, 200), False),
                        (w / 2, 45, ad, 32, (255, 255, 255), True),
                        (w / 2, h - 90, f"{kalan:.0f}", 64, (0, 200, 255), True),
                    ])
                else:
                    gecerli = filtrele(dedektor.tespit(kare), ayar, w, h)
                    en_iyi = max(gecerli, key=lambda t: t.guven) if gecerli else None
                    tahmin = en_iyi.sinif if en_iyi else "yok"
                    guven = round(en_iyi.guven, 3) if en_iyi else 0.0
                    yazici.writerow([oturum, args.kisi, args.isik, args.mesafe, args.arkaplan, dedektor.ad,
                                     beklenen, tahmin, guven, kare_no, round(time.time() - bas, 3)])
                    kare_no += 1
                    toplam += 1
                    dogru += int(tahmin == beklenen)
                    renk = (60, 200, 60) if tahmin == beklenen else (40, 40, 230)
                    cv2.rectangle(gosterim, (0, 0), (w, 120), renk, -1)
                    cv2.rectangle(gosterim, (0, h - 12), (int(w * (1 - kalan / sure)), h), (0, 0, 255), -1)
                    gosterim = yazi_bas(gosterim, [
                        (w / 2, 10, f"KAYIT - Adım {i}/{len(adimlar)}", 22, (255, 255, 255), False),
                        (w / 2, 45, ad, 32, (255, 255, 255), True),
                        (w / 2, h - 70, f"Model: {tahmin} {guven:.2f}", 28, (255, 255, 255), True),
                    ])
                cv2.imshow("Gercek Test", gosterim)
                if (cv2.waitKey(1) & 0xFF) in (ord("q"), 27):
                    iptal = True
                    break
            if iptal:
                break
        if iptal:
            break

    dosya.close()
    kamera.release()
    cv2.destroyAllWindows()
    if toplam:
        print(f"\nBu oturumda kare doğruluğu: %{100 * dogru / toplam:.1f} ({dogru}/{toplam})")
    print(f"Kayıt: {csv_yol}\nTablolar ve grafikler için: python analiz.py")


if __name__ == "__main__":
    main()
