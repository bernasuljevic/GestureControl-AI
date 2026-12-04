// El Arcade - ortak istemci kodu
// Sunucudan (oyun_sunucu.py) WebSocket ile gelen el hareketi verisini oyunlara dağıtır.

const HAREKETLER = {
  like:    { ad: "Başparmak yukarı", emoji: "👍" },
  dislike: { ad: "Başparmak aşağı",  emoji: "👎" },
  palm:    { ad: "Avuç",             emoji: "✋" },
  one:     { ad: "İşaret parmağı",   emoji: "☝️" },
  two_up:  { ad: "İki parmak",       emoji: "✌️" },
  fist:    { ad: "Yumruk",           emoji: "✊" },
};

class El {
  // Olaylar:
  //   "durum"     her karede ham veri
  //   "hareket"   yeni bir hareket başladı (kararlı) -> (sinif)
  //   "birakildi" el indirildi / hareket bitti
  //   "baglanti"  WebSocket bağlandı/koptu -> (true/false)
  constructor() {
    this.durum = null;
    this.bagli = false;
    this.aktif = null;        // şu an yapılan (kararlı) hareket
    this.bosSayac = 0;
    this.dinleyiciler = {};
    this._baglan();
  }
  _baglan() {
    let ws;
    try { ws = new WebSocket(`ws://${location.host}/ws`); } catch (e) { setTimeout(() => this._baglan(), 1500); return; }
    ws.onopen = () => { this.bagli = true; this._yay("baglanti", true); };
    ws.onclose = () => {
      this.bagli = false; this.durum = null; this._yay("baglanti", false);
      setTimeout(() => this._baglan(), 1500);
    };
    ws.onmessage = (e) => {
      const d = JSON.parse(e.data);
      this.durum = d;
      this._yay("durum", d);
      const s = d.stabil;
      if (s) {
        this.bosSayac = 0;
        if (s !== this.aktif) { this.aktif = s; this._yay("hareket", s, d); }
      } else if (++this.bosSayac >= 6 && this.aktif) {  // kısa kaçırmalar hareketi bitirmesin
        this.aktif = null; this._yay("birakildi");
      }
    };
  }
  on(ad, f) { (this.dinleyiciler[ad] ??= []).push(f); return this; }
  _yay(ad, ...a) { (this.dinleyiciler[ad] || []).forEach((f) => f(...a)); }
  get sinif() { return this.aktif; }
  get kutu() { return this.durum && this.durum.el; }
  // Konum için: düşük eşikli takip (yoksa normal tespit)
  get takip() { return this.durum && (this.durum.takip || this.durum.el); }
}

// Bilinçli "aç -> kapa" yumruk hareketini algılar; anlık yanlış "yumruk" tahminlerini yok sayar.
//  - Son 4 karenin en az 3'ünde yumruk
//  - Hemen öncesinde (1 sn içinde) en az 2 karede açık el (☝️ ✋ ✌️ ...)
//  - İki tetikleme arası en az 0.5 sn
class YumrukAlgilayici {
  constructor(el, tetikle) {
    this.kareler = []; this.sonTetik = -9; this.ilerleme = 0;
    el.on("durum", (d) => {
      const t = performance.now() / 1000;
      this.kareler.push({ t, s: d.el ? d.el.sinif : null });
      this.kareler = this.kareler.filter((k) => t - k.t < 1.5);
      const son4 = this.kareler.slice(-4);
      const yumruk = son4.filter((k) => k.s === "fist").length;
      this.ilerleme = Math.min(1, yumruk / 3);
      if (yumruk < 3 || t - this.sonTetik < 0.5) return;
      const ilkYumruk = son4.find((k) => k.s === "fist").t;
      const oncesiAcik = this.kareler.filter((k) => k.t < ilkYumruk && ilkYumruk - k.t < 1.0 && k.s && k.s !== "fist").length;
      if (oncesiAcik >= 2) { this.sonTetik = t; this.kareler = []; this.ilerleme = 0; tetikle(); }
    });
  }
}

// One Euro filtresi: el yavaşken titremeyi bastırır, hızlıyken geride kalmaz.
class OneEuro {
  constructor(minKesim = 1.2, beta = 4, dKesim = 1) { this.minKesim = minKesim; this.beta = beta; this.dKesim = dKesim; this.x = null; this.dx = 0; this.t = null; }
  _a(kesim, dt) { const tau = 1 / (2 * Math.PI * kesim); return 1 / (1 + tau / dt); }
  filtre(x, t) {
    if (this.x === null) { this.x = x; this.t = t; return x; }
    const dt = Math.max(1e-3, t - this.t); this.t = t;
    const ad = this._a(this.dKesim, dt);
    this.dx = ad * ((x - this.x) / dt) + (1 - ad) * this.dx;
    const a = this._a(this.minKesim + this.beta * Math.abs(this.dx), dt);
    this.x = a * x + (1 - a) * this.x;
    return this.x;
  }
}

// Elin konumunu ekran koordinatına çeviren işaretçi.
//  - Tüm hareketlerde elin üst kısmını kullanır (hareket değişince imleç zıplamasın)
//  - Kameranın ortadaki 'alan' kadarlık kısmı tüm ekrana eşlenir (küçük el hareketi = büyük imleç hareketi)
//  - Yalnızca ✊ yapılan karelerde donar (tıklarken nişan kaymasın), el açılınca hemen serbest kalır
//  - Ekran her karede güncellenir (sunucudan veri ~20 Hz gelse de imleç akıcı)
class Isaretci {
  constructor(el, { alan = 0.5, donma = true } = {}) {
    this.el = el; this.alan = alan; this.donma = donma;
    this.fx = new OneEuro(); this.fy = new OneEuro();
    this.hx = 0.5; this.hy = 0.5;   // hedef (filtrelenmiş)
    this.x = 0.5; this.y = 0.5;     // ekranda gösterilen
    this.gorunur = false; this.sonGoruldu = 0; this.donmaBitis = 0;
    el.on("durum", (d) => this._veri(d));
    const ciz = () => {
      this.x += (this.hx - this.x) * 0.55; this.y += (this.hy - this.y) * 0.55;
      requestAnimationFrame(ciz);
    };
    requestAnimationFrame(ciz);
  }
  _veri(d) {
    const k = d.takip || d.el, simdi = performance.now() / 1000;
    if (!k) { if (simdi - this.sonGoruldu > 0.6) this.gorunur = false; return; }
    this.gorunur = true; this.sonGoruldu = simdi;
    if (this.donma && ((d.el && d.el.sinif === "fist") || k.sinif === "fist")) { this.donmaBitis = simdi + 0.15; return; }
    if (simdi < this.donmaBitis) return;
    const kenar = (1 - this.alan) / 2;
    const nx = Math.min(1, Math.max(0, (k.x - kenar) / this.alan));
    const ny = Math.min(1, Math.max(0, (k.y - kenar) / this.alan));  // elin merkezi: hareketten bağımsız, kararlı
    this.hx = this.fx.filtre(nx, simdi); this.hy = this.fy.filtre(ny, simdi);
  }
}

// Sayfada el ile gezinme: ☝️ imleci gezdirir, ✊ altındaki .secilebilir öğeye tıklar.
class ElImleci {
  constructor(el) {
    this.isaretci = new Isaretci(el);
    this.div = document.createElement("div");
    this.div.className = "el-imleci";
    document.body.appendChild(this.div);
    this.uzerinde = null;
    const dongu = () => { this._ciz(); requestAnimationFrame(dongu); };
    requestAnimationFrame(dongu);
    this.yumruk = new YumrukAlgilayici(el, () => this._tikla());
  }
  _ciz() {
    const p = this.isaretci;
    this.div.style.opacity = p.gorunur ? 1 : 0;
    const x = p.x * innerWidth, y = p.y * innerHeight;
    this.div.style.transform = `translate(${x}px, ${y}px)`;
    const hedef = document.elementFromPoint(x, y);
    const secilebilir = hedef && hedef.closest(".secilebilir");
    if (secilebilir !== this.uzerinde) {
      if (this.uzerinde) this.uzerinde.classList.remove("el-uzerinde");
      if (secilebilir) secilebilir.classList.add("el-uzerinde");
      this.uzerinde = secilebilir;
    }
  }
  _tikla() {
    this.div.classList.remove("tik"); void this.div.offsetWidth; this.div.classList.add("tik");
    if (this.uzerinde) this.uzerinde.click();
  }
}

// Köşedeki kamera kutusu: önizleme + algılanan hareket + bağlantı durumu
class KameraKutusu {
  constructor(el, { konum = "sag-alt", kap = null } = {}) {
    const d = document.createElement("div");
    d.className = `kamera-kutusu ${konum}`;
    d.innerHTML = `
      <div class="kk-ust"><span class="kk-nokta"></span><span class="kk-durum">Bağlanıyor…</span></div>
      <img alt="Kamera önizlemesi">
      <div class="kk-hareket"><span class="kk-emoji">·</span><span class="kk-ad">El bekleniyor</span></div>
      <div class="kk-cubuk"><i></i></div>`;
    (kap || document.body).appendChild(d);
    this.d = d;
    const img = d.querySelector("img");
    const yukle = () => { img.src = `/kamera.mjpg?t=${Date.now()}`; };
    img.onerror = () => setTimeout(yukle, 2000);
    yukle();
    el.on("baglanti", (b) => {
      d.classList.toggle("bagli", b);
      d.querySelector(".kk-durum").textContent = b ? "Bağlı" : "Sunucu yok — klavye ile oynayın";
      if (b) yukle();
    });
    el.on("durum", (s) => {
      if (s.hata) { d.querySelector(".kk-durum").textContent = s.hata; return; }
      d.querySelector(".kk-durum").textContent = `${Math.round(s.fps || 0)} FPS · ${s.islem_ms ?? "?"} ms · ${s.motor || ""}`;
      const h = s.el && HAREKETLER[s.el.sinif];
      d.querySelector(".kk-emoji").textContent = h ? h.emoji : "·";
      d.querySelector(".kk-ad").textContent = h ? h.ad : "El yok";
      d.querySelector(".kk-cubuk i").style.width = `${Math.round((s.guven || 0) * 100)}%`;
    });
  }
}

// Tarayıcı belleği bazı ortamlarda kapalı olabilir; hata vermesin
const Bellek = {
  oku(k, v = null) { try { const x = localStorage.getItem(k); return x === null ? v : JSON.parse(x); } catch (e) { return v; } },
  yaz(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* yok say */ } },
};
