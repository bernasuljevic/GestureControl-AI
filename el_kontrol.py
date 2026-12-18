"""
El Hareketiyle Bilgisayar Kontrolü - canlı demo

Web kamerasındaki el hareketini tespit eder ve config.yaml'daki moda göre bilgisayarı kontrol eder.

Çalıştırma:
    python el_kontrol.py                 # normal mod
    python el_kontrol.py --kuru          # hiçbir şeye basmaz, sadece ekrana yazar (test için)
    python el_kontrol.py --motor yerel   # internet yoksa best.pt ile
    python el_kontrol.py --mod medya     # belirli bir modla başla
    python el_kontrol.py --mod sunum --balon   # sunum: köşede küçük canlı kamera balonu

Pencere açıkken tuşlar:
    m  sonraki mod          p  duraklat / devam
    s  kareyi aktif öğrenme için kaydet (model yanlış yaptığında)
    h  ısı haritasını aç / kapa (modelin nereye baktığı)
    q  çıkış
"""
import argparse
import dataclasses
import time
from pathlib import Path

import cv2
import yaml

from arayuz import Arayuz
from dedektor import dedektor_olustur
from dogruluk import AktifOgrenme, filtrele
from kontrol import Eylemci, Kontrolcu

PROJE = Path(__file__).resolve().parent
PENCERE = "El ile Kontrol"


def ayarlari_oku(yol: Path) -> dict:
    with open(yol, encoding="utf-8") as f:
        return yaml.safe_load(f)


def aynala(tespitler, genislik):
    """Kutuları yatay aynalanmış görüntüye göre çevirir (yazılar ters çıkmasın diye)."""
    return [dataclasses.replace(t, x1=genislik - t.x2, x2=genislik - t.x1) for t in tespitler]


def main():
    ap = argparse.ArgumentParser(description="El hareketiyle bilgisayar kontrolü")
    ap.add_argument("--config", default=str(PROJE / "config.yaml"))
    ap.add_argument("--kuru", action="store_true", help="Hiçbir şeye basma, sadece yazdır")
    ap.add_argument("--motor", choices=["roboflow", "yerel"], help="config.yaml'daki motoru geçersiz kılar")
    ap.add_argument("--mod", help="Başlangıç modu (sunum, fare, medya, sistem)")
    ap.add_argument("--balon", action="store_true",
                    help="Büyük pencere yerine sunumun köşesinde küçük, hep üstte kamera balonu göster")
    args = ap.parse_args()

    ayar = ayarlari_oku(Path(args.config))
    if args.motor:
        ayar["motor"] = args.motor
    if args.mod:
        ayar["baslangic_modu"] = args.mod

    aktif = AktifOgrenme(ayar, PROJE)
    # Model, aktif öğrenme için komut eşiğinden daha düşük güvenli tespitleri de döndürsün
    alt = min(float(ayar["guven_esigi"]), aktif.alt_esik if aktif.acik else 1.0,
              *[float(v) for v in (ayar.get("sinif_esikleri") or {}).values()])
    dedektor = dedektor_olustur(ayar, PROJE, esik=alt)
    print(f"Tespit motoru: {dedektor.ad}")

    if dedektor.isimler:
        tum = set(ayar.get("genel", {}) or {})
        for m in ayar["modlar"].values():
            tum |= set((m.get("aksiyonlar") or {}))
        bilinmeyen = sorted(s for s in tum if s not in dedektor.isimler)
        if bilinmeyen:
            print(f"UYARI: config.yaml'daki şu hareketler modelde yok: {bilinmeyen}")

    eylemci = Eylemci(args.kuru, PROJE)
    kontrolcu = Kontrolcu(ayar, eylemci)
    arayuz = Arayuz()
    isi_haritasi, isi_acik = None, False

    # Windows'ta CAP_DSHOW kamerayı çok daha hızlı açar
    kamera = cv2.VideoCapture(ayar["kamera"], cv2.CAP_DSHOW)
    if not kamera.isOpened():
        kamera = cv2.VideoCapture(ayar["kamera"])
    if not kamera.isOpened():
        raise SystemExit("Kamera açılamadı. config.yaml'daki 'kamera' değerini değiştirmeyi deneyin.")
    balon = None
    if args.balon:
        from kamera_balonu import KameraBalonu
        balon = KameraBalonu()
        print("Kamera balonu açıldı: sürükle = taşı, çift tık = büyüt, sağ tık = menü. "
              "Şimdi sunumu tam ekran başlatın (F5).")
    else:
        cv2.namedWindow(PENCERE, cv2.WINDOW_NORMAL | cv2.WINDOW_KEEPRATIO)

    fps, onceki, aktif_son = 0.0, time.time(), -1e9
    ayna = bool(ayar.get("ayna_goruntu", True))
    print("Başladı. Tuşlar: m mod, p duraklat, s kaydet, h ısı haritası, q çıkış.")
    while True:
        ok, kare = kamera.read()
        if not ok:
            break
        h, w = kare.shape[:2]
        simdi = time.time()

        ham = dedektor.tespit(kare)
        gecerli = filtrele(ham, ayar, w, h)
        en_iyi = max(gecerli, key=lambda t: t.guven) if gecerli else None
        kontrolcu.guncelle(en_iyi, (w, h), simdi)
        if aktif.kontrol_et(kare, ham, simdi):
            aktif_son = simdi

        # Ekrana çizim: model ham görüntüyü görür, gösterim aynalanır
        gosterim = kare.copy()
        if isi_acik and isi_haritasi is not None:
            isi, _ = isi_haritasi.uret(kare)
            gosterim = isi_haritasi.bindir(gosterim, isi)
        if ayna:
            gosterim = cv2.flip(gosterim, 1)
            cizilecek = aynala(gecerli, w)
        else:
            cizilecek = list(gecerli)
        fps = 0.9 * fps + 0.1 * (1.0 / max(simdi - onceki, 1e-6))
        onceki = simdi
        if balon is not None:
            en_iyi_ayna = cizilecek[gecerli.index(en_iyi)] if en_iyi else None
            balon.goster(gosterim, cizilecek, en_iyi_ayna, kontrolcu, {"isi_acik": isi_acik, "fps": fps})
            tus = balon.tus()
        else:
            tus = _pencere_ciz(arayuz, ayar, gosterim, cizilecek, gecerli, en_iyi, kontrolcu, args,
                               dedektor, aktif, aktif_son, isi_acik, ayna, fps, h, w)
        if tus == ord("q"):
            break
        elif tus == ord("p"):
            kontrolcu.duraklat_degistir()
        elif tus == ord("m"):
            kontrolcu.mod_degistir()
        elif tus == ord("s"):
            aktif.kaydet(kare, "manuel")
            aktif_son = time.time()
            print(f"Kare kaydedildi ({aktif.sayac})")
        elif tus == ord("h"):
            if isi_haritasi is None:
                model_yolu = PROJE / ayar["model"]
                if not model_yolu.exists():
                    print("Isı haritası için models/best.pt gerekli.")
                    continue
                print("Isı haritası yükleniyor...")
                from isi_haritasi import IsiHaritasi
                isi_haritasi = IsiHaritasi(model_yolu)
            isi_acik = not isi_acik

    kamera.release()
    if balon is not None:
        balon.kapat()
    else:
        cv2.destroyAllWindows()


_boyutlandi = False


def _pencere_ciz(arayuz, ayar, gosterim, cizilecek, gecerli, en_iyi, kontrolcu, args, dedektor, aktif, aktif_son,
                 isi_acik, ayna, fps, h, w):
    """Büyük pencere (normal mod): arayüzü çizer, gösterir ve basılan tuşu döndürür."""
    global _boyutlandi
    # Projeksiyonda okunsun diye arayüzü büyüt
    hedef_y = int(ayar.get("arayuz_yukseklik", 720))
    if hedef_y and hedef_y != h:
        o = hedef_y / h
        gosterim = cv2.resize(gosterim, (int(w * o), hedef_y))
        cizilecek = [dataclasses.replace(t, x1=int(t.x1 * o), y1=int(t.y1 * o), x2=int(t.x2 * o), y2=int(t.y2 * o))
                     for t in cizilecek]
    en_iyi_ciz = cizilecek[gecerli.index(en_iyi)] if en_iyi else None
    fare_var = any(a.get("fare") == "hareket"
                   for a in (kontrolcu.mod_ayar.get("aksiyonlar") or {}).values())
    tuval = arayuz.ciz(gosterim, cizilecek, kontrolcu, {
        "fps": fps, "motor": dedektor.ad, "kuru": args.kuru, "ayna": ayna,
        "aktif_sayac": aktif.sayac, "aktif_son": aktif_son, "isi_acik": isi_acik,
        "fare_var": fare_var, "en_iyi": en_iyi_ciz,
    })
    cv2.imshow(PENCERE, tuval)
    if not _boyutlandi:  # ilk karede pencereyi tam boyuta getir (yazılar okunsun)
        cv2.resizeWindow(PENCERE, tuval.shape[1], tuval.shape[0])
        _boyutlandi = True
    return cv2.waitKey(1) & 0xFF


if __name__ == "__main__":
    main()
