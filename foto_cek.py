"""
Kendi veri setimiz için web kamerasından fotoğraf çekme aracı.

Çalıştırma:
    python foto_cek.py --isim berna

Tuşlar:
    1-6     hareket seç (like, dislike, palm, one, two_up, fist)
    SPACE   tek fotoğraf çek
    s       seri çekim başlat/durdur (her 0.5 saniyede bir fotoğraf)
    q       çıkış

Fotoğraflar kendi_veri/<hareket>/<isim>_<hareket>_<zaman>.jpg olarak kaydedilir.
Sonra bunları Roboflow'a yükleyip etiketleyin.

İpuçları:
- Farklı ışıklarda, farklı arka planlarda ve farklı mesafelerde çekin.
- Elinizi biraz döndürün, sol ve sağ elle ayrı ayrı çekin.
- Her kişi her hareketten 50-100 fotoğraf çeksin.
"""
import argparse
import time
from pathlib import Path

import cv2

SINIFLAR = ["like", "dislike", "palm", "one", "two_up", "fist"]
PROJE = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--isim", default="kisi", help="Çeken kişinin adı (dosya adına eklenir)")
    ap.add_argument("--kamera", type=int, default=0)
    ap.add_argument("--aralik", type=float, default=0.5, help="Seri çekimde saniye")
    ap.add_argument("--klasor", default="kendi_veri", help="Kayıt klasörü (ör. yeni tur için kendi_veri_v2)")
    args = ap.parse_args()

    cikti = PROJE / args.klasor
    for s in SINIFLAR:
        (cikti / s).mkdir(parents=True, exist_ok=True)

    kamera = cv2.VideoCapture(args.kamera, cv2.CAP_DSHOW)
    if not kamera.isOpened():
        kamera = cv2.VideoCapture(args.kamera)
    if not kamera.isOpened():
        raise SystemExit("Kamera açılamadı.")

    secili, seri, son_cekim = 0, False, 0.0

    def kaydet(kare):
        sinif = SINIFLAR[secili]
        yol = cikti / sinif / f"{args.isim}_{sinif}_{int(time.time() * 1000)}.jpg"
        cv2.imwrite(str(yol), kare)  # ham (aynalanmamış) kare kaydedilir

    while True:
        ok, kare = kamera.read()
        if not ok:
            break
        simdi = time.time()
        if seri and simdi - son_cekim >= args.aralik:
            kaydet(kare)
            son_cekim = simdi

        goruntu = cv2.flip(kare, 1)
        sinif = SINIFLAR[secili]
        sayi = len(list((cikti / sinif).glob("*.jpg")))
        cv2.rectangle(goruntu, (0, 0), (goruntu.shape[1], 60), (30, 30, 30), -1)
        cv2.putText(goruntu, f"Hareket [{secili + 1}]: {sinif}   Kayitli: {sayi}", (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        cv2.putText(goruntu, "1-6 sec | SPACE cek | s seri | q cikis", (10, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
        if seri:
            cv2.circle(goruntu, (goruntu.shape[1] - 25, 30), 12, (0, 0, 255), -1)
        cv2.imshow("Foto Cek", goruntu)

        tus = cv2.waitKey(1) & 0xFF
        if tus == ord("q"):
            break
        if tus == ord(" "):
            kaydet(kare)
        elif tus == ord("s"):
            seri = not seri
        elif ord("1") <= tus <= ord(str(len(SINIFLAR))):
            secili, seri = tus - ord("1"), False

    kamera.release()
    cv2.destroyAllWindows()
    print("Toplam:", {s: len(list((cikti / s).glob('*.jpg'))) for s in SINIFLAR})


if __name__ == "__main__":
    main()
