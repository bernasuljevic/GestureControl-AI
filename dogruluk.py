"""
Doğruluk yardımcıları:
  - filtrele(): sınıf bazlı güven eşiği ve en küçük kutu boyutu
  - AktifOgrenme: modelin emin olamadığı kareleri kaydeder (sonra Roboflow'a yüklenir)
"""
import time
from datetime import datetime
from pathlib import Path

import cv2


def esik(ayar: dict, sinif: str) -> float:
    return float((ayar.get("sinif_esikleri") or {}).get(sinif, ayar.get("guven_esigi", 0.6)))


def filtrele(tespitler, ayar: dict, w: int, h: int):
    """Komut için kullanılacak tespitleri seçer."""
    min_oran = float(ayar.get("min_kutu_orani", 0.0))
    sonuc = []
    for t in tespitler:
        if t.guven < esik(ayar, t.sinif):
            continue
        alan = max(0, t.x2 - t.x1) * max(0, t.y2 - t.y1) / float(w * h)
        if alan < min_oran:
            continue
        sonuc.append(t)
    return sonuc


def _kesisim_orani(a, b) -> float:
    ix = max(0, min(a.x2, b.x2) - max(a.x1, b.x1))
    iy = max(0, min(a.y2, b.y2) - max(a.y1, b.y1))
    kesisim = ix * iy
    birlesim = (a.x2 - a.x1) * (a.y2 - a.y1) + (b.x2 - b.x1) * (b.y2 - b.y1) - kesisim
    return kesisim / birlesim if birlesim > 0 else 0.0


class AktifOgrenme:
    """Belirsiz kareleri aktif_ogrenme/<tarih>/ klasörüne kaydeder.

    Belirsiz sayılan durumlar:
      - en güvenli tespit alt_esik ile komut eşiği arasında (model kararsız)
      - aynı ele iki farklı sınıf söyleniyor (sınıflar karışıyor)
    'manuel' kayıt: kullanıcı 's' tuşuna basınca (ör. model yanlış yaptığında).
    """

    def __init__(self, ayar: dict, proje: Path):
        a = ayar.get("aktif_ogrenme", {}) or {}
        self.acik = bool(a.get("acik", True))
        self.alt_esik = float(a.get("alt_esik", 0.35))
        self.aralik = float(a.get("aralik_saniye", 1.5))
        self.en_fazla = int(a.get("en_fazla", 300))
        self.ayar = ayar
        self.klasor = proje / "aktif_ogrenme" / datetime.now().strftime("%Y-%m-%d")
        self.sayac = 0
        self.son_kayit = -1e9

    def neden(self, tespitler):
        """Kare belirsizse nedenini döndürür, değilse None."""
        adaylar = [t for t in tespitler if t.guven >= self.alt_esik]
        if not adaylar:
            return None
        en_iyi = max(adaylar, key=lambda t: t.guven)
        if en_iyi.guven < esik(self.ayar, en_iyi.sinif):
            return f"dusuk-{en_iyi.sinif}-{int(en_iyi.guven * 100)}"
        for t in adaylar:
            if t is not en_iyi and t.sinif != en_iyi.sinif and _kesisim_orani(t, en_iyi) > 0.5:
                return f"karisik-{en_iyi.sinif}-{t.sinif}"
        return None

    def kontrol_et(self, kare, tespitler, simdi=None):
        """Gerekirse kareyi kaydeder; kaydedilen dosya yolunu döndürür."""
        if not self.acik or self.sayac >= self.en_fazla:
            return None
        simdi = time.time() if simdi is None else simdi
        if simdi - self.son_kayit < self.aralik:
            return None
        neden = self.neden(tespitler)
        if not neden:
            return None
        return self.kaydet(kare, neden, simdi)

    def kaydet(self, kare, neden="manuel", simdi=None):
        simdi = time.time() if simdi is None else simdi
        self.klasor.mkdir(parents=True, exist_ok=True)
        yol = self.klasor / f"{int(simdi * 1000)}_{neden}.jpg"
        cv2.imwrite(str(yol), kare)  # ham (aynalanmamış) kare
        self.sayac += 1
        self.son_kayit = simdi
        return yol
