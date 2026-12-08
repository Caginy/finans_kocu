import json

import pandas as pd

# Her kategoride harcamanın kaçta kaçını kısmayı hedeflediğinizi buradan değiştirin (0.30 = %30).
# Sadece taksitsiz harcamalara uygulanır; taksitler zaten taahhüt edilmiş borçtur.
KISMA_ORANLARI = {
    "Yemek siparişi": 0.50,
    "Dışarıda yemek": 0.30,
    "Eğlence": 0.30,
    "Online alışveriş": 0.20,
    "Giyim": 0.30,
    "Abonelik": 0.00,
    "Market": 0.00,
    "Ulaşım": 0.00,
}


def tl(x):
    return f"{x:,.2f} TL"


def main():
    df = pd.read_csv("islemler_kategorili.csv", parse_dates=["tarih"])
    h = df[df["tip"] != "ODEME"].copy()
    taksitli = h[h["taksitli"]].copy()
    serbest = h[~h["taksitli"]].copy()
    rapor = {}

    # 1) Genel özet
    toplam, t_taksit, t_serbest = h["tutar"].sum(), taksitli["tutar"].sum(), serbest["tutar"].sum()
    rapor["genel"] = {"toplam": round(toplam, 2), "taksit": round(t_taksit, 2), "taksitsiz": round(t_serbest, 2)}
    print("=== 1) GENEL ÖZET ===")
    print(f"Toplam borç yazılan : {tl(toplam)}")
    print(f"  Taksit (sabit)    : {tl(t_taksit)}  (%{t_taksit / toplam * 100:.0f})")
    print(f"  Taksitsiz harcama : {tl(t_serbest)}  (%{t_serbest / toplam * 100:.0f})")

    # 2) Taksitsiz harcamada kategori dağılımı
    kat = serbest.groupby("kategori")["tutar"].sum().sort_values(ascending=False)
    rapor["kategoriler_taksitsiz"] = {k: round(v, 2) for k, v in kat.items()}
    print("\n=== 2) TAKSİTSİZ HARCAMA DAĞILIMI ===")
    for k, v in kat.items():
        print(f"{k:<20} {v:>10,.2f} TL   %{v / t_serbest * 100:4.1f}")

    # 3) Abonelikler
    abo = serbest[serbest["kategori"] == "Abonelik"]
    rapor["abonelikler"] = [{"aciklama": a, "aylik": round(t, 2), "yillik": round(t * 12, 2)}
                            for a, t in zip(abo["aciklama"], abo["tutar"])]
    print("\n=== 3) ABONELİKLER ===")
    if len(abo):
        for a, t in zip(abo["aciklama"], abo["tutar"]):
            print(f"{a:<40} {tl(t)}/ay  ->  {tl(t * 12)}/yıl")
    else:
        print("Abonelik bulunamadı.")

    # 4) Taksit takvimi
    print("\n=== 4) TAKSİT TAKVİMİ (gelecek aylarda bu kartta sizi bekleyen yük) ===")
    takvim = []
    if len(taksitli):
        taksitli["kalan_ay"] = (taksitli["taksit_adet"] - taksitli["taksit_no"]).astype(int)
        for _, r in taksitli.sort_values("kalan_ay", ascending=False).iterrows():
            print(f"{r['aciklama'][:32]:<32} {tl(r['tutar'])}/ay  {int(r['taksit_no'])}/{int(r['taksit_adet'])}  "
                  f"-> {r['kalan_ay']} ay daha")
        print()
        for k in range(1, int(taksitli["kalan_ay"].max()) + 1):
            yuk = taksitli.loc[taksitli["kalan_ay"] >= k, "tutar"].sum()
            takvim.append({"ay_sonra": k, "taksit_yuku": round(yuk, 2)})
            print(f"  {k}. ay sonra taksit yükü: {tl(yuk)}")
    rapor["taksit_takvimi"] = takvim

    # 5) Tasarruf senaryosu
    print("\n=== 5) TASARRUF SENARYOSU (taksitsiz harcamalar üzerinden) ===")
    senaryo, toplam_kazanc = [], 0.0
    for k, oran in KISMA_ORANLARI.items():
        if oran <= 0:
            continue
        tutar = serbest.loc[serbest["kategori"] == k, "tutar"].sum()
        kazanc = tutar * oran
        if kazanc > 0:
            toplam_kazanc += kazanc
            senaryo.append({"kategori": k, "harcama": round(tutar, 2), "kisma_orani": oran, "aylik_kazanc": round(kazanc, 2)})
            print(f"{k:<20} {tl(tutar):>14}  %{oran * 100:.0f} kısılırsa -> {tl(kazanc)}")
    print(f"\nToplam aylık tasarruf potansiyeli: {tl(toplam_kazanc)}  (yıllık {tl(toplam_kazanc * 12)})")
    rapor["tasarruf_senaryosu"] = {"kalemler": senaryo, "aylik": round(toplam_kazanc, 2), "yillik": round(toplam_kazanc * 12, 2)}

    # 6) Faiz ve ücretler
    faiz = h.loc[h["kategori"] == "Faiz ve ücretler", "tutar"].sum()
    rapor["faiz_ucret"] = round(faiz, 2)
    print(f"\n=== 6) FAİZ VE ÜCRETLER ===\nBu dönem ödediğiniz faiz/ücret: {tl(faiz)}")

    # 7) Birden fazla ekstre varsa dönem karşılaştırması
    if "dosya" in df.columns and df["dosya"].nunique() > 1:
        print("\n=== 7) EKSTRE KARŞILAŞTIRMASI (taksitsiz, kategori bazında) ===")
        print(serbest.pivot_table(index="kategori", columns="dosya", values="tutar", aggfunc="sum", fill_value=0).round(2).to_string())

    with open("rapor.json", "w", encoding="utf-8") as f:
        json.dump(rapor, f, ensure_ascii=False, indent=2)
    print("\nrapor.json kaydedildi (Adım 7'de koç bu dosyayı okuyacak).")


if __name__ == "__main__":
    main()
