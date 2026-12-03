"""
Canlı arayüz: kamera görüntüsü + sağda bilgi paneli.

  - Mod rozeti (her modun kendi rengi), durum, FPS, tespit motoru
  - Tespit kutuları, fare alanı, kaydırma izi, komut ilerleme çubuğu
  - Yan panel: modlar, bu moddaki komut listesi (aktif olan vurgulu), son olaylar, kısayollar
  - Mod değişince ekranın ortasında büyük yazı
Türkçe karakterler için PIL ile yazılır (OpenCV'nin yazı fonksiyonu ı, ş, ğ basamaz).
"""
import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

PANEL_GENISLIK = 340
KOYU = (28, 28, 32)
ACIK = (235, 235, 235)
SOLUK = (150, 150, 155)

HAREKET_ADLARI = {
    "like": "Başparmak yukarı",
    "dislike": "Başparmak aşağı",
    "palm": "Avuç",
    "one": "İşaret parmağı",
    "two_up": "İki parmak",
    "fist": "Yumruk",
}

_FONT_ADAYLARI = {
    False: ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "DejaVuSans.ttf", "arial.ttf"],
    True: ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
           "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf", "arialbd.ttf"],
}
_font_onbellek = {}


def font(boyut: int, kalin: bool = False):
    anahtar = (boyut, kalin)
    if anahtar not in _font_onbellek:
        f = None
        for yol in _FONT_ADAYLARI[kalin]:
            try:
                f = ImageFont.truetype(yol, boyut)
                break
            except OSError:
                continue
        if f is None:
            try:
                f = ImageFont.load_default(boyut)
            except TypeError:
                f = ImageFont.load_default()
        _font_onbellek[anahtar] = f
    return _font_onbellek[anahtar]


def genislik(metin, boyut, kalin=False) -> int:
    return int(font(boyut, kalin).getlength(str(metin)))


def bgr2rgb(c):
    return (int(c[2]), int(c[1]), int(c[0]))


class Arayuz:
    def __init__(self):
        self.yazilar = []  # (x, y, metin, boyut, renk_bgr, kalin, hizalama)

    # ---- yazı kuyruğu (PIL ile tek seferde çizilir) ----
    def yaz(self, x, y, metin, boyut=16, renk=ACIK, kalin=False, hiza="sol"):
        self.yazilar.append((x, y, str(metin), boyut, renk, kalin, hiza))

    def _yazilari_bas(self, tuval):
        if not self.yazilar:
            return tuval
        img = Image.fromarray(cv2.cvtColor(tuval, cv2.COLOR_BGR2RGB))
        d = ImageDraw.Draw(img)
        for x, y, metin, boyut, renk, kalin, hiza in self.yazilar:
            f = font(boyut, kalin)
            if hiza != "sol":
                gen = d.textlength(metin, font=f)
                x = x - gen / 2 if hiza == "orta" else x - gen
            d.text((x, y), metin, font=f, fill=bgr2rgb(renk))
        self.yazilar = []
        return cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2BGR)

    @staticmethod
    def _saydam_dikdortgen(img, p1, p2, renk, alfa=0.6):
        x1, y1 = max(0, p1[0]), max(0, p1[1])
        x2, y2 = min(img.shape[1], p2[0]), min(img.shape[0], p2[1])
        if x2 <= x1 or y2 <= y1:
            return
        bolge = img[y1:y2, x1:x2]
        katman = np.full_like(bolge, renk)
        img[y1:y2, x1:x2] = cv2.addWeighted(bolge, 1 - alfa, katman, alfa, 0)

    # ---- ana çizim ----
    def ciz(self, goruntu, tespitler, kontrolcu, durum: dict):
        """goruntu: ekranda gösterilecek (gerekirse aynalanmış) kare.
        tespitler: aynı koordinatlara çevrilmiş tespitler.
        durum: fps, motor, kuru, aktif_sayac, aktif_son, isi_acik, ayna, fare_var, en_iyi"""
        simdi = time.time()
        h, w = goruntu.shape[:2]
        renk = kontrolcu.mod_rengi
        en_iyi = durum.get("en_iyi")
        en_iyi_sinif = en_iyi.sinif if en_iyi else None

        # Fare alanı
        if durum.get("fare_var"):
            kx, ky = int(w * (1 - kontrolcu.fare_alan) / 2), int(h * (1 - kontrolcu.fare_alan) / 2)
            cv2.rectangle(goruntu, (kx, ky), (w - kx, h - ky), renk, 1, cv2.LINE_AA)

        # Kaydırma izi
        iz = kontrolcu.kaydirma_izi()
        if len(iz) >= 2:
            noktalar = []
            for cx, cy in iz:
                x = (1 - cx) * w if durum.get("ayna") else cx * w
                noktalar.append((int(x), int(cy * h)))
            for i in range(1, len(noktalar)):
                kalinlik = 2 + int(8 * i / len(noktalar))
                cv2.line(goruntu, noktalar[i - 1], noktalar[i], renk, kalinlik, cv2.LINE_AA)

        # Tespit kutuları
        for t in tespitler:
            secili = en_iyi is not None and t is en_iyi
            kutu_renk = renk if secili else (160, 160, 160)
            cv2.rectangle(goruntu, (t.x1, t.y1), (t.x2, t.y2), kutu_renk, 3 if secili else 1, cv2.LINE_AA)
            etiket = f"{t.sinif} {t.guven:.2f}"
            self._saydam_dikdortgen(goruntu, (t.x1, t.y1 - 26), (t.x1 + 12 + genislik(etiket, 17, True), t.y1),
                                    kutu_renk, 0.85)
            self.yaz(t.x1 + 5, t.y1 - 25, etiket, 17, (255, 255, 255), True)
            if secili:  # komut ilerleme çubuğu
                ilerleme = kontrolcu.ilerleme(t.sinif)
                cv2.rectangle(goruntu, (t.x1, t.y2 + 6), (t.x2, t.y2 + 14), (60, 60, 60), -1)
                cv2.rectangle(goruntu, (t.x1, t.y2 + 6), (t.x1 + int((t.x2 - t.x1) * ilerleme), t.y2 + 14), renk, -1)

        # Üst bant
        self._saydam_dikdortgen(goruntu, (0, 0), (w, 54), KOYU, 0.75)
        rozet = f"MOD: {kontrolcu.mod_adi}"
        rozet_gen = 24 + genislik(rozet, 22, True)
        cv2.rectangle(goruntu, (10, 9), (10 + rozet_gen, 45), renk, -1)
        self.yaz(10 + rozet_gen / 2, 13, rozet, 22, (255, 255, 255), True, "orta")
        if kontrolcu.duraklatildi:
            d_metin, d_renk = "DURAKLATILDI", (0, 165, 255)
        elif durum.get("kuru"):
            d_metin, d_renk = "KURU MOD", (0, 200, 255)
        else:
            d_metin, d_renk = "AKTİF", (80, 220, 80)
        x = 22 + rozet_gen
        self.yaz(x, 8, d_metin, 18, d_renk, True)
        self.yaz(x, 30, f"FPS {durum.get('fps', 0):.0f}  ·  {durum.get('motor', '')}", 15, SOLUK)
        if durum.get("isi_acik"):
            self.yaz(w - 12, 8, "ISI HARİTASI", 16, (0, 200, 255), True, "sag")
        if simdi - durum.get("aktif_son", -1e9) < 0.8:
            cv2.circle(goruntu, (w - 20, 38), 7, (0, 0, 255), -1)
            self.yaz(w - 32, 28, "kaydedildi", 14, (0, 0, 255), False, "sag")

        # Mod değişim animasyonu
        gecen = simdi - kontrolcu.son_mod_degisim
        if gecen < 1.3:
            alfa = 0.85 * (1 - gecen / 1.3)
            self._saydam_dikdortgen(goruntu, (0, h // 2 - 50), (w, h // 2 + 50), renk, alfa)
            self.yaz(w / 2, h // 2 - 32, f"{kontrolcu.mod_adi} MODU", 48, (255, 255, 255), True, "orta")

        # Yan panel
        panel = np.full((h, PANEL_GENISLIK, 3), KOYU, np.uint8)
        self._panel(panel, kontrolcu, en_iyi_sinif, durum, w)
        tuval = np.hstack([goruntu, panel])
        return self._yazilari_bas(tuval)

    def _panel(self, panel, kontrolcu, aktif_sinif, durum, ofset):
        ph = panel.shape[0]
        x0 = ofset + 18
        y = 14
        self.yaz(x0, y, "EL HAREKETİ KONTROL", 18, ACIK, True)
        y += 34

        # Modlar
        px = 18
        for anahtar in kontrolcu.mod_sirasi:
            m = kontrolcu.modlar[anahtar]
            ad = str(m.get("ad", anahtar)).upper()
            gen = 16 + 9 * len(ad)
            mrenk = tuple(m.get("renk", [0, 200, 0]))
            if px + gen > PANEL_GENISLIK - 10:
                px, y = 18, y + 30
            if anahtar == kontrolcu.mod:
                cv2.rectangle(panel, (px, y), (px + gen, y + 24), mrenk, -1)
                self.yaz(ofset + px + gen / 2, y + 3, ad, 14, (255, 255, 255), True, "orta")
            else:
                cv2.rectangle(panel, (px, y), (px + gen, y + 24), mrenk, 1)
                self.yaz(ofset + px + gen / 2, y + 3, ad, 14, SOLUK, False, "orta")
            px += gen + 8
        y += 36
        self.yaz(x0, y, "Başparmak yukarı tut → mod değiştir  ·  m", 13, SOLUK)
        y += 26

        # Komut tablosu
        cv2.line(panel, (18, y), (PANEL_GENISLIK - 18, y), (70, 70, 75), 1)
        y += 10
        self.yaz(x0, y, "KOMUTLAR", 14, SOLUK, True)
        y += 24
        satir = 27
        for sinif, aciklama in kontrolcu.aksiyon_listesi():
            if y > ph - 150:
                break
            temel = sinif.split()[0]
            aktif = temel == aktif_sinif and "←" not in sinif and "→" not in sinif
            if aktif:
                cv2.rectangle(panel, (10, y - 4), (PANEL_GENISLIK - 10, y + satir - 4), kontrolcu.mod_rengi, -1)
                ilerleme = kontrolcu.ilerleme(temel)
                cv2.rectangle(panel, (10, y + satir - 7), (10 + int((PANEL_GENISLIK - 20) * ilerleme), y + satir - 4),
                              (255, 255, 255), -1)
            ad = HAREKET_ADLARI.get(temel, temel)
            if "←" in sinif or "→" in sinif:
                ad = f"{ad} {'←' if '←' in sinif else '→'}"
            self.yaz(x0, y, ad, 14, (255, 255, 255) if aktif else ACIK, True)
            self.yaz(ofset + PANEL_GENISLIK - 18, y, aciklama, 14, (255, 255, 255) if aktif else SOLUK, False, "sag")
            y += satir

        # Son olaylar
        y = max(y + 6, ph - 140)
        cv2.line(panel, (18, y), (PANEL_GENISLIK - 18, y), (70, 70, 75), 1)
        y += 10
        self.yaz(x0, y, "SON OLAYLAR", 14, SOLUK, True)
        y += 22
        simdi = time.time()
        for t, metin, tur in list(kontrolcu.olaylar)[-3:][::-1]:
            yas = simdi - t
            parlak = max(0.35, 1 - yas / 8)
            renk = tuple(int(c * parlak) for c in (kontrolcu.mod_rengi if tur == "mod" else ACIK))
            self.yaz(x0, y, metin[:38], 14, renk)
            y += 20

        # Alt bilgi
        self.yaz(x0, ph - 44, f"Aktif öğrenme: {durum.get('aktif_sayac', 0)} kare kaydedildi", 13, SOLUK)
        self.yaz(x0, ph - 24, "m mod · p duraklat · s kaydet · h ısı · q çıkış", 13, SOLUK)
