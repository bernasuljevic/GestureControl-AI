"""
Kontrol motoru: her karedeki tespiti bilgisayar komutuna çevirir.

Kamera veya ekran çizimiyle ilgilenmez; bu yüzden kamerasız test edilebilir.

Komut türleri
  - Tek seferlik (tuş, kısayol, tık...): hareket birkaç kare SABİT ve HAREKETSİZ
    kalınca bir kez çalışır; el indirilip tekrar yapılana kadar tekrar çalışmaz.
  - Fare hareketi: hareket görüldükçe imleç eli takip eder.
  - Sürekli: el yukarı/aşağı gittikçe her adımda bir komut (ses, sayfa kaydırma).
  - Kaydırma (swipe): el hızla sağa/sola savrulunca komut.
  - Mod değiştirme: aynı hareketler her modda farklı iş yapar.
"""
import subprocess
import sys
import time
from collections import deque
from pathlib import Path


class Eylemci:
    """Komutları gerçekten uygular (kuru modda hiçbir şey yapmaz)."""

    def __init__(self, kuru: bool, proje: Path, ekran_boyutu=None):
        self.kuru = kuru
        self.proje = proje
        if kuru:
            self.pg = None
            self.ekran = ekran_boyutu or (1920, 1080)
        else:
            import pyautogui
            pyautogui.FAILSAFE = True  # fareyi elle sol üst köşeye götürmek programı durdurur
            pyautogui.PAUSE = 0        # her komuttan sonra beklemesin (fare akıcı olsun)
            self.pg = pyautogui
            self.ekran = tuple(pyautogui.size())

    def yap(self, a: dict):
        if self.kuru:
            return
        pg = self.pg
        if "tus" in a:
            pg.press(str(a["tus"]))
        elif "kisayol" in a:
            pg.hotkey(*[str(t) for t in a["kisayol"]])
        elif "komut" in a:
            subprocess.Popen(a["komut"], shell=True)
        elif "kaydir" in a:
            miktar = int(a["kaydir"])
            if sys.platform.startswith("win"):
                miktar *= 120  # Windows'ta 120 = tekerleğin bir çentiği
            pg.scroll(miktar)
        elif a.get("fare") == "tikla":
            pg.click()
        elif a.get("fare") == "sag_tikla":
            pg.rightClick()
        elif a.get("fare") == "cift_tikla":
            pg.doubleClick()
        elif a.get("ozel") == "ekran_goruntusu":
            klasor = self.proje / "ekran_goruntuleri"
            klasor.mkdir(exist_ok=True)
            pg.screenshot(str(klasor / f"ekran_{int(time.time())}.png"))

    def fare_tasi(self, x: int, y: int):
        if not self.kuru:
            self.pg.moveTo(x, y)


class Kontrolcu:
    def __init__(self, ayar: dict, eylemci: Eylemci):
        self.eylemci = eylemci
        self.genel = ayar.get("genel", {}) or {}
        self.modlar = ayar["modlar"]
        self.mod_sirasi = list(self.modlar)
        self.mod = ayar.get("baslangic_modu", self.mod_sirasi[0])
        if self.mod not in self.modlar:
            self.mod = self.mod_sirasi[0]

        self.varsayilan_sabit = int(ayar.get("sabit_kare", 8))
        self.varsayilan_bekleme = float(ayar.get("bekleme_saniye", 1.0))
        self.hareketsiz_esik = float(ayar.get("hareketsiz_esik", 0.06))
        # Komut çalıştıktan sonra el bu kadar kare görünmezse kilit açılır (tespit kısa süre kaçarsa tekrar etmesin)
        self.kilit_birakma_kare = int(ayar.get("kilit_birakma_kare", 12))

        fare = ayar.get("fare", {}) or {}
        self.fare_alan = float(fare.get("alan", 0.6))
        self.fare_yumusatma = float(fare.get("yumusatma", 0.35))
        self.yatay_ters = bool(fare.get("yatay_ters", True))
        self.fare_sabit = int(fare.get("sabit_kare", 3))

        kay = ayar.get("kaydirma", {}) or {}
        self.kay_mesafe = float(kay.get("mesafe", 0.22))
        self.kay_sure = float(kay.get("sure", 0.6))
        self.kay_bekleme = float(kay.get("bekleme", 0.8))

        # Durum
        self.gecmis = deque(maxlen=90)   # (zaman, sinif, cx, cy) - cx, cy ham görüntüde 0-1
        self.kilit = None                # bir komut çalışınca, el bırakılana kadar aynı sınıf kilitli
        self.kilit_bos_kare = 0
        self.son_calisma = {}            # (mod, sınıf) -> zaman
        self.son_kaydirma = (-1e9, None)  # (zaman, yön)
        self.surekli_ref = None          # [sınıf, y]
        self.fare_konum = None
        self.duraklatildi = False
        self.olaylar = deque(maxlen=6)   # (zaman, metin, tür) - arayüz için
        self.son_mod_degisim = -1e9

    # ------------------------------------------------------------ yardımcılar
    @property
    def mod_ayar(self) -> dict:
        return self.modlar[self.mod]

    @property
    def mod_adi(self) -> str:
        return str(self.mod_ayar.get("ad", self.mod)).upper()

    @property
    def mod_rengi(self):
        return tuple(self.mod_ayar.get("renk", [0, 200, 0]))

    @property
    def kaydirma_ayar(self):
        return self.mod_ayar.get("kaydirma")

    def aksiyon(self, sinif):
        if sinif is None:
            return None
        return (self.mod_ayar.get("aksiyonlar", {}) or {}).get(sinif) or self.genel.get(sinif)

    def aksiyon_listesi(self):
        """Arayüzdeki komut tablosu için: [(hareket, açıklama), ...]"""
        satirlar = {}
        for sinif, a in self.genel.items():
            satirlar[sinif] = a.get("aciklama", "")
        for sinif, a in (self.mod_ayar.get("aksiyonlar", {}) or {}).items():
            satirlar[sinif] = a.get("aciklama", "")
        liste = list(satirlar.items())
        kay = self.kaydirma_ayar
        if kay:
            liste.append((f"{kay['sinif']} ←", kay.get("sol", {}).get("aciklama", "")))
            liste.append((f"{kay['sinif']} →", kay.get("sag", {}).get("aciklama", "")))
        return liste

    def _olay(self, simdi, metin, tur="komut"):
        self.olaylar.append((simdi, metin, tur))
        print(("[KURU] " if self.eylemci.kuru else "") + metin)

    def _son(self, n):
        return list(self.gecmis)[-n:]

    def _sabit_mi(self, sinif, n) -> bool:
        son = self._son(n)
        return len(son) == n and all(g[1] == sinif for g in son)

    def _hareketsiz_mi(self, n) -> bool:
        son = self._son(n)
        xs = [g[2] for g in son if g[2] is not None]
        ys = [g[3] for g in son if g[3] is not None]
        if len(xs) < n:
            return False
        return (max(xs) - min(xs)) < self.hareketsiz_esik and (max(ys) - min(ys)) < self.hareketsiz_esik

    def _gereken_kare(self, sinif, aksiyon) -> int:
        if "sabit_kare" in aksiyon:
            return int(aksiyon["sabit_kare"])
        n = self.varsayilan_sabit
        kay = self.kaydirma_ayar
        if kay and kay.get("sinif") == sinif:
            n = max(n, 12)  # kaydırılan hareket: hızlı kaldırıp kaydırınca tek seferlik komut çalışmasın
        return n

    def ilerleme(self, sinif) -> float:
        """Mevcut hareketin komuta ne kadar yaklaştığı (0-1); arayüzdeki çubuk için."""
        a = self.aksiyon(sinif)
        if not a or sinif == self.kilit:
            return 0.0
        if a.get("fare") == "hareket" or "surekli" in a:
            n = self.fare_sabit
        else:
            n = self._gereken_kare(sinif, a)
        say = 0
        for g in reversed(self.gecmis):
            if g[1] != sinif:
                break
            say += 1
        return min(1.0, say / n)

    def kaydirma_izi(self):
        """Kaydırma yapılan sınıfın son konumları (arayüzde iz çizmek için)."""
        kay = self.kaydirma_ayar
        if not kay or not self.gecmis:
            return []
        son_zaman = self.gecmis[-1][0]
        iz = []
        for t, s, cx, cy in reversed(self.gecmis):
            if s != kay["sinif"] or son_zaman - t > self.kay_sure:
                break
            iz.append((cx, cy))
        return list(reversed(iz))

    # ------------------------------------------------------------ dış komutlar
    def duraklat_degistir(self, simdi=None):
        simdi = time.time() if simdi is None else simdi
        self.duraklatildi = not self.duraklatildi
        self.gecmis.clear()
        self.fare_konum = None
        self.surekli_ref = None
        self._olay(simdi, "Kontrol DURAKLATILDI" if self.duraklatildi else "Kontrol AKTİF", "bilgi")

    def mod_degistir(self, simdi=None, hedef=None):
        simdi = time.time() if simdi is None else simdi
        if hedef is None:
            i = self.mod_sirasi.index(self.mod)
            hedef = self.mod_sirasi[(i + 1) % len(self.mod_sirasi)]
        self.mod = hedef
        self.son_mod_degisim = simdi
        self.gecmis.clear()
        self.fare_konum = None
        self.surekli_ref = None
        self._olay(simdi, f"MOD: {self.mod_adi}", "mod")

    # ------------------------------------------------------------ ana adım
    def guncelle(self, tespit, kare_boyutu, simdi=None):
        """Her karede çağrılır. tespit: en güvenli Tespit veya None.
        Bir komut çalışırsa kısa bir açıklama döndürür."""
        simdi = time.time() if simdi is None else simdi
        w, h = kare_boyutu
        sinif = tespit.sinif if tespit else None
        cx = ((tespit.x1 + tespit.x2) / 2 / w) if tespit else None
        cy = ((tespit.y1 + tespit.y2) / 2 / h) if tespit else None
        self.gecmis.append((simdi, sinif, cx, cy))

        if self.kilit is not None:
            if sinif == self.kilit:
                self.kilit_bos_kare = 0
            else:
                self.kilit_bos_kare += 1
                if self.kilit_bos_kare >= self.kilit_birakma_kare:
                    self.kilit = None

        aksiyon = self.aksiyon(sinif)
        if not (aksiyon and aksiyon.get("fare") == "hareket"):
            self.fare_konum = None
        if not (aksiyon and "surekli" in aksiyon) or (self.surekli_ref and self.surekli_ref[0] != sinif):
            self.surekli_ref = None
        if sinif is None:
            return None
        if self.duraklatildi and not (aksiyon and aksiyon.get("ozel") == "duraklat"):
            return None

        # 1) Kaydırma (swipe)
        kay = self.kaydirma_ayar
        if kay and sinif == kay.get("sinif"):
            yon = self._kaydirma_algila(sinif, simdi)
            if yon:
                a = kay.get(yon, {})
                self.eylemci.yap(a)
                self.son_kaydirma = (simdi, yon)
                self.gecmis.clear()
                ok = "→" if yon == "sag" else "←"
                self._olay(simdi, f"{sinif} {ok} {a.get('aciklama', yon)}", "kaydirma")
                return f"kaydirma_{yon}"

        if not aksiyon:
            return None

        # 2) Fare hareketi
        if aksiyon.get("fare") == "hareket":
            if self._sabit_mi(sinif, self.fare_sabit):
                self._fareyi_tasi(tespit, w, h)
            return None

        # 3) Sürekli kontrol
        if "surekli" in aksiyon:
            return self._surekli(sinif, cy, aksiyon, simdi)

        # 4) Tek seferlik komut
        if sinif == self.kilit:
            return None
        n = self._gereken_kare(sinif, aksiyon)
        if not self._sabit_mi(sinif, n) or not self._hareketsiz_mi(n):
            return None
        if kay and sinif == kay.get("sinif") and simdi - self.son_kaydirma[0] < self.kay_bekleme + 0.4:
            return None  # kaydırmanın hemen ardından el dururken ek komut çalışmasın
        anahtar = (self.mod, sinif)
        bekleme = float(aksiyon.get("bekleme_saniye", self.varsayilan_bekleme))
        if simdi - self.son_calisma.get(anahtar, -1e9) < bekleme:
            return None
        self._tek_seferlik(sinif, aksiyon, simdi)
        self.son_calisma[anahtar] = simdi
        self.gecmis.clear()
        if not aksiyon.get("tekrar", False):
            self.kilit, self.kilit_bos_kare = sinif, 0
        return sinif

    # ------------------------------------------------------------ iç adımlar
    def _tek_seferlik(self, sinif, aksiyon, simdi):
        ozel = aksiyon.get("ozel")
        if ozel == "mod_degistir":
            self.mod_degistir(simdi)
            return
        if ozel == "duraklat":
            self.duraklat_degistir(simdi)
            return
        self.eylemci.yap(aksiyon)
        self._olay(simdi, f"{sinif} -> {aksiyon.get('aciklama', sinif)}")

    def _kaydirma_algila(self, sinif, simdi):
        """Son 'sure' saniyede el yeterince yana gittiyse 'sag' veya 'sol' döndürür
        (kullanıcının bakış açısından)."""
        if sinif == self.kilit and simdi - self.son_calisma.get((self.mod, sinif), -1e9) < 1.0:
            return None  # az önce aynı hareketle tek seferlik komut çalıştı
        son_t, son_yon = self.son_kaydirma
        if simdi - son_t < self.kay_bekleme:
            return None
        pencere = []
        for t, s, cx, cy in reversed(self.gecmis):
            if s != sinif or simdi - t > self.kay_sure:
                break
            pencere.append((cx, cy))
        if len(pencere) < 3:
            return None
        pencere.reverse()
        x_simdi, y_simdi = pencere[-1]
        xs = [p[0] for p in pencere]
        ys = [p[1] for p in pencere]
        dx_sol = x_simdi - max(xs)   # ham görüntüde sola gidiş (negatif)
        dx_sag = x_simdi - min(xs)   # ham görüntüde sağa gidiş (pozitif)
        dy = max(ys) - min(ys)
        ham_yon = None
        if dx_sag >= self.kay_mesafe and dy < dx_sag:
            ham_yon = "sag"
        elif -dx_sol >= self.kay_mesafe and dy < -dx_sol:
            ham_yon = "sol"
        if ham_yon is None:
            return None
        yon = ham_yon
        if self.yatay_ters:  # kamera görüntüsü aynalı değil: ham sola = kullanıcının sağı
            yon = "sol" if ham_yon == "sag" else "sag"
        # Geri dönüş hareketini (elin başa dönmesi) ters kaydırma sanmasın
        if son_yon and yon != son_yon and simdi - son_t < self.kay_bekleme * 1.8:
            return None
        return yon

    def _surekli(self, sinif, cy, aksiyon, simdi):
        if not self._sabit_mi(sinif, self.fare_sabit):
            return None
        s = aksiyon["surekli"]
        adim = float(s.get("adim", 0.05))
        if self.surekli_ref is None:
            self.surekli_ref = [sinif, cy]
            return None
        fark = self.surekli_ref[1] - cy  # y aşağı doğru artar: pozitif = el yukarı gitti
        if fark >= adim:
            self.surekli_ref[1] -= adim
            self.eylemci.yap(s.get("yukari", {}))
            self._olay(simdi, f"{sinif} ↑ {aksiyon.get('aciklama', '')}", "surekli")
            return f"{sinif}_yukari"
        if fark <= -adim:
            self.surekli_ref[1] += adim
            self.eylemci.yap(s.get("asagi", {}))
            self._olay(simdi, f"{sinif} ↓ {aksiyon.get('aciklama', '')}", "surekli")
            return f"{sinif}_asagi"
        return None

    def _fareyi_tasi(self, tespit, w, h):
        """Elin üst-orta noktasını (işaret parmağının ucu) ekran koordinatına çevirir."""
        nx = (tespit.x1 + tespit.x2) / 2 / w
        ny = tespit.y1 / h
        kenar = (1 - self.fare_alan) / 2
        nx = min(1.0, max(0.0, (nx - kenar) / self.fare_alan))
        ny = min(1.0, max(0.0, (ny - kenar) / self.fare_alan))
        if self.yatay_ters:
            nx = 1 - nx
        W, H = self.eylemci.ekran
        hedef = (nx * (W - 1), ny * (H - 1))
        if self.fare_konum is None:
            self.fare_konum = hedef
        else:
            a = self.fare_yumusatma
            self.fare_konum = (a * hedef[0] + (1 - a) * self.fare_konum[0],
                               a * hedef[1] + (1 - a) * self.fare_konum[1])
        x = int(min(W - 6, max(5, self.fare_konum[0])))  # köşeler acil durdurma; oraya gitme
        y = int(min(H - 6, max(5, self.fare_konum[1])))
        self.eylemci.fare_tasi(x, y)
