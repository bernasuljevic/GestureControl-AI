"""
gercek_test.py ölçümlerinden rapor tabloları ve grafikleri üretir.

    python analiz.py

İki tür başarı ölçülür:
  - Kare doğruluğu: karelerin yüzde kaçında model doğru hareketi söyledi.
  - Komut başarısı: hareket, komutu tetikleyecek kadar (sabit_kare) art arda doğru tanındı mı?
    Yanlış komut: başka bir hareket o kadar art arda görüldü mü? (yanlış alarm)
Çıktılar sonuclar/gercek_test/ klasörüne yazılır (ozet.md, *.csv, *.png).
"""
import argparse
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402

PROJE = Path(__file__).resolve().parent
KLASOR = PROJE / "sonuclar" / "gercek_test"


def en_uzun_seri(dizi, deger):
    en, simdiki = 0, 0
    for d in dizi:
        simdiki = simdiki + 1 if d == deger else 0
        en = max(en, simdiki)
    return en


def komut_tablosu(df, n):
    satirlar = []
    for (oturum, beklenen), g in df.groupby(["oturum", "beklenen"], sort=False):
        tahminler = list(g.sort_values("kare")["tahmin"])
        digerleri = [s for s in set(tahminler) if s not in (beklenen, "yok")]
        yanlis = any(en_uzun_seri(tahminler, s) >= n for s in digerleri)
        satirlar.append({
            "oturum": oturum, "kisi": g["kisi"].iloc[0], "isik": g["isik"].iloc[0],
            "mesafe": g["mesafe"].iloc[0], "beklenen": beklenen,
            "komut_basarili": (en_uzun_seri(tahminler, beklenen) >= n) if beklenen != "yok" else not yanlis,
            "yanlis_komut": yanlis,
        })
    return pd.DataFrame(satirlar)


def md_tablo(df):
    basliklar = list(df.columns)
    satirlar = ["| " + " | ".join(basliklar) + " |", "|" + "---|" * len(basliklar)]
    for _, r in df.iterrows():
        hucreler = [f"{v:.1f}" if isinstance(v, float) else str(v) for v in r.values]
        satirlar.append("| " + " | ".join(hucreler) + " |")
    return "\n".join(satirlar)


def oran_tablosu(kare, komut, grup):
    k = kare.groupby(grup)["dogru"].mean().mul(100).rename("kare_dogrulugu_%")
    c = komut.groupby(grup)["komut_basarili"].mean().mul(100).rename("komut_basarisi_%")
    y = komut.groupby(grup)["yanlis_komut"].mean().mul(100).rename("yanlis_komut_%")
    n = kare.groupby(grup).size().rename("kare_sayisi")
    return pd.concat([k, c, y, n], axis=1).reset_index()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--atla", type=float, default=0.5, help="Her kaydın ilk kaç saniyesi (geçiş) sayılmasın")
    ap.add_argument("--haric", nargs="*", default=[], help="Analize katılmayacak oturum kimlikleri (ör. hatalı/deneme oturumu)")
    args = ap.parse_args()

    csv_yol = KLASOR / "olcumler.csv"
    if not csv_yol.exists():
        raise SystemExit("Önce gercek_test.py ile ölçüm yapın.")
    ayar = yaml.safe_load(open(PROJE / "config.yaml", encoding="utf-8"))
    n = int(ayar.get("sabit_kare", 8))

    df = pd.read_csv(csv_yol, dtype={"oturum": str})
    print("Oturumlar:")
    for (o, k, i, m), say in df.groupby(["oturum", "kisi", "isik", "mesafe"]).size().items():
        print(f"  {o}  {k:<10} {i:<9} {m:<4} {say} kare{'  (HARİÇ)' if o in args.haric else ''}")
    df = df[~df["oturum"].isin(args.haric)]
    df = df[df["zaman"] >= args.atla].copy()
    df["dogru"] = df["beklenen"] == df["tahmin"]
    hareketli = df[df["beklenen"] != "yok"]
    komut = komut_tablosu(df, n)
    komut_hareketli = komut[komut["beklenen"] != "yok"]

    tablolar = {
        "hareket": oran_tablosu(df, komut, "beklenen"),
        "kisi": oran_tablosu(hareketli, komut_hareketli, "kisi"),
        "isik": oran_tablosu(hareketli, komut_hareketli, "isik"),
        "mesafe": oran_tablosu(hareketli, komut_hareketli, "mesafe"),
    }
    for ad, t in tablolar.items():
        t.to_csv(KLASOR / f"tablo_{ad}.csv", index=False)

    # Karışıklık matrisi (beklenen x tahmin)
    etiketler = sorted(set(df["beklenen"]) | set(df["tahmin"]), key=lambda s: (s == "yok", s))
    km = pd.crosstab(df["beklenen"], df["tahmin"]).reindex(index=etiketler, columns=etiketler, fill_value=0)
    km_oran = km.div(km.sum(axis=1).replace(0, 1), axis=0)
    fig, ax = plt.subplots(figsize=(7, 6))
    ax.imshow(km_oran.values, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(len(etiketler)), etiketler, rotation=45, ha="right")
    ax.set_yticks(range(len(etiketler)), etiketler)
    for i in range(len(etiketler)):
        for j in range(len(etiketler)):
            v = km_oran.values[i, j]
            if v > 0.005:
                ax.text(j, i, f"{v:.2f}", ha="center", va="center", color="white" if v > 0.5 else "black", fontsize=9)
    ax.set_xlabel("Model tahmini")
    ax.set_ylabel("Yapılan hareket")
    ax.set_title("Gerçek dünya testi - karışıklık matrisi")
    fig.tight_layout()
    fig.savefig(KLASOR / "karisiklik_matrisi.png", dpi=150)
    plt.close(fig)

    # Koşullara göre başarı grafikleri
    fig, eksenler = plt.subplots(2, 2, figsize=(12, 8))
    for ax, (ad, baslik) in zip(eksenler.flat, [("hareket", "Harekete göre"), ("isik", "Işığa göre"),
                                                ("mesafe", "Mesafeye göre"), ("kisi", "Kişiye göre")]):
        t = tablolar[ad]
        x = np.arange(len(t))
        b1 = ax.bar(x - 0.2, t["kare_dogrulugu_%"], 0.4, label="Kare doğruluğu")
        b2 = ax.bar(x + 0.2, t["komut_basarisi_%"], 0.4, label="Komut başarısı")
        ax.bar_label(b1, fmt="%.0f", fontsize=8)
        ax.bar_label(b2, fmt="%.0f", fontsize=8)
        ax.set_xticks(x, t.iloc[:, 0], rotation=20)
        ax.set_ylim(0, 105)
        ax.set_title(baslik)
        ax.grid(axis="y", alpha=0.3)
    eksenler[0, 0].legend(loc="lower left")
    fig.suptitle("Gerçek dünya testi (%)")
    fig.tight_layout()
    fig.savefig(KLASOR / "kosullara_gore_basari.png", dpi=150)
    plt.close(fig)

    yok = df[df["beklenen"] == "yok"]
    yok_kom = komut[komut["beklenen"] == "yok"]
    ozet = [
        "# Gerçek dünya testi özeti\n",
        f"- Oturum: {df['oturum'].nunique()}, kişi: {df['kisi'].nunique()}, ölçülen kare: {len(df)}",
        f"- Kare doğruluğu (hareketli adımlar): **%{100 * hareketli['dogru'].mean():.1f}**",
        f"- Komut başarısı (hareket {n} kare art arda doğru): **%{100 * komut_hareketli['komut_basarili'].mean():.1f}**",
        f"- Yanlış komut oranı (hareketli adımlarda): %{100 * komut_hareketli['yanlis_komut'].mean():.1f}",
    ]
    if len(yok):
        ozet.append(f"- El inikken yanlış tespit: karelerin %{100 * (1 - yok['dogru'].mean()):.1f}'i; "
                    f"yanlış komut: adımların %{100 * yok_kom['yanlis_komut'].mean():.1f}'i")
    for ad, baslik in [("hareket", "Harekete göre"), ("isik", "Işığa göre"), ("mesafe", "Mesafeye göre"),
                       ("kisi", "Kişiye göre")]:
        ozet += [f"\n## {baslik}\n", md_tablo(tablolar[ad])]
    ozet.append("\nGrafikler: karisiklik_matrisi.png, kosullara_gore_basari.png")
    (KLASOR / "ozet.md").write_text("\n".join(ozet), encoding="utf-8")
    print("\n".join(ozet[:6]))
    print(f"\nTablolar ve grafikler -> {KLASOR}")


if __name__ == "__main__":
    main()
