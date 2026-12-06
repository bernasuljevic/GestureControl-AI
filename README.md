# GestureControl-AI: El Hareketiyle Bilgisayar Kontrolü

Görüntü İşleme dersi projesi: **Roboflow ile uçtan uca özel veri seti ve model geliştirme**.

Web kamerası el hareketlerini YOLO11 ile tespit eder; tanınan hareketle bilgisayar kontrol edilir.
Aynı 6 hareket 4 farklı modda farklı işler yapar (sunum, fare, medya, sistem). El sağa/sola savrulunca
kaydırma, yukarı/aşağı gidince ses ve sayfa kontrolü yapılır. Model emin olamadığı kareleri kendisi toplar
(aktif öğrenme), bunlar Roboflow'a yüklenip model yeniden eğitilir.

## Hızlı başlangıç

**`BASLAT.bat` dosyasına çift tıklayın.** Açılan başlatıcıda kullanım kılavuzu (başlarken, hareketler ve modlar,
oyunlar, testler, sorun giderme) ve tek tıkla çalıştırma butonları bulunur: Sunum Modu, El Arcade, Kuru Test,
Rapor Ölçümleri, Gerçek Dünya Testi, Fotoğraf Çek, Roboflow'a Yükle. Alt çubuk kurulum durumunu gösterir;
eksik paket varsa **Paketleri Kur / Onar** ile tek tıkla kurulur.

## Roboflow projenin neresinde?

| Konudaki araç | Projede |
|---|---|
| Roboflow Annotate | HaGRID verisi ve kendi fotoğraflarımız tek projede birleşir; kendi fotoğraflarımız burada etiketlenir |
| Roboflow veri artırma | Versiyon oluştururken döndürme, parlaklık, pozlama, bulanıklık, gürültü |
| YOLOv8/v11 | Veri Roboflow'dan Colab'a çekilir, YOLO11 eğitilir, model Roboflow'a geri yüklenir |
| Roboflow Inference | Canlı demo modeli Roboflow Inference ile çalıştırır (`motor: roboflow`) |
| Aktif öğrenme döngüsü | Belirsiz kareler `roboflow_yukle.py` ile model tahminleriyle birlikte Roboflow'a geri gönderilir |

## Modlar ve hareketler

👍 **Başparmak yukarı**'yı yarım saniye tutunca (veya klavyeden `m`) sonraki moda geçilir.

| Hareket | SUNUM | FARE | MEDYA | SİSTEM |
|---|---|---|---|---|
| ✋ Avuç (sabit) | Sonraki slayt | Sağ tık | Oynat / durdur | Masaüstünü göster |
| ✋ Avuç → kaydır | Sonraki slayt | Sonraki sekme | 5 sn ileri | Pencere değiştir |
| ✋ Avuç ← kaydır | Önceki slayt | Önceki sekme | 5 sn geri | Görev görünümü |
| 👎 Başparmak aşağı | Önceki slayt | Geri git | Önceki parça | Ekran görüntüsü |
| ☝️ İşaret parmağı | İşaretçiyi gezdir | Fareyi gezdir | Ses (el ↑↓) | Fareyi gezdir |
| ✌️ İki parmak | Lazer işaretçi | Sayfa kaydır (el ↑↓) | Sonraki parça | Terminal aç |
| ✊ Yumruk | Ekranı karart | Sol tık | Sesi kapat | Sol tık |

Hepsi `config.yaml`'dan değiştirilebilir.

## Proje yapısı

```
GestureControl-AI/
├── el_kontrol.py              # canlı demo
├── oyun_sunucu.py             # El Arcade: FastAPI + WebSocket oyun sunucusu
├── oyun/                      # oyun sayfaları (menü, Balon Avı, Robo'nun Macerası)
├── kontrol.py                 # kontrol motoru: modlar, kaydırma, sürekli kontrol, fare
├── arayuz.py                  # canlı arayüz: mod rozeti, yan panel, iz, animasyonlar
├── dedektor.py                # tespit motorları: Roboflow Inference / yerel best.pt
├── dogruluk.py                # sınıf eşikleri, kutu filtresi, aktif öğrenme kaydı
├── isi_haritasi.py            # EigenCAM: modelin nereye baktığı (canlı 'h' + rapor için toplu)
├── roboflow_yukle.py          # görüntüleri (ön etiketli) Roboflow'a yükleme
├── gercek_test.py             # yönlendirmeli gerçek dünya testi (kişi / ışık / mesafe)
├── analiz.py                  # gerçek dünya testi tabloları ve grafikleri
├── benchmark.py               # hız ölçümü: Roboflow Inference vs yerel model
├── foto_cek.py                # kendi veri setimiz için kamerayla fotoğraf çekme
├── config.yaml                # tüm ayarlar ve hareket-komut eşlemesi
├── models/best.pt             # yerel/yedek model
├── kendi_veri/                # foto_cek.py çıktıları
├── aktif_ogrenme/             # modelin emin olamadığı kareler
├── sonuclar/                  # eğitim, test, ısı haritası, benchmark çıktıları
├── scripts/hagrid_to_yolo.py
└── notebooks/
    ├── 01_hagrid_hazirla.ipynb  # HaGRID alt kümesi -> Roboflow
    ├── 02_egitim.ipynb          # YOLO11 eğitimi -> Roboflow'a yükleme
    └── 03_deneyler.ipynb        # karşılaştırma deneyleri (Drive'a kaydeder)
```

## Kurulum (Windows)

```powershell
cd C:\Users\<kullanici>\PycharmProjects\GestureControl-AI
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
setx ROBOFLOW_API_KEY "private_api_key"     # sonra terminali kapatıp açın
```

Aktif öğrenme yüklemesi (`roboflow_yukle.py`) için Roboflow SDK'sı gerekir. Bu paket pencere açamayan
OpenCV sürümünü de kurduğu için hemen ardından pencereli sürümü geri yükleyin:

```powershell
pip install roboflow
pip install --force-reinstall --no-deps opencv-python
```

Anahtarı koda veya `config.yaml`'a yazmayın.

## Canlı demo

```powershell
python el_kontrol.py --kuru          # test: hiçbir şeye basmaz
python el_kontrol.py                 # gerçek kontrol
python el_kontrol.py --mod medya     # belirli modla başla
python el_kontrol.py --motor yerel   # internet yoksa
```

| Tuş | İşlev |
|---|---|
| `m` | Sonraki mod |
| `p` | Duraklat / devam |
| `s` | Bu kareyi aktif öğrenme için kaydet (model yanlış yaptığında) |
| `h` | Isı haritası aç / kapa |
| `q` | Çıkış |

Acil durdurma: fareyi ekranın sol üst köşesine götürün.

**Komut kuralları:** Tek seferlik komutlar için el birkaç kare boyunca aynı hareketi yapmalı ve **sabit**
durmalı (sağdaki çubuk dolunca çalışır). Bir komut, el indirilip tekrar yapılana kadar bir kez çalışır.
Kaydırma için avucu hızla yana savurun; elin geri dönüşü ters kaydırma sayılmaz.

## El Arcade: el hareketiyle oyun platformu

```powershell
python oyun_sunucu.py
```

Tarayıcı kendiliğinden `http://localhost:8000` adresini açar. Python tarafı kamerayı ve modeli çalıştırır,
FastAPI sunucusu hareket adını, güveni ve elin konumunu **WebSocket** ile tarayıcıya anlık gönderir.

| Oyun | Kontroller |
|---|---|
| Menü | ☝️ imleci gezdir, ✊ seç |
| Balon Avı | ☝️ nişan al, ✊ patlat; 60 saniye, kombo, altın balon, bomba |
| Robo'nun Macerası (2 bölüm) | Elin kameranın sağında/solunda: yürü · ✋ zıpla · ✊ dur · 👍 duraklat |
| El Tenisi | Açık elle raketi gezdir · topa vurmadan hemen önce ✊ sık: güçlü vuruş · ✋ servis; 3 oyunu alan kazanır |

Kamera yoksa oyunlar klavye/fare ile de oynanır. Oyun sırasında aktif öğrenme kareleri yine kaydedilir.
Mimari: `kamera → YOLO (dedektor.py) → FastAPI (/ws WebSocket, /kamera.mjpg) → tarayıcı (Canvas oyunları)`.

## Aktif öğrenme döngüsü

1. `el_kontrol.py` çalışırken model kararsız kaldığında kare `aktif_ogrenme/` klasörüne kaydedilir
   (panelde sayaç görünür). Model yanlış yaptığında `s` ile siz de kaydedebilirsiniz.
2. `python roboflow_yukle.py --on_etiket` → kareler, modelin tahmin ettiği kutularla birlikte Roboflow'a gider.
3. Roboflow'da **Annotate**'te kutuları kontrol edip düzeltin, veri setine ekleyin, yeni versiyon oluşturun.
4. `02_egitim.ipynb`'de `VERSIYON = 2` yapıp tekrar eğitin. `config.yaml`'da `roboflow_model_id: gesturecontrol-ai/2`.

Arkadaşların fotoğraflarını da aynı scriptle yükleyebilirsiniz:
`python roboflow_yukle.py --klasor kendi_veri --etiket kendi --batch arkadaslar`

## Rapor için ölçümler

| Ne | Nasıl | Çıktı |
|---|---|---|
| Karşılaştırma deneyleri | `notebooks/03_deneyler.ipynb` (Colab) | Drive: `deney_sonuclari.csv`, `deney_karsilastirma.png` |
| Gerçek dünya testi | `python gercek_test.py --kisi berna --isik aydinlik --mesafe 1m` (her koşul için) | `sonuclar/gercek_test/olcumler.csv` |
| Gerçek dünya analizi | `python analiz.py` | `ozet.md`, `karisiklik_matrisi.png`, `kosullara_gore_basari.png` |
| Hız | `python benchmark.py --isi` | `sonuclar/benchmark.csv` |
| Isı haritaları | `python isi_haritasi.py` | `sonuclar/isi_haritalari/` |
| Eğitim grafikleri | `02_egitim.ipynb` çıktısı | `sonuclar/runs/detect/el_hareketi_y11n/` |

**Önerilen gerçek dünya test planı:** 4-5 kişi × {aydınlık, loş} × {1 m, 2 m}. Her oturum ~1 dakika.

## Ayarlar (`config.yaml`)

| Ayar | Ne işe yarar |
|---|---|
| `guven_esigi`, `sinif_esikleri` | Yanlış tespit varsa artırın; `one` arka planla karıştığı için daha sıkı |
| `min_kutu_orani` | Uzaktaki küçük elleri / gürültüyü yok sayar |
| `sabit_kare`, `hareketsiz_esik` | Komutun ne kadar kolay tetikleneceği |
| `kaydirma` | Kaydırma mesafesi ve süresi |
| `fare` | Fare alanı, yumuşatma, yön |
| `aktif_ogrenme` | Belirsiz kare kaydı |
| `modlar` | Her modun hareket-komut eşlemesi (`tus`, `kisayol`, `komut`, `fare`, `kaydir`, `surekli`, `ozel`) |
| `arayuz_yukseklik` | Pencere boyutu |

## Veri kaynağı ve lisans

- HaGRID: Kapitanov ve ark., *HaGRID – HAnd Gesture Recognition Image Dataset*, WACV 2024.
  [GitHub](https://github.com/hukenovs/hagrid).
- Kullanılan örnek: [cj-mills/hagrid-sample-30k-384p](https://huggingface.co/datasets/cj-mills/hagrid-sample-30k-384p).
- Lisans: CC BY-SA 4.0. Raporda kaynak gösterilmelidir.
- EigenCAM: Muhammad & Yeasin, *Eigen-CAM: Class Activation Map using Principal Components*, IJCNN 2020.
