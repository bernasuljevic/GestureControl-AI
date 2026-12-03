"""
El Hareketiyle Bilgisayar Kontrolü

Web kamerasından gelen görüntüde el hareketini tespit eder ve config.yaml'daki
eşlemeye göre klavye komutu gönderir. Tespit motoru config.yaml'dan seçilir:
  motor: roboflow  -> Roboflow'a yüklenen model, Roboflow Inference ile
  motor: yerel     -> models/best.pt, ultralytics ile (internet gerekmez)

Çalıştırma:
    python el_kontrol.py              # normal mod
    python el_kontrol.py --kuru       # tuşlara basmaz, sadece ekrana yazar (test için)
    python el_kontrol.py --motor yerel   # internet yoksa best.pt ile çalıştır

Pencere açıkken tuşlar:
    q  çıkış
    p  kontrolü duraklat / devam ettir
"""
import argparse
import time
from collections import deque
from pathlib import Path

import cv2
import yaml

from dedektor import dedektor_olustur

PROJE = Path(__file__).resolve().parent


def ayarlari_oku(yol: Path) -> dict:
    with open(yol, encoding="utf-8") as f:
        return yaml.safe_load(f)


class Kontrolcu:
    """Tespit edilen hareketi sabitlik ve bekleme kontrolünden geçirip komuta çevirir."""

    def __init__(self, aksiyonlar: dict, sabit_kare: int, bekleme: float, kuru: bool):
        self.aksiyonlar = aksiyonlar
        self.son_kareler = deque(maxlen=sabit_kare)
        self.bekleme = bekleme
        self.kuru = kuru
        self.son_aksiyon_zamani = 0.0
        self.son_mesaj = ""
        if not kuru:
            import pyautogui  # yalnızca gerçek modda yükle
            pyautogui.FAILSAFE = True  # fareyi ekranın sol üst köşesine götürmek acil durdurur
            self.pyautogui = pyautogui

    def ilerleme(self, sinif) -> float:
        """Mevcut hareketin komuta ne kadar yaklaştığı (0-1)."""
        if sinif is None or sinif not in self.aksiyonlar:
            return 0.0
        return self.son_kareler.count(sinif) / self.son_kareler.maxlen

    def guncelle(self, sinif, simdi=None):
        """Her karede çağrılır. Komut çalıştırılırsa sınıf adını döndürür."""
        simdi = time.time() if simdi is None else simdi
        self.son_kareler.append(sinif)
        if sinif not in self.aksiyonlar:
            return None
        sabit = self.son_kareler.count(sinif) == self.son_kareler.maxlen
        if not sabit or simdi - self.son_aksiyon_zamani < self.bekleme:
            return None
        self.calistir(sinif)
        self.son_aksiyon_zamani = simdi
        self.son_kareler.clear()
        return sinif

    def calistir(self, sinif):
        aksiyon = self.aksiyonlar[sinif]
        aciklama = aksiyon.get("aciklama", sinif)
        self.son_mesaj = f"{sinif} -> {aciklama}"
        print(("[KURU] " if self.kuru else "") + self.son_mesaj)
        if self.kuru:
            return
        if "tus" in aksiyon:
            self.pyautogui.press(aksiyon["tus"])
        elif "kisayol" in aksiyon:
            self.pyautogui.hotkey(*aksiyon["kisayol"])
        elif aksiyon.get("ozel") == "ekran_goruntusu":
            klasor = PROJE / "ekran_goruntuleri"
            klasor.mkdir(exist_ok=True)
            self.pyautogui.screenshot(str(klasor / f"ekran_{int(time.time())}.png"))


def en_guvenli_tespit(tespitler):
    """Karedeki en yüksek güvenli tespiti (sınıf, güven) olarak döndürür."""
    if not tespitler:
        return None, 0.0
    en_iyi = max(tespitler, key=lambda t: t.guven)
    return en_iyi.sinif, en_iyi.guven


def kutulari_ciz(goruntu, tespitler):
    for t in tespitler:
        cv2.rectangle(goruntu, (t.x1, t.y1), (t.x2, t.y2), (0, 220, 0), 2)
        cv2.putText(goruntu, f"{t.sinif} {t.guven:.2f}", (t.x1, max(20, t.y1 - 8)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 220, 0), 2)
    return goruntu


def arayuz_ciz(goruntu, sinif, guven, ilerleme, kontrolcu, duraklatildi, fps, motor_adi):
    h, w = goruntu.shape[:2]
    cv2.rectangle(goruntu, (0, 0), (w, 70), (30, 30, 30), -1)
    durum = "DURAKLATILDI (p)" if duraklatildi else ("KURU MOD" if kontrolcu.kuru else "AKTIF")
    renk = (0, 165, 255) if duraklatildi or kontrolcu.kuru else (0, 200, 0)
    cv2.putText(goruntu, f"Hareket: {sinif or '-'} ({guven:.2f})", (10, 25),
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
    cv2.putText(goruntu, f"{durum}   FPS: {fps:.0f}   {motor_adi}", (10, 55),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, renk, 2)
    # sabitlik çubuğu: dolunca komut çalışır
    cv2.rectangle(goruntu, (w - 210, 15), (w - 10, 35), (100, 100, 100), 1)
    cv2.rectangle(goruntu, (w - 210, 15), (w - 210 + int(200 * ilerleme), 35), (0, 200, 0), -1)
    if kontrolcu.son_mesaj:
        cv2.putText(goruntu, f"Son komut: {kontrolcu.son_mesaj}", (10, h - 15),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
    return goruntu


def main():
    ap = argparse.ArgumentParser(description="El hareketiyle bilgisayar kontrolü")
    ap.add_argument("--config", default=str(PROJE / "config.yaml"))
    ap.add_argument("--kuru", action="store_true", help="Tuşlara basma, sadece yazdır")
    ap.add_argument("--motor", choices=["roboflow", "yerel"], help="config.yaml'daki motoru geçersiz kılar")
    args = ap.parse_args()

    ayar = ayarlari_oku(Path(args.config))
    if args.motor:
        ayar["motor"] = args.motor
    dedektor = dedektor_olustur(ayar, PROJE)
    print(f"Tespit motoru: {dedektor.ad}")

    if dedektor.isimler:
        bilinmeyen = [s for s in ayar["aksiyonlar"] if s not in dedektor.isimler]
        if bilinmeyen:
            print(f"UYARI: config.yaml'daki şu hareketler modelde yok: {bilinmeyen}")
            print(f"Modeldeki sınıflar: {dedektor.isimler}")

    kontrolcu = Kontrolcu(ayar["aksiyonlar"], ayar["sabit_kare"], ayar["bekleme_saniye"], args.kuru)

    # Windows'ta CAP_DSHOW kamerayı çok daha hızlı açar
    kamera = cv2.VideoCapture(ayar["kamera"], cv2.CAP_DSHOW)
    if not kamera.isOpened():
        kamera = cv2.VideoCapture(ayar["kamera"])
    if not kamera.isOpened():
        raise SystemExit("Kamera açılamadı. config.yaml'daki 'kamera' değerini değiştirmeyi deneyin.")

    duraklatildi, fps, onceki = False, 0.0, time.time()
    print("Başladı. Çıkmak için q, duraklatmak için p.")
    while True:
        ok, kare = kamera.read()
        if not ok:
            break

        tespitler = dedektor.tespit(kare)
        sinif, guven = en_guvenli_tespit(tespitler)
        if not duraklatildi:
            kontrolcu.guncelle(sinif)

        goruntu = kutulari_ciz(kare.copy(), tespitler)
        if ayar.get("ayna_goruntu", True):
            goruntu = cv2.flip(goruntu, 1)  # model ham görüntüyü görür, sadece gösterim aynalanır

        simdi = time.time()
        fps = 0.9 * fps + 0.1 * (1.0 / max(simdi - onceki, 1e-6))
        onceki = simdi
        arayuz_ciz(goruntu, sinif, guven, kontrolcu.ilerleme(sinif), kontrolcu, duraklatildi, fps, dedektor.ad)
        cv2.imshow("El ile Kontrol", goruntu)

        tus = cv2.waitKey(1) & 0xFF
        if tus == ord("q"):
            break
        if tus == ord("p"):
            duraklatildi = not duraklatildi
            kontrolcu.son_kareler.clear()

    kamera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
