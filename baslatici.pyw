"""
EL KUMANDA - GestureControl-AI başlatıcısı

Oyun menüsü gibi: OYNA · HAREKETLER · GÖREVLER · YARDIM.
Açmak için proje klasöründeki BASLAT.bat dosyasına çift tıklayın.
"""
import json
import os
import re
import subprocess
import threading
import tkinter as tk
import webbrowser
from pathlib import Path
from tkinter import font as tkfont
from tkinter import messagebox, ttk

PROJE = Path(__file__).resolve().parent
WINDOWS = os.name == "nt"
PY = PROJE / "venv" / ("Scripts/python.exe" if WINDOWS else "bin/python")
IKONLAR = PROJE / "assets" / "ikonlar"
ILERLEME = PROJE / "baslatici_ilerleme.json"
GITHUB = "https://github.com/bernasuljevic/GestureControl-AI"

ZEMIN, YAN, KART, KART_UST, CIZGI = "#0d1022", "#12163a", "#1b2049", "#252c62", "#2e3566"
YAZI, SOLUK, VURGU, YESIL, KIRMIZI = "#f2f3ff", "#a3a9d6", "#ffcc33", "#4ee08a", "#ff6b6b"
MOD_RENK = {"sunum": "#ff8c00", "fare": "#3aa0ff", "medya": "#c45cc4", "sistem": "#3ec46d"}


# ---------------------------------------------------------------- İçerik
OYNA = [
    ("isinma", "Isınma Turu", "Kamerayı dene. Hiçbir şeye basılmaz, sadece hareketlerini görürsün.", "#ff7a45", "bat:test_kuru.bat"),
    ("sunum", "Sunum Modu", "Slaytları elinle çevir: avuç ileri, başparmak aşağı geri.", "#ff8c00", "bat:sunum_baslat.bat"),
    ("arcade", "El Arcade", "Balon Avı, Robo'nun Macerası ve El Tenisi seni bekliyor!", "#ff5c8a", "bat:oyun_baslat.bat"),
    ("foto", "Fotoğraf Çek", "Yapay zekâyı kendi elinle eğit: yeni fotoğraflar ekle.", "#ffd84a", "form:foto"),
]

HAREKETLER = [("palm", "Avuç"), ("one", "İşaret parmağı"), ("two_up", "İki parmak"),
              ("fist", "Yumruk"), ("dislike", "Başparmak aşağı"), ("like", "Başparmak yukarı")]
MODLAR = {
    "sunum":  {"palm": "Sonraki slayt", "palm+": "Savur: slayt ileri / geri", "one": "İşaretçiyi gezdir",
               "two_up": "Lazer işaretçi", "fist": "Ekranı karart", "dislike": "Önceki slayt"},
    "fare":   {"palm": "Sağ tık", "palm+": "Savur: sekme değiştir", "one": "Fareyi gezdir",
               "two_up": "Sayfa kaydır (el ↑↓)", "fist": "Sol tık", "dislike": "Geri git"},
    "medya":  {"palm": "Oynat / durdur", "palm+": "Savur: 5 sn ileri / geri", "one": "Ses (el ↑↓)",
               "two_up": "Sonraki parça", "fist": "Sesi kapat", "dislike": "Önceki parça"},
    "sistem": {"palm": "Masaüstünü göster", "palm+": "Savur: pencere değiştir", "one": "Fareyi gezdir",
               "two_up": "Terminal aç", "fist": "Sol tık", "dislike": "Ekran görüntüsü"},
}

GOREVLER = [
    ("isinma", "Isınma Turu", "Kameraya 6 hareketin hepsini göster.", "bat:test_kuru.bat"),
    ("sunum", "Sunum Ustası", "Bir sunumu baştan sona elinle yönet.", "bat:sunum_baslat.bat"),
    ("balon", "Balon Avcısı", "Balon Avı'nda 200 puanı geç.", "bat:oyun_baslat.bat"),
    ("robo", "Robo'nun Yolu", "Robo'nun Macerası'nda 1. bölümü bitir.", "bat:oyun_baslat.bat"),
    ("tenis", "Tenis Şampiyonu", "El Tenisi'nde Robo'yu bir maçta yen.", "bat:oyun_baslat.bat"),
    ("bilim", "Bilim İnsanı", "Modeli farklı ışık ve mesafede test et.", "form:test"),
    ("egitmen", "Model Eğitmeni", "Zorlandığı kareleri Roboflow'a gönder.", "form:yukle"),
    ("rapor", "Raporcu", "Hız ölçümü ve ısı haritalarını çıkar.", "bat:rapor_olcumleri.bat"),
]


# ---------------------------------------------------------------- Çalıştırma
def konsolda(komut):
    if WINDOWS:
        subprocess.Popen(f'cmd /k "{komut}"', cwd=PROJE, creationflags=subprocess.CREATE_NEW_CONSOLE)
    else:
        subprocess.Popen(["bash", "-lc", f"echo '{komut}'"], cwd=PROJE)


def bat_calistir(ad):
    yol = PROJE / ad
    if not yol.exists():
        messagebox.showerror("Bulunamadı", f"{ad} proje klasöründe yok.")
    elif WINDOWS:
        os.startfile(str(yol))


def py_calistir(argumanlar):
    if not PY.exists():
        messagebox.showwarning("Kurulum gerekli", "Önce YARDIM sayfasından KUR / ONAR'a basın.")
        return
    konsolda(f'"{PY}" {argumanlar}')


def temiz(metin, varsayilan):
    metin = re.sub(r"[^\w\-]", "", (metin or "").strip().replace(" ", "_"), flags=re.UNICODE)
    return metin or varsayilan


def ilerleme_oku():
    try:
        return set(json.loads(ILERLEME.read_text(encoding="utf-8")))
    except Exception:
        return set()


def ilerleme_yaz(bitenler):
    try:
        ILERLEME.write_text(json.dumps(sorted(bitenler)), encoding="utf-8")
    except Exception:
        pass


# ---------------------------------------------------------------- Uygulama
class ElKumanda(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("El Kumanda · GestureControl-AI")
        self.configure(bg=ZEMIN)
        self.geometry("1140x740")
        self.minsize(1060, 700)
        aileler = set(tkfont.families())
        self.F = "Segoe UI" if "Segoe UI" in aileler else "DejaVu Sans"
        self.F_KALIN = "Segoe UI Black" if "Segoe UI Black" in aileler else self.F
        self.ikon = {}
        self.bitenler = ilerleme_oku()
        self.secili_mod = "sunum"
        self._stil()

        self.yan = tk.Frame(self, bg=YAN, width=250)
        self.yan.pack(side="left", fill="y")
        self.yan.pack_propagate(False)
        self.ana = tk.Frame(self, bg=ZEMIN)
        self.ana.pack(side="left", fill="both", expand=True)
        self._yan_panel()
        self._ust_bar()
        self.sayfa_alani = tk.Frame(self.ana, bg=ZEMIN)
        self.sayfa_alani.pack(fill="both", expand=True, padx=26, pady=(4, 20))
        self.sayfalar = {"oyna": self._sayfa_oyna, "hareketler": self._sayfa_hareketler,
                         "gorevler": self._sayfa_gorevler, "yardim": self._sayfa_yardim}
        for i, ad in enumerate(self.sayfalar, start=1):
            self.bind(str(i), lambda e, a=ad: self.git(a))
        self.git("oyna")
        self.after(300, self.durumu_kontrol_et)

    # ---- yardımcılar ----
    def _stil(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TCombobox", fieldbackground=KART, background=KART, foreground=YAZI, arrowcolor=YAZI, bordercolor=CIZGI)
        s.map("TCombobox", fieldbackground=[("readonly", KART)], foreground=[("readonly", YAZI)],
              selectbackground=[("readonly", KART)], selectforeground=[("readonly", YAZI)])
        self.option_add("*TCombobox*Listbox.background", KART)
        self.option_add("*TCombobox*Listbox.foreground", YAZI)

    def resim(self, ad, boyut=72):
        anahtar = f"{ad}_{boyut}"
        if anahtar not in self.ikon:
            yol = IKONLAR / f"{anahtar}.png"
            self.ikon[anahtar] = tk.PhotoImage(file=str(yol)) if yol.exists() else None
        return self.ikon[anahtar]

    def yazi(self, ana, metin, boyut=11, renk=YAZI, kalin=False, bg=None, sar=False, **kw):
        etiket = tk.Label(ana, text=metin, font=(self.F_KALIN if kalin == "siyah" else self.F, boyut, "bold" if kalin else "normal"),
                          fg=renk, bg=bg or ana["bg"], **kw)
        if sar:  # yazı, bulunduğu alanın genişliğine göre kendiliğinden alt satıra geçsin (kesilmesin)
            etiket.bind("<Configure>", lambda e: etiket.configure(wraplength=max(60, e.width - 4)))
        return etiket

    @staticmethod
    def tiklanabilir(kok, komut, uzerine=None, ayrildi=None):
        def bagla(w):
            w.bind("<Button-1>", lambda e: komut())
            if uzerine:
                w.bind("<Enter>", lambda e: uzerine())
                w.bind("<Leave>", lambda e: ayrildi())
            w.configure(cursor="hand2")
            for c in w.winfo_children():
                bagla(c)
        bagla(kok)

    def hap(self, ana, metin, renk, komut=None, boyut=10):
        b = tk.Label(ana, text=metin, font=(self.F, boyut, "bold"), fg="#10132b", bg=renk, padx=14, pady=5)
        if komut:
            b.configure(cursor="hand2")
            b.bind("<Button-1>", lambda e: komut())
        return b

    def eylem(self, hedef):
        tur, deger = hedef.split(":", 1)
        if tur == "bat":
            bat_calistir(deger)
        elif deger == "foto":
            self.foto_formu()
        elif deger == "test":
            self.test_formu()
        elif deger == "yukle":
            self.yukleme_formu()

    # ---- yan panel ve üst bar ----
    def _yan_panel(self):
        logo = tk.Frame(self.yan, bg=YAN)
        logo.pack(fill="x", pady=(22, 18), padx=18)
        tk.Label(logo, image=self.resim("robo", 72), bg=YAN).pack()
        self.yazi(logo, "EL KUMANDA", 18, VURGU, "siyah").pack(pady=(6, 0))
        self.yazi(logo, "GestureControl-AI", 9, SOLUK).pack()
        self.nav = {}
        for ad, metin, ikon in [("oyna", "OYNA", "arcade"), ("hareketler", "HAREKETLER", "el"),
                                ("gorevler", "GÖREVLER", "kupa"), ("yardim", "YARDIM", "yardim")]:
            f = tk.Frame(self.yan, bg=YAN, padx=14, pady=8)
            f.pack(fill="x", padx=10, pady=3)
            tk.Label(f, image=self.resim(ikon, 40), bg=YAN).pack(side="left")
            self.yazi(f, metin, 12, YAZI, True, anchor="w").pack(side="left", padx=10, fill="x", expand=True)
            self.tiklanabilir(f, lambda a=ad: self.git(a))
            self.nav[ad] = f
        alt = tk.Frame(self.yan, bg=YAN)
        alt.pack(side="bottom", fill="x", padx=16, pady=16)
        self.durum_kutusu = tk.Frame(alt, bg=KART, padx=12, pady=10)
        self.durum_kutusu.pack(fill="x")
        self.durum_nokta = tk.Canvas(self.durum_kutusu, width=12, height=12, bg=KART, highlightthickness=0)
        self.durum_nokta.pack(side="left")
        self.durum_yazi = self.yazi(self.durum_kutusu, "Kontrol ediliyor…", 10, SOLUK)
        self.durum_yazi.pack(side="left", padx=8)
        self.durum_buton = self.hap(alt, "KUR / ONAR", VURGU, self.paketleri_kur, 9)

    def _ust_bar(self):
        ust = tk.Frame(self.ana, bg=ZEMIN)
        ust.pack(fill="x", padx=26, pady=(22, 10))
        sol = tk.Frame(ust, bg=ZEMIN)
        sol.pack(side="left")
        self.baslik = self.yazi(sol, "", 24, YAZI, "siyah")
        self.baslik.pack(anchor="w")
        self.alt_baslik = self.yazi(sol, "", 12, SOLUK)
        self.alt_baslik.pack(anchor="w")
        sag = tk.Frame(ust, bg=KART, padx=14, pady=10)
        sag.pack(side="right")
        tk.Label(sag, image=self.resim("yildiz", 40), bg=KART).pack(side="left")
        kutu = tk.Frame(sag, bg=KART)
        kutu.pack(side="left", padx=(10, 0))
        self.xp_yazi = self.yazi(kutu, "", 12, VURGU, True)
        self.xp_yazi.pack(anchor="w")
        self.xp_cubuk = tk.Canvas(kutu, width=170, height=10, bg=CIZGI, highlightthickness=0)
        self.xp_cubuk.pack(anchor="w", pady=(4, 0))
        self.tiklanabilir(sag, lambda: self.git("gorevler"))
        self.xp_guncelle()

    def xp_guncelle(self):
        n, toplam = len(self.bitenler & {g[0] for g in GOREVLER}), len(GOREVLER)
        self.xp_yazi.configure(text=f"{n} / {toplam} görev")
        self.xp_cubuk.delete("all")
        self.xp_cubuk.create_rectangle(0, 0, 170 * n / toplam, 10, fill=VURGU, width=0)

    def git(self, ad):
        for k, f in self.nav.items():
            renk = KART_UST if k == ad else YAN
            f.configure(bg=renk)
            for c in f.winfo_children():
                c.configure(bg=renk)
        for c in self.sayfa_alani.winfo_children():
            c.destroy()
        self.sayfalar[ad]()

    # ---- sayfalar ----
    def _sayfa_oyna(self):
        self.baslik.configure(text="Ne yapmak istiyorsun?")
        self.alt_baslik.configure(text="Bir karta tıkla, gerisini el hareketlerin halletsin.")
        izgara = tk.Frame(self.sayfa_alani, bg=ZEMIN)
        izgara.pack(fill="both", expand=True)
        for i in range(2):
            izgara.columnconfigure(i, weight=1, uniform="k")
            izgara.rowconfigure(i, weight=1, uniform="s")
        for i, (ikon, baslik, aciklama, renk, hedef) in enumerate(OYNA):
            kart = tk.Frame(izgara, bg=KART, highlightthickness=3, highlightbackground=KART, padx=24, pady=20)
            kart.grid(row=i // 2, column=i % 2, sticky="nsew", padx=10, pady=10)
            tk.Frame(kart, bg=renk, height=6).pack(fill="x", side="top", pady=(0, 14))
            satir = tk.Frame(kart, bg=KART)
            satir.pack(fill="both", expand=True)
            tk.Label(satir, image=self.resim(ikon, 72), bg=KART).pack(side="left", anchor="n")
            metin = tk.Frame(satir, bg=KART)
            metin.pack(side="left", fill="both", expand=True, padx=(18, 0))
            self.yazi(metin, baslik, 18, YAZI, "siyah", anchor="w").pack(anchor="w", fill="x")
            self.yazi(metin, aciklama, 11, SOLUK, justify="left", anchor="w", sar=True).pack(anchor="w", fill="x", pady=(6, 12))
            self.hap(metin, "BAŞLA  ▶", renk, None, 11).pack(anchor="w")
            self.tiklanabilir(kart, lambda h=hedef, k=ikon: self._oyna_tikla(h, k),
                              lambda k=kart, r=renk: k.configure(highlightbackground=r),
                              lambda k=kart: k.configure(highlightbackground=KART))
        ipucu = tk.Frame(self.sayfa_alani, bg=ZEMIN)
        ipucu.pack(fill="x", pady=(8, 0), padx=10)
        tk.Label(ipucu, image=self.resim("yardim", 40), bg=ZEMIN).pack(side="left")
        self.yazi(ipucu, "Kamerayı aynı anda tek program kullanabilir. Yenisini açmadan önce açık olanı kapat "
                         "(kamera penceresinde q).", 11, SOLUK, sar=True, justify="left", anchor="w").pack(side="left", padx=10, fill="x")

    def _oyna_tikla(self, hedef, ikon):
        self.eylem(hedef)

    def _sayfa_hareketler(self):
        self.baslik.configure(text="Hareket sözlüğü")
        self.alt_baslik.configure(text="Bir mod seç: aynı hareket her modda başka bir süper güç kazanır!")
        modlar = tk.Frame(self.sayfa_alani, bg=ZEMIN)
        modlar.pack(fill="x", padx=10, pady=(0, 8))
        self.mod_haplari = {}
        for m in MODLAR:
            h = self.hap(modlar, f"  {m.upper()}  ", MOD_RENK[m], lambda m=m: self._mod_sec(m), 12)
            h.pack(side="left", padx=(0, 10), ipady=3)
            self.mod_haplari[m] = h
        self.yazi(self.sayfa_alani, "İpucu: başparmak yukarıyı yarım saniye tutunca mod değişir.", 11, SOLUK, anchor="w").pack(fill="x", padx=10, pady=(0, 6))
        self.hareket_izgara = tk.Frame(self.sayfa_alani, bg=ZEMIN)
        self.hareket_izgara.pack(fill="both", expand=True)
        for i in range(3):
            self.hareket_izgara.columnconfigure(i, weight=1, uniform="h")
        for i in range(2):
            self.hareket_izgara.rowconfigure(i, weight=1, uniform="r")
        tuslar = tk.Frame(self.sayfa_alani, bg=ZEMIN)
        tuslar.pack(fill="x", padx=10, pady=(10, 0))
        self.yazi(tuslar, "Kamera penceresinde:", 11, SOLUK).pack(side="left", padx=(0, 10))
        for tus, anlam in [("m", "mod"), ("p", "duraklat"), ("s", "kareyi kaydet"), ("h", "ısı haritası"), ("q", "çıkış")]:
            k = tk.Frame(tuslar, bg=KART, padx=10, pady=4)
            k.pack(side="left", padx=4)
            self.yazi(k, tus, 11, VURGU, True).pack(side="left")
            self.yazi(k, anlam, 10, YAZI).pack(side="left", padx=(6, 0))
        self._mod_sec(self.secili_mod)

    def _mod_sec(self, mod):
        self.secili_mod = mod
        for m, h in self.mod_haplari.items():
            h.configure(bg=MOD_RENK[m] if m == mod else KART, fg="#10132b" if m == mod else SOLUK)
        for c in self.hareket_izgara.winfo_children():
            c.destroy()
        renk = MOD_RENK[mod]
        for i, (sinif, ad) in enumerate(HAREKETLER):
            kart = tk.Frame(self.hareket_izgara, bg=KART, padx=18, pady=14, highlightthickness=2, highlightbackground=CIZGI)
            kart.grid(row=i // 3, column=i % 3, sticky="nsew", padx=8, pady=8)
            tk.Label(kart, image=self.resim(sinif, 72), bg=KART).pack(anchor="w")
            self.yazi(kart, ad, 12, SOLUK, True, anchor="w").pack(anchor="w", fill="x", pady=(6, 0))
            eylem = "Mod değiştir" if sinif == "like" else MODLAR[mod][sinif]
            self.yazi(kart, eylem, 15, renk, "siyah", anchor="w", sar=True, justify="left").pack(anchor="w", fill="x")
            alt = MODLAR[mod]["palm+"] if sinif == "palm" else ("Her modda aynı: yarım saniye tut" if sinif == "like" else "")
            if alt:
                self.yazi(kart, alt, 10, SOLUK, anchor="w", sar=True, justify="left").pack(anchor="w", fill="x")

    def _sayfa_gorevler(self):
        n = len(self.bitenler & {g[0] for g in GOREVLER})
        self.baslik.configure(text="Görevler")
        self.alt_baslik.configure(text="Görevleri tamamla, yıldızları topla!" if n < len(GOREVLER) else "Hepsini bitirdin, gerçek bir El Kumanda ustasısın!")
        izgara = tk.Frame(self.sayfa_alani, bg=ZEMIN)
        izgara.pack(fill="both", expand=True)
        for i in range(2):
            izgara.columnconfigure(i, weight=1, uniform="g")
        for i in range(4):
            izgara.rowconfigure(i, weight=1, uniform="r")
        for i, (anahtar, baslik, hedef_metin, hedef) in enumerate(GOREVLER):
            bitti = anahtar in self.bitenler
            kart = tk.Frame(izgara, bg=KART, padx=14, pady=10, highlightthickness=2,
                            highlightbackground=VURGU if bitti else CIZGI)
            kart.grid(row=i % 4, column=i // 4, sticky="nsew", padx=8, pady=6)
            tk.Label(kart, image=self.resim(anahtar if anahtar in ("balon", "robo", "tenis", "bilim", "egitmen", "rapor", "isinma", "sunum") else "yildiz", 40),
                     bg=KART).pack(side="left")
            sag = tk.Frame(kart, bg=KART)
            sag.pack(side="right")
            orta = tk.Frame(kart, bg=KART)
            orta.pack(side="left", fill="x", expand=True, padx=12)
            self.yazi(orta, f"{i + 1}. {baslik}", 13, YAZI, True, anchor="w", sar=True, justify="left").pack(anchor="w", fill="x")
            self.yazi(orta, hedef_metin, 10, SOLUK, anchor="w", sar=True, justify="left").pack(anchor="w", fill="x")
            self.hap(sag, "BAŞLA", "#59c3ff", lambda h=hedef: self.eylem(h), 10).pack(side="left", padx=4)
            yildiz = tk.Label(sag, image=self.resim("yildiz" if bitti else "tamam", 40), bg=KART, cursor="hand2")
            if not bitti:
                yildiz.configure(image="", text="☆", font=(self.F, 22), fg=SOLUK)
            yildiz.pack(side="left", padx=(6, 0))
            yildiz.bind("<Button-1>", lambda e, a=anahtar: self._gorev_isaretle(a))
        self.yazi(self.sayfa_alani, "Bir görevi bitirince yanındaki ☆ işaretine tıkla, yıldızını al.", 11, SOLUK).pack(anchor="w", padx=10, pady=(8, 0))

    def _gorev_isaretle(self, anahtar):
        if anahtar in self.bitenler:
            self.bitenler.discard(anahtar)
        else:
            self.bitenler.add(anahtar)
        ilerleme_yaz(self.bitenler)
        self.xp_guncelle()
        self.git("gorevler")
        if self.bitenler >= {g[0] for g in GOREVLER}:
            messagebox.showinfo("Tebrikler! 🏆", "Tüm görevleri tamamladın.\nArtık gerçek bir El Kumanda ustasısın!")

    def _sayfa_yardim(self):
        self.baslik.configure(text="Yardım")
        self.alt_baslik.configure(text="Bir şey ters mi gitti? Çoğu tek tıkla çözülür.")
        izgara = tk.Frame(self.sayfa_alani, bg=ZEMIN)
        izgara.pack(fill="both", expand=True)
        for i in range(3):
            izgara.columnconfigure(i, weight=1, uniform="y")
        for i in range(2):
            izgara.rowconfigure(i, weight=1, uniform="r")
        kartlar = [
            ("kamera", "Kamera açılmıyor", "Başka bir program kamerayı kullanıyor olabilir (Zoom, Teams, açık bir kamera penceresi). Kapatıp tekrar dene.", None, None),
            ("isik", "Hareketler zor algılanıyor", "Işık önünden gelsin, 1-2 metre uzakta dur, laptopu şarja tak. Arka planı sade tut.", None, None),
            ("ayar", "Kütüphaneler eksik", "Proje taşındıysa ya da ilk kez kuruluyorsa bu gerekir. 5-10 dakika sürer.", "KUR / ONAR", self.paketleri_kur),
            ("uyari", "Pencere açılmıyor", "\"The function is not implemented\" hatası görürsen pencereli OpenCV'yi geri yükle.", "OPENCV ONAR", lambda: py_calistir("-m pip install --force-reinstall --no-deps opencv-python")),
            ("anahtar", "Bulut modeli (Roboflow)", "Anahtar olmadan da çalışır: program yerel modele geçer. Roboflow için Private API Key gir.", "ANAHTARI AYARLA", self.anahtar_formu),
            ("klasor", "Sonuçlar nerede?", "Grafikler, tablolar ve ısı haritaları sonuclar klasöründe.", "KLASÖRÜ AÇ", self.sonuclari_ac),
        ]
        for i, (ikon, baslik, metin, buton, komut) in enumerate(kartlar):
            kart = tk.Frame(izgara, bg=KART, padx=18, pady=16)
            kart.grid(row=i // 3, column=i % 3, sticky="nsew", padx=8, pady=8)
            ust = tk.Frame(kart, bg=KART)
            ust.pack(fill="x")
            tk.Label(ust, image=self.resim(ikon, 40), bg=KART).pack(side="left")
            self.yazi(ust, baslik, 13, YAZI, True, anchor="w", sar=True, justify="left").pack(side="left", padx=10, fill="x")
            self.yazi(kart, metin, 10, SOLUK, sar=True, justify="left", anchor="w").pack(anchor="w", fill="x", pady=(10, 10))
            if buton:
                self.hap(kart, buton, VURGU, komut, 10).pack(anchor="w", side="bottom")
        alt = tk.Frame(self.sayfa_alani, bg=ZEMIN)
        alt.pack(fill="x", padx=10, pady=(10, 0))
        self.yazi(alt, "Acil durdurma: fareyi ekranın sol üst köşesine götür.", 11, KIRMIZI, True).pack(side="left")
        g = self.yazi(alt, "GitHub ↗", 11, SOLUK, cursor="hand2")
        g.pack(side="right")
        g.bind("<Button-1>", lambda e: webbrowser.open(GITHUB))
        r = self.yazi(alt, "Ayrıntılı kılavuz (README) ↗", 11, SOLUK, cursor="hand2")
        r.pack(side="right", padx=16)
        r.bind("<Button-1>", lambda e: os.startfile(str(PROJE / "README.md")) if WINDOWS else None)

    # ---- durum ----
    def durumu_kontrol_et(self):
        def kontrol():
            if not PY.exists():
                sonuc = ("Kurulum gerekli", KIRMIZI, True)
            else:
                try:
                    bayrak = subprocess.CREATE_NO_WINDOW if WINDOWS else 0
                    r = subprocess.run([str(PY), "-c", "import ultralytics, cv2, yaml, fastapi"], cwd=PROJE,
                                       capture_output=True, timeout=120, creationflags=bayrak)
                    sonuc = ("Sistem hazır", YESIL, False) if r.returncode == 0 else ("Kurulum gerekli", KIRMIZI, True)
                except Exception:
                    sonuc = ("Kontrol edilemedi", VURGU, True)
            self.after(0, lambda: self._durum_goster(*sonuc))
        threading.Thread(target=kontrol, daemon=True).start()

    def _durum_goster(self, metin, renk, buton):
        self.durum_yazi.configure(text=metin, fg=renk)
        self.durum_nokta.delete("all")
        self.durum_nokta.create_oval(1, 1, 11, 11, fill=renk, width=0)
        if buton:
            self.durum_buton.pack(fill="x", pady=(8, 0))
        else:
            self.durum_buton.pack_forget()

    def paketleri_kur(self):
        if not messagebox.askyesno("Kur / Onar", "Gerekli paketler kurulacak (5-10 dakika).\nDevam edilsin mi?"):
            return
        if WINDOWS:
            konsolda("(if not exist venv\\Scripts\\python.exe python -m venv venv) & venv\\Scripts\\python.exe -m pip install -r requirements.txt"
                     " & echo. & echo KURULUM BITTI. Bu pencereyi kapatabilirsin.")
        else:
            konsolda("python3 -m venv venv && venv/bin/python -m pip install -r requirements.txt")
        self.after(5000, self.durumu_kontrol_et)

    def sonuclari_ac(self):
        yol = PROJE / "sonuclar"
        yol.mkdir(exist_ok=True)
        if WINDOWS:
            os.startfile(str(yol))

    # ---- formlar ----
    def _form(self, baslik, ikon, alanlar, tamam):
        f = tk.Toplevel(self, bg=KART, padx=22, pady=18)
        f.title(baslik)
        f.transient(self)
        f.resizable(False, False)
        ust = tk.Frame(f, bg=KART)
        ust.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))
        tk.Label(ust, image=self.resim(ikon, 40), bg=KART).pack(side="left")
        self.yazi(ust, baslik, 15, VURGU, "siyah").pack(side="left", padx=10)
        degerler = {}
        for i, (anahtar, etiket, tur, secenekler) in enumerate(alanlar, start=1):
            self.yazi(f, etiket, 11, YAZI).grid(row=i, column=0, sticky="w", pady=6, padx=(0, 16))
            if tur == "secim":
                v = tk.StringVar(value=secenekler[0])
                ttk.Combobox(f, textvariable=v, values=secenekler, state="readonly", width=22, font=(self.F, 11)).grid(row=i, column=1, pady=6)
            elif tur == "onay":
                v = tk.BooleanVar(value=bool(secenekler))
                tk.Checkbutton(f, variable=v, bg=KART, activebackground=KART, selectcolor=KART_UST).grid(row=i, column=1, sticky="w")
            else:
                v = tk.StringVar(value=secenekler or "")
                tk.Entry(f, textvariable=v, width=24, bg=KART_UST, fg=YAZI, insertbackground=YAZI, relief="flat",
                         font=(self.F, 11), show="•" if tur == "gizli" else "").grid(row=i, column=1, pady=6, ipady=5)
            degerler[anahtar] = v

        def onayla():
            tamam({k: v.get() for k, v in degerler.items()})
            f.destroy()
        self.hap(f, "BAŞLA  ▶", VURGU, onayla, 11).grid(row=len(alanlar) + 1, column=1, sticky="e", pady=(14, 0))
        f.bind("<Return>", lambda e: onayla())
        f.grab_set()

    def test_formu(self):
        self._form("Bilim İnsanı: gerçek dünya testi", "bilim", [
            ("kisi", "Kim test ediyor?", "metin", "berna"),
            ("isik", "Işık", "secim", ["aydinlik", "los", "dogal"]),
            ("mesafe", "Kameraya uzaklık", "secim", ["1m", "2m", "3m"]),
        ], lambda d: py_calistir(f"gercek_test.py --kisi {temiz(d['kisi'], 'kisi')} --isik {d['isik']} --mesafe {d['mesafe']}"))

    def foto_formu(self):
        self._form("Fotoğraf çek", "foto", [
            ("isim", "Kim çekiyor?", "metin", "berna"),
            ("klasor", "Klasör", "secim", ["kendi_veri_v2", "kendi_veri"]),
        ], lambda d: py_calistir(f"foto_cek.py --isim {temiz(d['isim'], 'kisi')} --klasor {temiz(d['klasor'], 'kendi_veri_v2')}"))

    def yukleme_formu(self):
        def tamam(d):
            ek = " --on_etiket" if d["on_etiket"] else ""
            py_calistir(f"roboflow_yukle.py --klasor {temiz(d['klasor'], 'aktif_ogrenme')} --etiket {temiz(d['klasor'], 'aktif-ogrenme')}{ek}")
        self._form("Model Eğitmeni: Roboflow'a gönder", "egitmen", [
            ("klasor", "Ne gönderilsin?", "secim", ["aktif_ogrenme", "kendi_veri_v2"]),
            ("on_etiket", "Kutuları model önceden çizsin", "onay", True),
        ], tamam)

    def anahtar_formu(self):
        def tamam(d):
            anahtar = d["anahtar"].strip()
            if not anahtar:
                return
            if anahtar.startswith("rf_"):
                messagebox.showwarning("Yanlış anahtar olabilir", "rf_ ile başlayan anahtar Publishable Key'dir.\n"
                                       "Roboflow → Settings → API Keys sayfasındaki Private API Key'i girin.")
                return
            if WINDOWS:
                subprocess.run(["setx", "ROBOFLOW_API_KEY", anahtar], creationflags=subprocess.CREATE_NO_WINDOW)
            os.environ["ROBOFLOW_API_KEY"] = anahtar
            messagebox.showinfo("Kaydedildi", "Anahtar kaydedildi. Bundan sonra açılan programlar kullanacak.")
        self._form("Roboflow anahtarı", "anahtar", [("anahtar", "Private API Key", "gizli", "")], tamam)


if __name__ == "__main__":
    ElKumanda().mainloop()
