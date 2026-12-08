import glob
import re

import pandas as pd
import pdfplumber

AYLAR = {
    "Ocak": 1, "Şubat": 2, "Mart": 3, "Nisan": 4, "Mayıs": 5, "Haziran": 6,
    "Temmuz": 7, "Ağustos": 8, "Eylül": 9, "Ekim": 10, "Kasım": 11, "Aralık": 12,
}

PARA = r"\d{1,3}(?:\.\d{3})*,\d{2}"

# "09 Kasım 2026 <geri kalan>"
ISLEM_RE = re.compile(rf"^(\d{{2}}) ({'|'.join(AYLAR)}) (\d{{4}}) (.+)$")

# açıklama + tutar + (kalan taksit tutarı / adet) + (puan)
TUTAR_RE = re.compile(
    rf"^(?P<aciklama>.+?)\s+(?P<tutar>\+?{PARA})"
    rf"(?:\s+(?P<kalan>{PARA})\s*/\s*(?P<kalan_adet>\d+))?"
    rf"(?:\s+(?P<puan>\d+))?$"
)

# "1.897,23 TL'lik işlemin 5 / 6 taksidi"
TAKSIT_RE = re.compile(
    rf"(?P<toplam>{PARA}) TL\S?lik işlemin (?P<no>\d+) / (?P<adet>\d+) taksidi"
)

TOPLAM_RE = re.compile(rf"^TOPLAM\s+(?P<tutar>{PARA})")
ONCEKI_RE = re.compile(rf"^ÖNCEKİ DÖNEM HESAP ÖZETİ BORCU\s+(?P<tutar>{PARA})")


def tr_sayi(s):
    """'1.234,56' -> 1234.56"""
    return float(s.replace("+", "").replace(".", "").replace(",", "."))


def ayristir(metin):
    """Ekstre metnini işlem listesine çevirir."""
    islemler, atlanan = [], []
    toplam = onceki = None

    for satir in metin.splitlines():
        satir = satir.strip()

        m = TOPLAM_RE.match(satir)
        if m:
            toplam = tr_sayi(m["tutar"])
            continue

        m = ONCEKI_RE.match(satir)
        if m:
            onceki = tr_sayi(m["tutar"])
            continue

        m = ISLEM_RE.match(satir)
        if m:
            gun, ay, yil, geri = m.groups()
            t = TUTAR_RE.match(geri)
            if not t:
                atlanan.append(satir)
                continue
            tutar = tr_sayi(t["tutar"])
            aciklama = t["aciklama"].strip()
            if t["tutar"].startswith("+"):
                tip, tutar = "ODEME", -tutar  # ödeme borcu azaltır
            elif "FAİZ" in aciklama.upper():
                tip = "FAIZ"
            else:
                tip = "HARCAMA"
            islemler.append({
                "tarih": pd.Timestamp(int(yil), AYLAR[ay], int(gun)),
                "aciklama": aciklama,
                "tutar": tutar,
                "tip": tip,
                "puan": int(t["puan"]) if t["puan"] else 0,
                "kalan_taksit_tutari": tr_sayi(t["kalan"]) if t["kalan"] else None,
                "taksit_no": None,
                "taksit_adet": None,
                "taksit_toplam": None,
            })
            continue

        k = TAKSIT_RE.search(satir)
        if k and islemler:
            islemler[-1]["taksit_no"] = int(k["no"])
            islemler[-1]["taksit_adet"] = int(k["adet"])
            islemler[-1]["taksit_toplam"] = tr_sayi(k["toplam"])

    return islemler, toplam, onceki, atlanan


def pdf_oku(yol):
    with pdfplumber.open(yol) as pdf:
        return "\n".join((sayfa.extract_text() or "") for sayfa in pdf.pages)


def dogrula(df, toplam, onceki):
    harcama = round(df.loc[df["tip"] != "ODEME", "tutar"].sum(), 2)
    odeme = round(-df.loc[df["tip"] == "ODEME", "tutar"].sum(), 2)
    print(f"  Harcama+faiz toplamı : {harcama:.2f} TL (ekstredeki TOPLAM: {toplam})")
    if toplam is not None:
        print("  ✔ Toplam tutuyor" if abs(harcama - toplam) < 0.01 else "  ✘ TOPLAM TUTMUYOR, satır kaçmış olabilir")
    if onceki is not None:
        print(f"  Ödemeler toplamı     : {odeme:.2f} TL (önceki dönem borcu: {onceki})")


def main():
    parcalar = []
    for yol in glob.glob("ekstreler/*.pdf"):
        print("Dosya:", yol)
        islemler, toplam, onceki, atlanan = ayristir(pdf_oku(yol))
        df = pd.DataFrame(islemler)
        df["dosya"] = yol
        dogrula(df, toplam, onceki)
        for s in atlanan:
            print("  ! Ayrıştırılamayan satır:", s)
        parcalar.append(df)

    if not parcalar:
        print("ekstreler klasöründe PDF bulunamadı.")
        return
    sonuc = pd.concat(parcalar, ignore_index=True)
    sonuc.to_csv("islemler.csv", index=False, encoding="utf-8-sig")
    print(f"\n{len(sonuc)} işlem islemler.csv dosyasına kaydedildi.")
    print(sonuc[["tarih", "aciklama", "tutar", "tip"]].to_string())


if __name__ == "__main__":
    main()