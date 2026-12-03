"""
İki tespit motoru için ortak arayüz:

- RoboflowDedektor: Roboflow'a yüklenen modeli Roboflow Inference ile çalıştırır.
  İlk çalıştırmada model indirilir (internet + API anahtarı gerekir), sonra
  bilgisayarda yerel olarak çalışır.
- YerelDedektor: Colab'dan indirilen best.pt dosyasını ultralytics ile çalıştırır.
  İnternet gerekmez; yedek olarak kullanılır.

Her ikisi de tespit() ile aynı formatta liste döndürür:
    [Tespit(sinif="like", guven=0.91, x1=..., y1=..., x2=..., y2=...), ...]
"""
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Tespit:
    sinif: str
    guven: float
    x1: int
    y1: int
    x2: int
    y2: int


class RoboflowDedektor:
    ad = "Roboflow Inference"

    def __init__(self, model_id: str, guven_esigi: float):
        api_key = os.environ.get("ROBOFLOW_API_KEY")
        if not api_key:
            raise RuntimeError(
                "ROBOFLOW_API_KEY ortam değişkeni tanımlı değil.\n"
                "Windows'ta bir kere şunu çalıştırıp terminali yeniden açın:\n"
                '    setx ROBOFLOW_API_KEY "anahtariniz"'
            )
        try:
            from inference import get_model
        except ImportError as e:
            raise RuntimeError("'inference' paketi kurulu değil: pip install inference") from e
        self.model = get_model(model_id=model_id, api_key=api_key)
        self.guven_esigi = guven_esigi
        self.isimler = None  # sınıf isimleri tahminlerden gelir

    def tespit(self, kare):
        sonuc = self.model.infer(kare, confidence=self.guven_esigi)[0]
        tespitler = []
        for p in sonuc.predictions:
            # Roboflow kutuları merkez (x, y) + genişlik/yükseklik olarak verir
            x1, y1 = p.x - p.width / 2, p.y - p.height / 2
            x2, y2 = p.x + p.width / 2, p.y + p.height / 2
            tespitler.append(Tespit(p.class_name, float(p.confidence),
                                    int(x1), int(y1), int(x2), int(y2)))
        return tespitler


class YerelDedektor:
    ad = "Yerel model (best.pt)"

    def __init__(self, model_yolu: Path, guven_esigi: float):
        if not model_yolu.exists():
            raise RuntimeError(f"Model dosyası bulunamadı: {model_yolu}")
        from ultralytics import YOLO
        self.model = YOLO(str(model_yolu))
        self.guven_esigi = guven_esigi
        self.isimler = list(self.model.names.values())

    def tespit(self, kare):
        sonuc = self.model(kare, conf=self.guven_esigi, verbose=False)[0]
        tespitler = []
        if sonuc.boxes is None:
            return tespitler
        for kutu, guven, sinif in zip(sonuc.boxes.xyxy.tolist(),
                                      sonuc.boxes.conf.tolist(),
                                      sonuc.boxes.cls.tolist()):
            x1, y1, x2, y2 = (int(v) for v in kutu)
            tespitler.append(Tespit(self.model.names[int(sinif)], float(guven), x1, y1, x2, y2))
        return tespitler


def dedektor_olustur(ayar: dict, proje: Path, esik: float = None):
    """config.yaml'daki 'motor' ayarına göre dedektörü kurar.
    Roboflow seçiliyse ama kurulamazsa (internet, anahtar vb.) yerel modele düşer.
    esik: modelin döndüreceği en düşük güven (aktif öğrenme için komut eşiğinden düşük olabilir)."""
    motor = ayar.get("motor", "roboflow")
    esik = float(ayar["guven_esigi"] if esik is None else esik)
    yerel_yol = proje / ayar["model"]

    if motor == "roboflow":
        try:
            return RoboflowDedektor(ayar["roboflow_model_id"], esik)
        except Exception as hata:
            print(f"UYARI: Roboflow Inference başlatılamadı:\n  {hata}")
            if yerel_yol.exists():
                print(f"Yerel modele geçiliyor: {yerel_yol}")
                return YerelDedektor(yerel_yol, esik)
            raise SystemExit("Yerel model de yok. best.pt dosyasını models/ klasörüne koyun.")

    if motor == "yerel":
        try:
            return YerelDedektor(yerel_yol, esik)
        except RuntimeError as hata:
            raise SystemExit(f"{hata}\nColab'da eğittiğiniz best.pt dosyasını models/ klasörüne koyun.")

    raise SystemExit(f"config.yaml: bilinmeyen motor '{motor}' (roboflow veya yerel olmalı)")
