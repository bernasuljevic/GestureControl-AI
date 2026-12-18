"""
Kamera balonu: sunum yaparken ekranın köşesinde duran küçük, her zaman üstte canlı kamera penceresi.

Neden ayrı bir pencere?
  - Sunum tam ekranken büyük OpenCV penceresi slaytı kapatır.
  - Balon kenarlıksızdır, hep üstte durur ve klavye odağını ALMAZ: pyautogui'nin bastığı tuşlar
    (sonraki slayt vb.) yine PowerPoint'e gider.

Konum: varsayılan olarak 16:9 slaydın sağ üst köşesindeki boş alana (sunumdaki "canlı kamera" çerçevesi) oturur.
Ekran 16:10 veya 4:3 ise slayt ortalanıp kenarlarda boşluk kalır; balon bunu da hesaba katar.

Fare ile:
  sol tık + sürükle  taşı
  çift tık           büyüt / küçült
  sağ tık            menü (mod değiştir, duraklat, ısı haritası, çıkış)
"""
import sys
import time
import tkinter as tk

import cv2
from PIL import Image, ImageDraw, ImageTk

from arayuz import HAREKET_ADLARI, font

# Sunum slaydındaki boş alan (inç cinsinden, 10 x 5.625 inçlik 16:9 slayt üzerinde)
SLAYT_W, SLAYT_H = 10.0, 5.625
ALAN = (8.34, 0.10, 1.51, 0.85)  # x, y, genişlik, yükseklik


def bgr2rgb(c):
    return (c[2], c[1], c[0])


class KameraBalonu:
    def __init__(self, buyuk_carpan: float = 2.0):
        self.kok = tk.Tk()
        self.kok.title("Kamera")
        self.kok.overrideredirect(True)          # kenarlık ve başlık çubuğu yok
        self.kok.attributes("-topmost", True)    # tam ekran sunumun da üstünde
        self.kok.configure(bg="#0B0F19")
        self.etiket = tk.Label(self.kok, bd=0, bg="#0B0F19")
        self.etiket.pack()
        self.tuslar = []
        self.kapandi = False
        self.buyuk = False
        self.buyuk_carpan = buyuk_carpan
        self._foto = None

        # Slayttaki boş alanın ekrandaki yerini hesapla
        sw, sh = self.kok.winfo_screenwidth(), self.kok.winfo_screenheight()
        olcek = min(sw / SLAYT_W, sh / SLAYT_H)
        ox, oy = (sw - SLAYT_W * olcek) / 2, (sh - SLAYT_H * olcek) / 2
        x, y, w, h = ALAN
        self.w, self.h = int(w * olcek), int(h * olcek)
        self.sag_kenar = int(ox + (x + w) * olcek)   # büyütünce sağ üst köşe sabit kalsın
        self.ust = int(oy + y * olcek)
        self._konumla()

        # Fare: sürükle, çift tık, sağ tık menüsü
        self.etiket.bind("<ButtonPress-1>", self._basla)
        self.etiket.bind("<B1-Motion>", self._surukle)
        self.etiket.bind("<Double-Button-1>", lambda e: self._boyut_degistir())
        self.menu = tk.Menu(self.kok, tearoff=0)
        for ad, tus in [("Mod değiştir  (m)", "m"), ("Duraklat / devam  (p)", "p"),
                        ("Isı haritası  (h)", "h"), ("Büyüt / küçült", "b"), ("Çıkış  (q)", "q")]:
            self.menu.add_command(label=ad, command=lambda t=tus: self._tus_ekle(t))
        self.etiket.bind("<Button-3>", lambda e: self.menu.tk_popup(e.x_root, e.y_root))

        self.kok.update_idletasks()
        self._odak_alma()

    # ---------- pencere ----------
    def _boyutlar(self):
        c = self.buyuk_carpan if self.buyuk else 1.0
        return int(self.w * c), int(self.h * c)

    def _konumla(self):
        w, h = self._boyutlar()
        self.kok.geometry(f"{w}x{h}+{self.sag_kenar - w}+{self.ust}")

    def _boyut_degistir(self):
        self.buyuk = not self.buyuk
        self._konumla()

    def _basla(self, e):
        self._dx, self._dy = e.x, e.y

    def _surukle(self, e):
        x, y = self.kok.winfo_x() + e.x - self._dx, self.kok.winfo_y() + e.y - self._dy
        self.kok.geometry(f"+{x}+{y}")
        self.sag_kenar, self.ust = x + self._boyutlar()[0], y

    def _odak_alma(self):
        """Windows'ta pencereyi 'odak almayan' yap: tıklansa bile klavye PowerPoint'te kalır."""
        if not sys.platform.startswith("win"):
            return
        try:
            import ctypes
            u32 = ctypes.windll.user32
            hwnd = u32.GetParent(self.kok.winfo_id()) or self.kok.winfo_id()
            GWL_EXSTYLE, WS_EX_NOACTIVATE, WS_EX_TOOLWINDOW = -20, 0x08000000, 0x00000080
            stil = u32.GetWindowLongW(hwnd, GWL_EXSTYLE)
            u32.SetWindowLongW(hwnd, GWL_EXSTYLE, stil | WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW)
        except Exception:
            pass

    def _tus_ekle(self, t):
        if t == "b":
            self._boyut_degistir()
        else:
            self.tuslar.append(t)

    # ---------- döngüden çağrılanlar ----------
    def tus(self) -> int:
        """Pencere olaylarını işler; menüden seçilen tuşu (cv2.waitKey gibi) döndürür, yoksa 255."""
        try:
            self.kok.update()
        except tk.TclError:
            self.kapandi = True
            return ord("q")
        return ord(self.tuslar.pop(0)) if self.tuslar else 255

    def kapat(self):
        try:
            self.kok.destroy()
        except tk.TclError:
            pass

    def goster(self, kare, tespitler, en_iyi, kontrolcu, durum):
        """kare: aynalanmış BGR görüntü; tespitler/en_iyi: aynı koordinatlarda."""
        w, h = self._boyutlar()
        kh, kw = kare.shape[:2]
        # Kareyi balona doldur (ortadan kırp, oran bozulmasın)
        olcek = max(w / kw, h / kh)
        yeni = cv2.resize(kare, (int(kw * olcek), int(kh * olcek)), interpolation=cv2.INTER_AREA)
        ox, oy = (yeni.shape[1] - w) // 2, (yeni.shape[0] - h) // 2
        yeni = yeni[oy:oy + h, ox:ox + w]
        img = Image.fromarray(cv2.cvtColor(yeni, cv2.COLOR_BGR2RGB))
        d = ImageDraw.Draw(img, "RGBA")
        renk = bgr2rgb(kontrolcu.mod_rengi)
        k = max(1.0, h / 160)  # yazı ölçeği

        # Seçili el kutusu + komut ilerleme çubuğu
        if en_iyi is not None:
            x1, y1 = en_iyi.x1 * olcek - ox, en_iyi.y1 * olcek - oy
            x2, y2 = en_iyi.x2 * olcek - ox, en_iyi.y2 * olcek - oy
            d.rounded_rectangle([x1, y1, x2, y2], radius=int(6 * k), outline=renk, width=max(2, int(2 * k)))
            ad = HAREKET_ADLARI.get(en_iyi.sinif, en_iyi.sinif)
            f = font(int(11 * k), True)
            tw = f.getlength(ad)
            d.rounded_rectangle([x1, y1 - 18 * k, x1 + tw + 10 * k, y1 - 2 * k], radius=int(4 * k), fill=renk + (230,))
            d.text((x1 + 5 * k, y1 - 17 * k), ad, font=f, fill=(255, 255, 255))
            ilerleme = kontrolcu.ilerleme(en_iyi.sinif)
            d.rectangle([x1, y2 + 3 * k, x2, y2 + 6 * k], fill=(15, 23, 42, 200))
            d.rectangle([x1, y2 + 3 * k, x1 + (x2 - x1) * ilerleme, y2 + 6 * k], fill=renk)

        # Üst sol: mod etiketi (+ duraklatıldıysa uyarı)
        f = font(int(10 * k), True)
        metin = kontrolcu.mod_adi + ("  ·  DURDU" if kontrolcu.duraklatildi else "")
        tw = f.getlength(metin)
        d.rounded_rectangle([6 * k, 6 * k, 18 * k + tw, 22 * k], radius=int(8 * k),
                            fill=((245, 158, 11, 235) if kontrolcu.duraklatildi else renk + (235,)))
        d.text((12 * k, 7 * k), metin, font=f, fill=(255, 255, 255))
        if durum.get("isi_acik"):
            d.text((w - 6 * k, 8 * k), "ISI", font=f, fill=(34, 211, 238), anchor="ra")

        # Alt: son 2 saniyedeki komut
        simdi = time.time()
        if kontrolcu.olaylar:
            t, metin, tur = kontrolcu.olaylar[-1]
            if simdi - t < 2.0 and tur != "bilgi":
                ilk, _, kalan = metin.partition(" ")
                if ilk in HAREKET_ADLARI:  # "palm -> Sonraki slayt" yerine "Avuç → Sonraki slayt"
                    metin = HAREKET_ADLARI[ilk] + " " + kalan
                f = font(int(11 * k), True)
                d.rectangle([0, h - 20 * k, w, h], fill=(11, 15, 25, 200))
                d.text((w / 2, h - 10 * k), metin.replace("->", "→"), font=f, fill=(255, 255, 255), anchor="mm")

        # İnce çerçeve
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(8 * k), outline=(99, 102, 241), width=2)
        self._foto = ImageTk.PhotoImage(img)
        self.etiket.configure(image=self._foto)
