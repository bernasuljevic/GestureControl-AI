# El Hareketiyle Bilgisayar Kontrolü

Görüntü İşleme dersi projesi: **Roboflow ile uçtan uca özel veri seti ve model geliştirme**.

Web kamerası el hareketlerini YOLO11 ile tespit eder, tanınan hareket klavye komutuna çevrilir
(slayt ilerletme, ses açma/kısma, oynat/durdur, ekran görüntüsü).

## Roboflow projenin neresinde?

| Konudaki araç | Projede |
|---|---|
| Roboflow Annotate | HaGRID verisi ve kendi fotoğraflarımız tek projede birleşir, kendi fotoğraflarımız burada etiketlenir |
| Roboflow veri artırma | Versiyon oluştururken parlaklık, bulanıklık, döndürme, gürültü |
| YOLOv8/v11 | Veri Roboflow'dan Colab'a çekilir, YOLO11 eğitilir, model Roboflow'a geri yüklenir |
| Roboflow Inference | Canlı demo modeli Roboflow Inference ile çalıştırır (`motor: roboflow`) |

| Hareket | Komut |
|---|---|
| 👍 like | Sesi aç |
| 👎 dislike | Sesi kıs |
| ✋ palm | Oynat / durdur |
| ☝️ one | Önceki slayt |
| ✌️ two_up | Sonraki slayt |
| ✊ fist | Ekran görüntüsü |

## Proje yapısı

```
el-hareketi-kontrol/
├── el_kontrol.py              # canlı demo: kamera -> model -> klavye komutu
├── dedektor.py                # tespit motorları: Roboflow Inference / yerel best.pt
├── foto_cek.py                # kendi veri setimiz için kamerayla fotoğraf çekme
├── config.yaml                # hareket-komut eşlemesi ve ayarlar
├── requirements.txt
├── models/                    # yedek model: Colab'da eğitilen best.pt
├── kendi_veri/                # foto_cek.py çıktıları (Roboflow'a yüklenecek)
├── scripts/hagrid_to_yolo.py  # HaGRID -> YOLO dönüştürücü
└── notebooks/
    ├── 01_hagrid_hazirla.ipynb  # HaGRID alt kümesini indir, dönüştür, zip'le
    └── 02_egitim.ipynb          # Roboflow'dan veriyi çek, YOLO11 eğit, Roboflow'a yükle
```

## Yol haritası

### 1. Kurulum (Windows)

```bash
cd PycharmProjects\el-hareketi-kontrol
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install inference          # Roboflow Inference
```

Roboflow API anahtarını (**Settings → API Keys**) bir kere ortam değişkeni olarak kaydedin,
sonra terminali kapatıp yeniden açın:

```bash
setx ROBOFLOW_API_KEY "anahtariniz"
```

Anahtarı koda veya `config.yaml`'a yazmayın; GitHub'a yüklenirse başkaları kullanabilir.

### 2. Hazır veri: HaGRID
`notebooks/01_hagrid_hazirla.ipynb` dosyasını Google Colab'da açıp **Tümünü çalıştır** deyin.
Notebook HaGRID'in 30 bin görüntülük küçük örneğini (~1 GB) indirir ve her sınıftan 400 görüntü alır.
Sonunda `hagrid_yolo.zip` dosyası iner.

### 3. Kendi verimiz
Her grup üyesi kendi bilgisayarında şunu çalıştırır:

```bash
python foto_cek.py --isim berna
```

`1-6` ile hareketi seçin, `s` ile seri çekime başlayın, elinizi yavaşça hareket ettirin.
Her hareketten 50-100 fotoğraf çekin; farklı ışık, arka plan, mesafe, sol ve sağ el kullanın.
Hiçbir hareket yapmayan el fotoğrafları da (10-20 tane) eklemek yanlış tetiklenmeleri azaltır.
Bunları Roboflow'da etiketsiz bırakın ("null" olarak işaretleyin).

### 4. Roboflow
1. Yeni **Object Detection** projesi açın.
2. `hagrid_yolo.zip` dosyasını yükleyin; etiketler otomatik gelir.
3. `kendi_veri/` içindeki fotoğrafları yükleyip **Annotate** ile kutu çizin.
   Sınıf isimleri birebir: `like, dislike, palm, one, two_up, fist`.
   Hareket yapmayan elleri etiketlemeyin.
4. **Generate → Version**:
   - Ön işleme: Auto-Orient, Resize 640x640.
   - Veri artırma: parlaklık ±25%, bulanıklık 1px, döndürme ±15°, gürültü %2.
   - **Yatay çevirme (flip) EKLEMEYİN.**

### 5. Eğitim
`notebooks/02_egitim.ipynb` dosyasını Colab'da açın (**T4 GPU** seçin).
Roboflow bilgilerinizi girip çalıştırın. Notebook:
- YOLO11n modelini eğitir.
- Modeli Roboflow projenize yükler ve model kimliğini yazdırır (ör. `el-hareketleri/1`). Bunu `config.yaml`'daki `roboflow_model_id` alanına yazın.
- Yedek olarak `best.pt` dosyasını indirir. Bunu `models/` klasörüne koyun.

Notebook'ta `ultralytics==8.3.40` sabitlenmiştir, çünkü Roboflow YOLO11 ağırlıklarını yalnızca bu
sürüm veya daha eskisiyle eğitilmişse kabul ediyor.

### 6. Canlı demo

```bash
python el_kontrol.py --kuru   # önce test: tuşlara basmaz, sadece ekrana yazar
python el_kontrol.py          # gerçek kontrol (Roboflow Inference)
python el_kontrol.py --motor yerel   # internet yoksa best.pt ile
```

İlk çalıştırmada Roboflow modeli indirir, bu biraz sürebilir; sonrasında model bilgisayarda çalışır.
Roboflow başlatılamazsa (internet yok, anahtar yok vb.) program otomatik olarak `models/best.pt`'ye geçer.
Ekranın üstünde hangi motorun çalıştığı yazar.

- `p`: duraklat / devam et.
- `q`: çıkış.
- Acil durdurma: fareyi ekranın sol üst köşesine götürün.
- Ekrandaki yeşil çubuk dolduğunda komut çalışır. Hareket 8 kare boyunca sabit kalmalı ve iki komut arasında en az 1 saniye geçmeli.

Sunum için PowerPoint'i açıp slayt gösterisini başlatın, sonra `two_up` / `one` ile ilerleyin.

## Ayarlar (`config.yaml`)

| Ayar | Ne işe yarar |
|---|---|
| `motor` | `roboflow` (Roboflow Inference) veya `yerel` (best.pt) |
| `roboflow_model_id` | Roboflow'daki model, `proje-adi/versiyon` |
| `guven_esigi` | Yanlış tespitler oluyorsa artırın (0.7), hareket algılanmıyorsa azaltın (0.5) |
| `sabit_kare` | Komut çok kolay tetikleniyorsa artırın |
| `bekleme_saniye` | Art arda komut gidiyorsa artırın |
| `aksiyonlar` | Hareketlere farklı tuş/kısayol atayın, ör. `kisayol: ["alt", "tab"]` |

## Rapor için öneriler

- **Deney 1:** Sadece HaGRID ile eğitilen model ve HaGRID + kendi verimizle eğitilen model.
  İkisini de kendi fotoğraflarımızdan oluşan test setinde ölçün.
- **Deney 2:** Veri artırma uygulanmış ve uygulanmamış model.
- **Deney 3:** YOLO11n ve YOLO11s karşılaştırması (mAP ve laptopta FPS).
- **Deney 4:** Aynı modelin Roboflow Inference ve yerel ultralytics ile FPS karşılaştırması.
- Karışıklık matrisinde en çok karışan hareketleri yorumlayın (ör. `one` ve `two_up`).

## Veri kaynağı ve lisans

- HaGRID: Kapitanov ve ark., *HaGRID – HAnd Gesture Recognition Image Dataset*, WACV 2024.
  [GitHub](https://github.com/hukenovs/hagrid).
- Kullanılan örnek: [cj-mills/hagrid-sample-30k-384p](https://huggingface.co/datasets/cj-mills/hagrid-sample-30k-384p).
- Lisans: CC BY-SA 4.0. Raporda kaynak gösterilmelidir.
