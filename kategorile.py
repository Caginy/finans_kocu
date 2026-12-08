import pandas as pd

# SIRA ÖNEMLİ: ilk eşleşen kategori kazanır (örn. "UBER EATS", "UBER"dan önce gelmeli).
# Anahtar kelimeleri BÜYÜK HARF ve Türkçe karaktersiz yazın (İ→I, Ş→S, Ğ→G, Ü→U, Ö→O, Ç→C).
KURALLAR = [
    ("Yemek siparişi",    ["UBER EATS", "YEMEKSEPETI", "GETIRYEMEK", "GETIR YEMEK", "TRENDYOL YEMEK"]),
    ("Dışarıda yemek",    ["ASPAVA", "RESTORAN", "RESTAURANT", "CAFE", "KAHVE", "STARBUCKS",
                           "BURGER", "KEBAP", "LOKANTA", "SIMIT", "PIDE", "PIZZA", "DONER"]),
    ("Market",            ["A101", "BIM ", "SOK MARKET", "MIGROS", "CARREFOUR", "MARKET"]),
    ("Ulaşım",            ["HOP SCOOTER", "UBER", "BITAKSI", "MARTI", "ISTANBULKART", "METRO", "AKARYAKIT", "OPET", "SHELL"]),
    ("Abonelik",          ["SPOTIFY", "NETFLIX", "YOUTUBE", "DISNEY", "APPLE.COM", "GOOGLE *", "EXXEN", "BLUTV", "AMAZON PRIME"]),
    ("Eğlence",           ["HAPPY CENT", "SINEMA", "CINEMAXIMUM", "BILET", "STEAM", "PLAYSTATION"]),
    ("Kitap/Kırtasiye",   ["D&R", "KIDEFE", "KITAP", "KIRTASIYE"]),
    ("Online alışveriş",  ["AMAZON", "TRENDYOL", "HEPSIBURADA", "N11", "ALIEXPRESS"]),
    ("Giyim",             ["LCW", "DEFACTO", "KOTON", "ZARA", "H&M", "MAVI"]),
    ("Fatura/Telekom",    ["TURKCELL", "VODAFONE", "TURK TELEKOM", "ENERJISA", "IGDAS", "ISKI"]),
    ("Sağlık",            ["ECZANE", "HASTANE", "KLINIK"]),
]

TR = str.maketrans("İıŞşĞğÜüÖöÇç", "IISSGGUUOOCC")


def normalize(s):
    return s.translate(TR).upper()


def kategori_bul(aciklama, tip):
    if tip == "ODEME":
        return "Ödeme"
    if tip == "FAIZ":
        return "Faiz ve ücretler"
    a = normalize(aciklama)
    for kategori, anahtarlar in KURALLAR:
        if any(k in a for k in anahtarlar):
            return kategori
    return "Diğer"


def main():
    df = pd.read_csv("islemler.csv", parse_dates=["tarih"])
    df["kategori"] = [kategori_bul(a, t) for a, t in zip(df["aciklama"], df["tip"])]
    df["taksitli"] = df["taksit_adet"].notna()
    df.to_csv("islemler_kategorili.csv", index=False, encoding="utf-8-sig")

    h = df[df["tip"] != "ODEME"]
    toplam = h["tutar"].sum()

    print("\n=== KATEGORİ ÖZETİ (taksitler dahil) ===")
    ozet = h.groupby("kategori")["tutar"].sum().sort_values(ascending=False)
    for kat, tutar in ozet.items():
        print(f"{kat:<20} {tutar:>10,.2f} TL   %{tutar / toplam * 100:4.1f}")
    print(f"{'TOPLAM':<20} {toplam:>10,.2f} TL")

    taksit = h.loc[h["taksitli"], "tutar"].sum()
    print(f"\nTaksit (sabit yük)   : {taksit:,.2f} TL")
    print(f"Taksitsiz harcama    : {toplam - taksit:,.2f} TL")

    belirsiz = h[h["kategori"] == "Diğer"]
    if len(belirsiz):
        print("\n=== KATEGORİSİZ KALANLAR (KURALLAR listesine ekleyin) ===")
        for a in belirsiz["aciklama"].unique():
            print(" -", a)


if __name__ == "__main__":
    main()