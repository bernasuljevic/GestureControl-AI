"""
HaGRID (hagrid-sample-30k-384p) veri setinden seçilen sınıfları alıp
Roboflow'a yüklenebilecek YOLO formatına çevirir.

Kullanım:
    python hagrid_to_yolo.py --girdi hagrid_klasoru --cikti hagrid_yolo \
        --siniflar like dislike palm one two_up fist --sinif_basina 400

Çıktı yapısı (Roboflow'un YOLO yükleme formatı):
    hagrid_yolo/
        data.yaml
        train/images/*.jpg   train/labels/*.txt
        valid/images/*.jpg   valid/labels/*.txt

HaGRID etiket formatı: her görüntü için
    {"bboxes": [[x, y, w, h], ...], "labels": ["like", "no_gesture", ...], ...}
x, y sol üst köşe; hepsi 0-1 arasında normalize.
YOLO formatı: "sinif_id merkez_x merkez_y genislik yukseklik" (0-1 arası).

"no_gesture" kutuları (karedeki ikinci, hareketsiz el) atılır; model bu elleri
arka plan olarak öğrenir. Kendi fotoğraflarınızda da hareketsiz elleri
etiketlemeyin ki veri tutarlı olsun.
"""
import argparse
import json
import random
import shutil
from collections import defaultdict
from pathlib import Path

GORUNTU_UZANTILARI = {".jpg", ".jpeg", ".png"}
VARSAYILAN_SINIFLAR = ["like", "dislike", "palm", "one", "two_up", "fist"]


def goruntuleri_indeksle(kok: Path) -> dict:
    """Klasördeki tüm görüntüleri 'dosya adı (uzantısız) -> yol' olarak indeksler."""
    indeks = {}
    for yol in kok.rglob("*"):
        if yol.suffix.lower() in GORUNTU_UZANTILARI:
            indeks[yol.stem] = yol
    return indeks


def etiketleri_oku(kok: Path) -> dict:
    """Tüm JSON etiket dosyalarını okuyup 'görüntü id -> kayıt' sözlüğü döndürür."""
    kayitlar = {}
    json_dosyalari = list(kok.rglob("*.json"))
    if not json_dosyalari:
        raise SystemExit(f"'{kok}' içinde hiç .json etiket dosyası bulunamadı.")
    for dosya in json_dosyalari:
        try:
            veri = json.loads(dosya.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
        if not isinstance(veri, dict):
            continue
        for goruntu_id, kayit in veri.items():
            if isinstance(kayit, dict) and "bboxes" in kayit and "labels" in kayit:
                kayitlar[goruntu_id] = kayit
    print(f"{len(json_dosyalari)} JSON dosyasından {len(kayitlar)} etiket kaydı okundu.")
    return kayitlar


def yolo_satirlari(kayit: dict, sinif_id: dict) -> list:
    """Bir HaGRID kaydını YOLO etiket satırlarına çevirir."""
    satirlar = []
    for kutu, etiket in zip(kayit["bboxes"], kayit["labels"]):
        if etiket not in sinif_id or len(kutu) != 4:
            continue
        x, y, w, h = (float(v) for v in kutu)
        # sol üst köşe -> merkez, 0-1 aralığına kırp
        x1, y1 = max(0.0, x), max(0.0, y)
        x2, y2 = min(1.0, x + w), min(1.0, y + h)
        if x2 <= x1 or y2 <= y1:
            continue
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        satirlar.append(f"{sinif_id[etiket]} {cx:.6f} {cy:.6f} {x2 - x1:.6f} {y2 - y1:.6f}")
    return satirlar


def ana_sinif(kayit: dict, sinif_id: dict):
    """Görüntünün ait olduğu sınıf (ilk seçili etiket)."""
    for etiket in kayit["labels"]:
        if etiket in sinif_id:
            return etiket
    return None


def main():
    ap = argparse.ArgumentParser(description="HaGRID -> YOLO dönüştürücü")
    ap.add_argument("--girdi", required=True, help="Zip'ten çıkarılmış HaGRID klasörü")
    ap.add_argument("--cikti", default="hagrid_yolo", help="Çıktı klasörü")
    ap.add_argument("--siniflar", nargs="+", default=VARSAYILAN_SINIFLAR)
    ap.add_argument("--sinif_basina", type=int, default=400, help="Her sınıftan alınacak görüntü sayısı")
    ap.add_argument("--valid_orani", type=float, default=0.15)
    ap.add_argument("--tohum", type=int, default=42)
    args = ap.parse_args()

    girdi, cikti = Path(args.girdi), Path(args.cikti)
    sinif_id = {ad: i for i, ad in enumerate(args.siniflar)}

    goruntuler = goruntuleri_indeksle(girdi)
    print(f"{len(goruntuler)} görüntü bulundu.")
    kayitlar = etiketleri_oku(girdi)

    # Görüntüsü olan ve seçili sınıflardan birini içeren kayıtları sınıflara ayır
    sinifa_gore = defaultdict(list)
    for goruntu_id, kayit in kayitlar.items():
        if goruntu_id not in goruntuler:
            continue
        sinif = ana_sinif(kayit, sinif_id)
        if sinif:
            sinifa_gore[sinif].append(goruntu_id)

    eksik = [s for s in args.siniflar if not sinifa_gore.get(s)]
    if eksik:
        print(f"UYARI: Şu sınıflar için hiç görüntü bulunamadı: {eksik}")

    if cikti.exists():
        shutil.rmtree(cikti)
    for bolum in ("train", "valid"):
        (cikti / bolum / "images").mkdir(parents=True)
        (cikti / bolum / "labels").mkdir(parents=True)

    rastgele = random.Random(args.tohum)
    ozet = {}
    for sinif in args.siniflar:
        idler = sorted(sinifa_gore.get(sinif, []))
        rastgele.shuffle(idler)
        secilen = idler[: args.sinif_basina]
        n_valid = max(1, int(len(secilen) * args.valid_orani)) if secilen else 0
        sayac = {"train": 0, "valid": 0}
        for i, goruntu_id in enumerate(secilen):
            satirlar = yolo_satirlari(kayitlar[goruntu_id], sinif_id)
            if not satirlar:
                continue
            bolum = "valid" if i < n_valid else "train"
            kaynak = goruntuler[goruntu_id]
            hedef_ad = f"hagrid_{sinif}_{goruntu_id}"
            shutil.copy2(kaynak, cikti / bolum / "images" / f"{hedef_ad}{kaynak.suffix.lower()}")
            (cikti / bolum / "labels" / f"{hedef_ad}.txt").write_text("\n".join(satirlar) + "\n")
            sayac[bolum] += 1
        ozet[sinif] = sayac

    yaml_satirlari = [
        "train: train/images",
        "val: valid/images",
        f"nc: {len(args.siniflar)}",
        "names: [" + ", ".join(f"'{s}'" for s in args.siniflar) + "]",
    ]
    (cikti / "data.yaml").write_text("\n".join(yaml_satirlari) + "\n")

    print("\nSınıf       train  valid")
    for sinif, s in ozet.items():
        print(f"{sinif:<10} {s['train']:>6} {s['valid']:>6}")
    print(f"\nBitti -> {cikti.resolve()}")


if __name__ == "__main__":
    main()
