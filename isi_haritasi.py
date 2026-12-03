"""
Açıklanabilir yapay zeka: EigenCAM ısı haritası.

Modelin karar verirken görüntünün neresine "baktığını" gösterir. Gradyan gerektirmez:
ara katmanlardaki aktivasyonların birinci temel bileşeni (SVD) ısı haritası olarak kullanılır.

Canlı kullanım: el_kontrol.py çalışırken 'h' tuşu.
Rapor için toplu üretim:
    python isi_haritasi.py --girdi kendi_veri --cikti sonuclar/isi_haritalari --adet 3
"""
import argparse
from pathlib import Path

import cv2
import numpy as np

PROJE = Path(__file__).resolve().parent


class IsiHaritasi:
    # YOLO11 boyun (neck) çıkışları: P3 (1/8), P4 (1/16), P5 (1/32)
    KATMANLAR = (16, 19, 22)

    def __init__(self, model_yolu, imgsz=640):
        from ultralytics import YOLO
        self.model = YOLO(str(model_yolu))
        self.imgsz = imgsz
        self.aktivasyonlar = {}
        katmanlar = self.model.model.model
        for i in self.KATMANLAR:
            if i < len(katmanlar):
                katmanlar[i].register_forward_hook(self._kanca(i))

    def _kanca(self, i):
        def kaydet(_modul, _girdi, cikti):
            self.aktivasyonlar[i] = cikti.detach()
        return kaydet

    def _letterbox(self, h, w, stride=32):
        """ultralytics LetterBox(auto=True) ile aynı dolgu hesabı."""
        r = min(self.imgsz / h, self.imgsz / w)
        yeni_w, yeni_h = int(round(w * r)), int(round(h * r))
        dw, dh = (self.imgsz - yeni_w) % stride / 2, (self.imgsz - yeni_h) % stride / 2
        ust, sol = int(round(dh - 0.1)), int(round(dw - 0.1))
        return yeni_w, yeni_h, ust, sol

    @staticmethod
    def _eigen(akt):
        """(1, C, H, W) aktivasyon -> (H, W) birinci temel bileşen izdüşümü."""
        a = akt[0].float().cpu().numpy()
        c, hh, ww = a.shape
        x = a.reshape(c, -1).T
        x = x - x.mean(axis=0)
        _, _, vt = np.linalg.svd(x, full_matrices=False)
        return (x @ vt[0]).reshape(hh, ww)

    def uret(self, kare, conf=0.25):
        """Isı haritası (0-1, kare boyutunda) ve modelin tespit sonucunu döndürür."""
        self.aktivasyonlar.clear()
        sonuc = self.model(kare, conf=conf, imgsz=self.imgsz, verbose=False)[0]
        h, w = kare.shape[:2]
        yeni_w, yeni_h, ust, sol = self._letterbox(h, w)
        kutular = sonuc.boxes.xyxy.cpu().numpy().astype(int) if sonuc.boxes is not None else []
        toplam = np.zeros((h, w), np.float32)
        for akt in self.aktivasyonlar.values():
            p = self._eigen(akt)
            # aktivasyonu modelin girdi boyutuna büyüt, dolguyu kırp, orijinal boyuta getir
            adim = 2 ** int(round(np.log2((yeni_h + 2 * ust) / p.shape[0])))  # 8, 16 veya 32
            girdi_h, girdi_w = p.shape[0] * adim, p.shape[1] * adim
            buyuk = cv2.resize(p, (girdi_w, girdi_h), interpolation=cv2.INTER_LINEAR)
            buyuk = buyuk[ust:ust + yeni_h, sol:sol + yeni_w]
            buyuk = cv2.resize(buyuk, (w, h), interpolation=cv2.INTER_LINEAR)
            # SVD işareti belirsiz: tespit kutularının içi daha "sıcak" olacak şekilde seç
            if len(kutular):
                maske = np.zeros((h, w), bool)
                for x1, y1, x2, y2 in kutular:
                    maske[max(0, y1):y2, max(0, x1):x2] = True
                if buyuk[maske].mean() < buyuk[~maske].mean():
                    buyuk = -buyuk
            elif abs(buyuk.min()) > abs(buyuk.max()):
                buyuk = -buyuk
            buyuk = np.maximum(buyuk, 0)
            if buyuk.max() > 0:
                toplam += buyuk / buyuk.max()
        if toplam.max() > 0:
            toplam /= toplam.max()
        return toplam, sonuc

    @staticmethod
    def bindir(kare, isi, alfa=0.45):
        renkli = cv2.applyColorMap((isi * 255).astype(np.uint8), cv2.COLORMAP_JET)
        return cv2.addWeighted(kare, 1 - alfa, renkli, alfa, 0)


def main():
    ap = argparse.ArgumentParser(description="Rapor için EigenCAM ısı haritaları üret")
    ap.add_argument("--girdi", default="kendi_veri", help="Görüntü klasörü (alt klasörler dahil)")
    ap.add_argument("--cikti", default="sonuclar/isi_haritalari")
    ap.add_argument("--model", default="models/best.pt")
    ap.add_argument("--adet", type=int, default=3, help="Her alt klasörden kaç görüntü")
    args = ap.parse_args()

    girdi, cikti = PROJE / args.girdi, PROJE / args.cikti
    cikti.mkdir(parents=True, exist_ok=True)
    ih = IsiHaritasi(PROJE / args.model)
    gruplar = {}
    for p in sorted(girdi.rglob("*")):
        if p.suffix.lower() in {".jpg", ".jpeg", ".png"}:
            gruplar.setdefault(p.parent, []).append(p)
    say = 0
    for klasor, dosyalar in gruplar.items():
        secilen = dosyalar[:: max(1, len(dosyalar) // args.adet)][: args.adet]
        for p in secilen:
            kare = cv2.imread(str(p))
            isi, sonuc = ih.uret(kare)
            sol = sonuc.plot()
            sag = IsiHaritasi.bindir(kare, isi)
            cv2.imwrite(str(cikti / f"{klasor.name}_{p.stem}.jpg"), np.hstack([sol, sag]))
            say += 1
    print(f"{say} ısı haritası -> {cikti}")


if __name__ == "__main__":
    main()
