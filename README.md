<div align="center">

<img src="docs/banner.png" alt="El Kumanda" width="100%">

<br>

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![YOLO11](https://img.shields.io/badge/YOLO11-Ultralytics-00FFFF?style=for-the-badge&logo=yolo&logoColor=black)
![Roboflow](https://img.shields.io/badge/Roboflow-Annotate%20·%20Train%20·%20Inference-6706CE?style=for-the-badge&logo=roboflow&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-WebSocket-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Windows](https://img.shields.io/badge/Windows-tek%20tık-0078D6?style=for-the-badge&logo=windows&logoColor=white)

### 🎮 Klavye yok, fare yok. Sadece elin var.

Web kameran 6 el hareketini **YOLO11** ile tanır; slayt çevirirsin, fareyi gezdirirsin,<br>
müziği durdurursun, hatta **tenis oynarsın**.

*Görüntü İşleme dersi projesi: Roboflow ile Uçtan Uca Özel Veri Seti ve Model Geliştirme*

[🚀 Oyuna Başla](#-oyuna-başla) ·
[✋ Hareketler](#-hareket-sözlüğü) ·
[🕹️ El Arcade](#️-el-arcade) ·
[🏆 Skor Tablosu](#-skor-tablosu) ·
[⭐ Görevler](#-görevler) ·
[🧠 Nasıl Çalışır](#-nasıl-çalışır)

</div>

---

## 🚀 Oyuna Başla

<table>
<tr>
<td align="center" width="33%">
<h1>1️⃣</h1>
<b>Kur</b><br>
<sub>Projeyi indir, sanal ortamı kur<br>(ayrıntılar <b>Kontrol Paneli</b>'nde)</sub>
</td>
<td align="center" width="33%">
<h1>2️⃣</h1>
<b><code>BASLAT.bat</code>'a çift tıkla</b><br>
<sub>El Kumanda başlatıcısı açılır</sub>
</td>
<td align="center" width="33%">
<h1>3️⃣</h1>
<b>Bir karta tıkla</b><br>
<sub>Isınma Turu ile başla,<br>sonra El Arcade'e geç!</sub>
</td>
</tr>
</table>

<div align="center">
<img src="docs/ekran/baslatici_oyna.png" alt="El Kumanda başlatıcısı" width="85%">
<br><sub><b>El Kumanda</b>: kılavuz, tek tıkla çalıştırma, görevler ve sorun giderme tek pencerede</sub>
</div>

---

## ✋ Hareket Sözlüğü

Model bu 6 hareketi tanır. Her biri, seçtiğin **moda** göre farklı bir süper güç kazanır.

<table>
<tr>
<td align="center"><img src="assets/ikonlar/like_72.png" width="56"><br><b>Like</b><br><sub>Mod değiştir</sub></td>
<td align="center"><img src="assets/ikonlar/dislike_72.png" width="56"><br><b>Dislike</b><br><sub>Geri</sub></td>
<td align="center"><img src="assets/ikonlar/palm_72.png" width="56"><br><b>Palm</b><br><sub>İleri / kaydır</sub></td>
<td align="center"><img src="assets/ikonlar/one_72.png" width="56"><br><b>One</b><br><sub>İşaretçi</sub></td>
<td align="center"><img src="assets/ikonlar/two_up_72.png" width="56"><br><b>Two up</b><br><sub>Kaydır / özel</sub></td>
<td align="center"><img src="assets/ikonlar/fist_72.png" width="56"><br><b>Fist</b><br><sub>Tık / güçlü vuruş</sub></td>
</tr>
</table>

### 🎛️ 4 Mod, 4 Farklı Oyun Tarzı

> 👍 **Başparmağı yarım saniye tut**, sıradaki moda geç.

| Hareket | 📽️ SUNUM | 🖱️ FARE | 🎵 MEDYA | 💻 SİSTEM |
|:--|:--:|:--:|:--:|:--:|
| ✋ Avuç (sabit) | Sonraki slayt | Sağ tık | Oynat / durdur | Masaüstü |
| ✋ ➡️ Sağa savur | Sonraki slayt | Sonraki sekme | 5 sn ileri | Pencere değiştir |
| ✋ ⬅️ Sola savur | Önceki slayt | Önceki sekme | 5 sn geri | Görev görünümü |
| 👎 Başparmak aşağı | Önceki slayt | Geri git | Önceki parça | Ekran görüntüsü |
| ☝️ İşaret parmağı | İşaretçi | Fareyi gezdir | Ses ↕️ | Fareyi gezdir |
| ✌️ İki parmak | Lazer | Sayfa kaydır ↕️ | Sonraki parça | Terminal aç |
| ✊ Yumruk | Ekranı karart | Sol tık | Sesi kapat | Sol tık |

<details>
<summary><b>🔒 Neden yanlışlıkla komut çalışmıyor?</b></summary>

<br>

- **Sabitlik:** Komut için el birkaç kare boyunca aynı hareketi yapmalı ve sabit durmalı. Ekrandaki çubuk dolunca komut çalışır.
- **Kilit:** Bir komut, el indirilip tekrar yapılana kadar yalnızca **bir kez** çalışır.
- **Akıllı kaydırma:** Elin geri dönüşü ters kaydırma sayılmaz.
- **Sınıfa özel eşik:** Arka planla en çok karışan ☝️ için daha sıkı güven eşiği (0.7) var.
- **Acil fren:** Fareyi ekranın sol üst köşesine götürmek her şeyi durdurur.

</details>

---

## 🕹️ El Arcade

Tarayıcıda çalışan, **sadece elinle** oynanan 3 oyun. Python kamerayı ve modeli çalıştırır, el bilgisi WebSocket ile anında oyuna akar.

<div align="center">
<img src="docs/ekran/menu.png" alt="El Arcade menüsü" width="85%">
</div>

<br>

<table>
<tr>
<td width="33%" align="center">
<img src="docs/ekran/balon.png" alt="Balon Avı"><br>
<h3>🎈 Balon Avı</h3>
<sub>☝️ nişan al · ✊ patlat<br>60 saniye, kombo, altın balon, bomba!</sub>
</td>
<td width="33%" align="center">
<img src="docs/ekran/macera1.png" alt="Robo'nun Macerası"><br>
<h3>🤖 Robo'nun Macerası</h3>
<sub>El sağda/solda: yürü · ✋ zıpla · ✊ dur<br>2 bölüm, paralar, düşmanlar</sub>
</td>
<td width="33%" align="center">
<img src="docs/ekran/tenis.png" alt="El Tenisi"><br>
<h3>🎾 El Tenisi</h3>
<sub>Açık elle raketi gezdir · vurmadan önce ✊ sık: <b>SMAÇ!</b><br>Robo'ya karşı 3 oyun</sub>
</td>
</tr>
</table>

```powershell
oyun_baslat.bat        # ya da: python oyun_sunucu.py
```

> 💡 Kamera yoksa oyunlar klavye ve fareyle de oynanır. Oyun sırasında model emin olamadığı kareleri yine kaydeder.

---

## 🏆 Skor Tablosu

<table>
<tr>
<td align="center" width="25%">
<h2>🎯 0.99</h2>
<b>mAP50</b><br><sub>doğrulama seti</sub>
</td>
<td align="center" width="25%">
<h2>✅ %100</h2>
<b>Komut başarısı</b><br><sub>gerçek dünya testi</sub>
</td>
<td align="center" width="25%">
<h2>📸 %83.9</h2>
<b>Kare doğruluğu</b><br><sub>2.341 kare, ışık + mesafe</sub>
</td>
<td align="center" width="25%">
<h2>⚡ 33.9</h2>
<b>FPS</b><br><sub>Roboflow Inference, CPU</sub>
</td>
</tr>
</table>

### 🥇 Hareket Liderlik Tablosu (gerçek dünya, kare doğruluğu)

| Sıra | Hareket | Doğruluk | |
|:--:|:--|--:|:--|
| 🥇 | ✋ Palm | %95.2 | `███████████████████▌` |
| 🥈 | 👍 Like | %94.6 | `██████████████████▉ ` |
| 🥉 | 👎 Dislike | %93.2 | `██████████████████▋ ` |
| 4 | ☝️ One | %84.6 | `████████████████▉   ` |
| 5 | ✊ Fist | %73.4 | `██████████████▋     ` |
| 6 | ✌️ Two up | %62.1 | `████████████▍       ` |

> Her harekette **komut başarısı %100**: kare kare tanıma kusursuz olmasa da sabitlik kuralı sayesinde komutlar doğru çalıştı.

### 🧪 Deney Arenası

| Deney | Ne değişti? | Doğrulama mAP50-95 | Kendi fotoğraflarımız mAP50-95 | Hız (T4) |
|:--|:--|:--:|:--:|:--:|
| E1 · Temel | HaGRID + kendi veri, augmentation açık, YOLO11n | 0.855 | 0.667 | 4.0 ms |
| E2 · Sadece HaGRID | Kendi fotoğraflarımız yok | 0.856 | 0.571 📉 | 4.0 ms |
| E3 · Augmentation yok | Veri artırma kapalı | 0.818 📉 | 0.620 | 4.0 ms |
| E4 · Büyük model 👑 | YOLO11s | **0.870** | **0.714** | 10.4 ms |

**Ne öğrendik?** Kendi fotoğraflarımızı eklemek, modelin gerçek kullanıcıdaki başarısını **0.571 → 0.667** çıkardı. Augmentation kapatılınca her şey düştü. Büyük model biraz daha iyi ama 2.5 kat yavaş; canlı demo için küçük model seçildi.

<details>
<summary><b>📊 Grafikler</b></summary>

<br>

<div align="center">
<img src="sonuclar/deneyler/deney_karsilastirma.png" width="85%"><br><br>
<img src="sonuclar/gercek_test/kosullara_gore_basari.png" width="85%"><br><br>
<img src="sonuclar/gercek_test/karisiklik_matrisi.png" width="60%">
</div>

</details>

<details>
<summary><b>⏱️ Hız yarışı</b></summary>

<br>

| Yöntem | Ortalama | FPS |
|:--|--:|--:|
| 🥇 Roboflow Inference | 29.5 ms | 33.9 |
| 🥈 Yerel model (best.pt) | 33.6 ms | 29.7 |
| 🔥 Isı haritası (EigenCAM) | 148.9 ms | 6.7 |

</details>

---

## ⭐ Görevler

Başlatıcıdaki **GÖREVLER** sekmesi seni adım adım uzman yapar. Hepsini topla! 🏅

<div align="center">
<img src="docs/ekran/baslatici_gorevler.png" alt="Görevler" width="80%">
</div>

- [ ] 🔥 **Isınma Turu:** Kameraya 6 hareketin hepsini göster
- [ ] 🖥️ **Sunum Ustası:** Bir sunumu baştan sona elinle yönet
- [ ] 🎈 **Balon Avcısı:** Balon Avı'nda 200 puanı geç
- [ ] 🤖 **Robo'nun Yolu:** Robo'nun Macerası'nda 1. bölümü bitir
- [ ] 🎾 **Tenis Şampiyonu:** El Tenisi'nde Robo'yu bir maçta yen
- [ ] 🔬 **Bilim İnsanı:** Modeli farklı ışık ve mesafede test et
- [ ] 🧠 **Model Eğitmeni:** Zorlandığı kareleri Roboflow'a gönder
- [ ] 📊 **Raporcu:** Hız ölçümü ve ısı haritalarını çıkar

---

## 🧠 Nasıl Çalışır

```mermaid
flowchart LR
    A["📷 Kendi fotoğraflarımız<br/>+ HaGRID"] --> B["🏷️ Roboflow<br/>Annotate"]
    B --> C["🎨 Roboflow<br/>Augmentation"]
    C --> D["🏋️ YOLO11 eğitimi<br/>(Colab)"]
    D --> E["☁️ Roboflow'a<br/>deploy"]
    E --> F["⚡ Roboflow<br/>Inference"]
    F --> G{"🎮 Ne yapalım?"}
    G --> H["🖥️ Bilgisayar kontrolü<br/>4 mod"]
    G --> I["🕹️ El Arcade<br/>3 oyun"]
    H -. "🤔 emin olamadığı kareler" .-> J["🔁 Aktif öğrenme"]
    I -.-> J
    J -. "yeniden etiketle" .-> B
```

| Roboflow aracı | Projede ne iş yapıyor? |
|:--|:--|
| 🏷️ **Annotate** | HaGRID ve kendi fotoğraflarımız tek projede birleşti, kendi fotoğraflarımız burada etiketlendi |
| 🎨 **Augmentation** | Döndürme, parlaklık, pozlama, bulanıklık, gürültü |
| 🏋️ **YOLOv8/v11** | Veri Colab'a çekildi, YOLO11 eğitildi, model Roboflow'a geri yüklendi |
| ⚡ **Inference** | Canlı demo modeli Roboflow Inference ile çalıştırıyor |
| 🔁 **Aktif öğrenme** | Belirsiz kareler, modelin tahminleriyle birlikte Roboflow'a geri gönderiliyor |

**🔥 Model nereye bakıyor?** Canlı demoda `h` tuşu EigenCAM ısı haritasını açar: modelin karar verirken elin hangi bölgesine odaklandığı renkli olarak görünür.

---

## 🛠️ Kontrol Paneli

<details>
<summary><b>📦 Kurulum ayrıntıları</b></summary>

<br>

```powershell
git clone https://github.com/bernasuljevic/GestureControl-AI.git
cd GestureControl-AI
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r requirements.txt
setx ROBOFLOW_API_KEY "private_api_key"     # sonra terminali kapatıp açın
```

> ⚠️ Roboflow'un **Private API Key**'ini kullanın (`rf_` ile başlayan publishable key 401 hatası verir). Anahtarı koda veya `config.yaml`'a yazmayın.

Aktif öğrenme yüklemesi için Roboflow SDK'sı gerekir. Bu paket pencere açamayan OpenCV sürümünü kurduğu için ardından pencereli sürümü geri yükleyin:

```powershell
.\venv\Scripts\python.exe -m pip install roboflow
.\venv\Scripts\python.exe -m pip install --force-reinstall --no-deps opencv-python
```

Bir sorun olursa başlatıcının **YARDIM** sekmesindeki onarım butonları çoğu şeyi tek tıkla düzeltir.

</details>

<details>
<summary><b>⌨️ Tek tıkla çalıştırma ve komut satırı</b></summary>

<br>

| Dosya | Ne yapar? |
|:--|:--|
| `BASLAT.bat` | El Kumanda başlatıcısı (önerilen) |
| `sunum_baslat.bat` | Canlı kontrol, sunum modunda |
| `oyun_baslat.bat` | El Arcade |
| `test_kuru.bat` | Kuru test: hiçbir şeye basmaz, sadece gösterir |
| `rapor_olcumleri.bat` | Hız ölçümü, ısı haritaları ve analiz |

```powershell
python el_kontrol.py --kuru          # test: hiçbir şeye basmaz
python el_kontrol.py                 # gerçek kontrol
python el_kontrol.py --mod medya     # belirli modla başla
python el_kontrol.py --motor yerel   # internet yoksa
```

| Tuş | İşlev |
|:--:|:--|
| `m` | Sonraki mod |
| `p` | Duraklat / devam |
| `s` | Bu kareyi aktif öğrenme için kaydet |
| `h` | Isı haritası aç / kapa |
| `q` | Çıkış |

</details>

<details>
<summary><b>🔁 Aktif öğrenme döngüsü</b></summary>

<br>

1. `el_kontrol.py` çalışırken model kararsız kaldığında kare `aktif_ogrenme/` klasörüne kaydedilir. Model yanlış yaptığında `s` ile sen de kaydedebilirsin.
2. `python roboflow_yukle.py --on_etiket`: kareler, modelin tahmin ettiği kutularla birlikte Roboflow'a gider.
3. Roboflow'da **Annotate**'te kutuları kontrol et, veri setine ekle, yeni versiyon oluştur.
4. `02_egitim.ipynb`'de `VERSIYON = 2` yapıp tekrar eğit. `config.yaml`'da `roboflow_model_id: gesturecontrol-ai/2`.

Arkadaşların fotoğraflarını da aynı scriptle yükleyebilirsin:
`python roboflow_yukle.py --klasor kendi_veri --etiket kendi --batch arkadaslar`

</details>

<details>
<summary><b>📏 Rapor için ölçümler</b></summary>

<br>

| Ne | Nasıl | Çıktı |
|:--|:--|:--|
| Karşılaştırma deneyleri | `notebooks/03_deneyler.ipynb` (Colab) | `sonuclar/deneyler/` |
| Gerçek dünya testi | `python gercek_test.py --kisi berna --isik aydinlik --mesafe 1m` | `sonuclar/gercek_test/olcumler.csv` |
| Gerçek dünya analizi | `python analiz.py` | `ozet.md`, `karisiklik_matrisi.png`, `kosullara_gore_basari.png` |
| Hız | `python benchmark.py --isi` | `sonuclar/benchmark.csv` |
| Isı haritaları | `python isi_haritasi.py` | `sonuclar/isi_haritalari/` |

Önerilen test planı: 4-5 kişi × {aydınlık, loş} × {1 m, 2 m}, her oturum yaklaşık 1 dakika.

</details>

<details>
<summary><b>⚙️ Ayarlar (<code>config.yaml</code>)</b></summary>

<br>

| Ayar | Ne işe yarar? |
|:--|:--|
| `guven_esigi`, `sinif_esikleri` | Yanlış tespit varsa artırın; `one` arka planla karıştığı için daha sıkı |
| `min_kutu_orani` | Uzaktaki küçük elleri ve gürültüyü yok sayar |
| `sabit_kare`, `hareketsiz_esik` | Komutun ne kadar kolay tetikleneceği |
| `kaydirma` | Kaydırma mesafesi ve süresi |
| `fare` | Fare alanı, yumuşatma, yön |
| `aktif_ogrenme` | Belirsiz kare kaydı |
| `modlar` | Her modun hareket-komut eşlemesi |
| `arayuz_yukseklik` | Pencere boyutu |

</details>

<details>
<summary><b>🗂️ Proje yapısı</b></summary>

<br>

```
GestureControl-AI/
├── BASLAT.bat / baslatici.pyw  # 🎮 El Kumanda başlatıcısı
├── *.bat                       # tek tıkla çalıştırma kısayolları
├── el_kontrol.py               # canlı kontrol
├── oyun_sunucu.py              # El Arcade: FastAPI + WebSocket sunucusu
├── oyun/                       # menü, Balon Avı, Robo'nun Macerası, El Tenisi
├── kontrol.py                  # modlar, kaydırma, sürekli kontrol, fare
├── arayuz.py                   # canlı arayüz
├── dedektor.py                 # Roboflow Inference / yerel model
├── dogruluk.py                 # sınıf eşikleri, aktif öğrenme kaydı
├── isi_haritasi.py             # EigenCAM ısı haritası
├── roboflow_yukle.py           # Roboflow'a (ön etiketli) yükleme
├── gercek_test.py / analiz.py  # gerçek dünya testi ve analizi
├── benchmark.py                # hız ölçümü
├── foto_cek.py                 # veri seti için fotoğraf çekme
├── config.yaml                 # tüm ayarlar
├── assets/ikonlar/             # başlatıcı simgeleri
├── docs/                       # README görselleri
├── sonuclar/                   # deney, test, benchmark çıktıları
├── scripts/hagrid_to_yolo.py
└── notebooks/                  # 01 HaGRID hazırlama · 02 eğitim · 03 deneyler
```

</details>

---

## 📚 Kaynaklar

- **HaGRID:** Kapitanov ve ark., *HaGRID: HAnd Gesture Recognition Image Dataset*, WACV 2024. [GitHub](https://github.com/hukenovs/hagrid) · kullanılan örnek: [cj-mills/hagrid-sample-30k-384p](https://huggingface.co/datasets/cj-mills/hagrid-sample-30k-384p) (CC BY-SA 4.0)
- **EigenCAM:** Muhammad & Yeasin, *Eigen-CAM: Class Activation Map using Principal Components*, IJCNN 2020
- **Simgeler:** [Noto Color Emoji](https://github.com/googlefonts/noto-emoji) (Apache 2.0)

<div align="center">

<br>

**Elini kaldır, oyunu başlat.** ✋🎮

</div>
