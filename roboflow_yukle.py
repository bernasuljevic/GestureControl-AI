"""
Klasördeki görüntüleri Roboflow projesine yükler (sürükle-bırak yerine).

Aktif öğrenme döngüsü:
  1) el_kontrol.py çalışırken model emin olamadığı kareleri aktif_ogrenme/ klasörüne kaydeder
     (veya siz 's' tuşuyla kaydedersiniz).
  2) Bu script onları Roboflow'a yükler. --on_etiket ile yerel model kutuları önceden çizer;
     Roboflow'da sadece kontrol edip düzeltirsiniz.
  3) Roboflow'da yeni versiyon oluşturup 02_egitim.ipynb ile tekrar eğitirsiniz.

Örnekler:
    python roboflow_yukle.py                                   # aktif_ogrenme/ klasörü
    python roboflow_yukle.py --on_etiket                       # model tahminleriyle birlikte
    python roboflow_yukle.py --klasor kendi_veri --etiket kendi --batch arkadaslar
    python roboflow_yukle.py --deneme                          # sadece listeler, yüklemez

ROBOFLOW_API_KEY ortam değişkeni gerekir.
"""
import argparse
import os
import tempfile
from datetime import datetime
from pathlib import Path

import yaml

PROJE = Path(__file__).resolve().parent
UZANTILAR = {".jpg", ".jpeg", ".png"}


def tahmin_etiketi_yaz(model, goruntu: Path, klasor: Path, esik: float):
    """Yerel modelin tahminini YOLO formatında .txt olarak yazar."""
    sonuc = model(str(goruntu), conf=esik, verbose=False)[0]
    satirlar = []
    if sonuc.boxes is not None:
        for (cx, cy, w, h), sinif in zip(sonuc.boxes.xywhn.tolist(), sonuc.boxes.cls.tolist()):
            satirlar.append(f"{int(sinif)} {cx:.6f} {cy:.6f} {w:.6f} {h:.6f}")
    yol = klasor / f"{goruntu.stem}.txt"
    yol.write_text("\n".join(satirlar) + ("\n" if satirlar else ""))
    return yol, len(satirlar)


def main():
    ap = argparse.ArgumentParser(description="Görüntüleri Roboflow'a yükle")
    ap.add_argument("--klasor", default="aktif_ogrenme")
    ap.add_argument("--etiket", default="aktif-ogrenme", help="Roboflow'daki etiket (tag)")
    ap.add_argument("--batch", default=None, help="Roboflow batch adı")
    ap.add_argument("--split", default="train", choices=["train", "valid", "test"])
    ap.add_argument("--on_etiket", action="store_true", help="Yerel model tahminlerini ön etiket olarak yükle")
    ap.add_argument("--esik", type=float, default=0.3, help="Ön etiket için güven eşiği")
    ap.add_argument("--deneme", action="store_true", help="Yüklemeden sadece listele")
    args = ap.parse_args()

    ayar = yaml.safe_load(open(PROJE / "config.yaml", encoding="utf-8"))
    klasor = (PROJE / args.klasor) if not Path(args.klasor).is_absolute() else Path(args.klasor)
    goruntuler = sorted(p for p in klasor.rglob("*") if p.suffix.lower() in UZANTILAR)
    if not goruntuler:
        raise SystemExit(f"'{klasor}' içinde görüntü yok.")
    batch = args.batch or f"{args.etiket}-{datetime.now():%Y%m%d-%H%M}"
    print(f"{len(goruntuler)} görüntü -> {ayar['roboflow_workspace']}/{ayar['roboflow_proje']} "
          f"(batch: {batch}, etiket: {args.etiket}, ön etiket: {'evet' if args.on_etiket else 'hayır'})")
    if args.deneme:
        for g in goruntuler[:20]:
            print("  ", g.relative_to(klasor))
        return

    api_key = os.environ.get("ROBOFLOW_API_KEY")
    if not api_key:
        raise SystemExit("ROBOFLOW_API_KEY ortam değişkeni tanımlı değil.")
    from roboflow import Roboflow
    proje = Roboflow(api_key=api_key).workspace(ayar["roboflow_workspace"]).project(ayar["roboflow_proje"])

    model = gecici = labelmap = None
    if args.on_etiket:
        from ultralytics import YOLO
        model = YOLO(str(PROJE / ayar["model"]))
        gecici = Path(tempfile.mkdtemp(prefix="on_etiket_"))
        labelmap = gecici / "labelmap.txt"
        labelmap.write_text("\n".join(model.names[i] for i in sorted(model.names)) + "\n")

    basarili = 0
    for i, g in enumerate(goruntuler, 1):
        try:
            if model is not None:
                txt, n = tahmin_etiketi_yaz(model, g, gecici, args.esik)
                proje.single_upload(image_path=str(g), annotation_path=str(txt),
                                    annotation_labelmap=str(labelmap), split=args.split,
                                    batch_name=batch, tag_names=[args.etiket], is_prediction=True)
            else:
                proje.upload(image_path=str(g), split=args.split, batch_name=batch, tag_names=[args.etiket])
            basarili += 1
            print(f"[{i}/{len(goruntuler)}] {g.name}")
        except Exception as hata:  # tek bir dosya hatası yüzünden durmasın
            print(f"[{i}/{len(goruntuler)}] HATA {g.name}: {hata}")
    print(f"\nBitti: {basarili}/{len(goruntuler)} yüklendi. Roboflow'da Annotate -> '{batch}' işini açın.")


if __name__ == "__main__":
    main()
