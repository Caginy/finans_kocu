import json
import os

SISTEM = (
    "Sen Türkçe konuşan, samimi ve somut bir kişisel finans koçusun. "
    "Belirli yatırım ürünü, hisse veya fon önermezsin; bütçe ve harcama alışkanlıkları üzerine konuşursun. "
    "Yalnızca sana verilen rakamları kullan, rakam uydurma. "
    "Tanımlayamadığın harcamaları dikkate alma."
)


def tl(x):
    return f"{x:,.2f} TL"


def oneriler(serbest, taksit, faiz, oranlar):
    """Kural tabanlı koç. Döner: (öneri metinleri, toplam tasarruf potansiyeli)."""
    tips = []
    t_serbest, t_taksit = serbest["tutar"].sum(), taksit["tutar"].sum()
    toplam = t_serbest + t_taksit
    kat = serbest.groupby("kategori")["tutar"].sum().sort_values(ascending=False)

    # 1) Kategori bazlı "şu kadarını ayırabilirsiniz" önerileri
    kazanc_toplam = 0.0
    for k, tutar in kat.items():
        oran = oranlar.get(k, 0)
        if k == "Faiz ve ücretler" or oran <= 0 or tutar <= 0:
            continue
        kazanc = tutar * oran / 100
        kazanc_toplam += kazanc
        tips.append(
            f"**{k}:** Bu ay {k.lower()} harcamasına {tl(tutar)} harcadınız. "
            f"Bu tutarın %{oran:.0f} oranında bir kısmını ({tl(kazanc)}) "
            f"birikim veya yatırım için ayırabilirsiniz."
        )

    # 2) Abonelikler
    abo = kat.get("Abonelik", 0)
    if abo > 0:
        tips.append(
            f"**Abonelikler:** Aylık {tl(abo)} abonelik ödüyorsunuz, yıllık maliyeti {tl(abo * 12)}. "
            f"Kullanmadıklarınız varsa iptal etmek sessiz bir tasarruf sağlar."
        )

    # 3) Taksit yükü
    if t_taksit > 0 and toplam > 0:
        tips.append(f"**Taksitler:** Bu dönem harcamanızın %{t_taksit / toplam * 100:.0f} kadarı taksit ({tl(t_taksit)}). "
                    f"Yeni taksit eklemeden önce gelecek ayların yükünü Taksitler sekmesinden kontrol edin.")
        tk = taksit.copy()
        tk["kalan_ay"] = (tk["taksit_adet"] - tk["taksit_no"]).astype(int)
        if tk["kalan_ay"].max() >= 1:
            ilk = tk.loc[tk["kalan_ay"] >= 1, "tutar"].sum()
            son = tk.loc[tk["kalan_ay"] >= tk["kalan_ay"].max(), "tutar"].sum()
            tips.append(f"**Taksit takvimi:** Önümüzdeki ay taksit yükünüz yaklaşık {tl(ilk)}; "
                        f"{tk['kalan_ay'].max()} ay sonra {tl(son)} seviyesine iniyor.")

    # 4) Faiz
    if faiz > 0:
        tips.append(f"**Faiz:** Bu dönem {tl(faiz)} faiz/ücret ödediniz. Dönem borcunun tamamını "
                    f"son ödeme tarihine kadar ödemek genellikle faizi önler.")

    # 5) En büyük kalem ve kategorisiz oran
    if len(kat) and t_serbest > 0:
        k0 = kat.index[0]
        tips.append(f"**En büyük kalem:** Taksitsiz harcamanın en büyük payı {k0} "
                    f"(%{kat.iloc[0] / t_serbest * 100:.0f}, {tl(kat.iloc[0])}).")
        diger = kat.get("Diğer", 0)
        if diger / t_serbest > 0.10:
            tips.append(f"**Kategorisiz harcama:** Taksitsiz harcamanın %{diger / t_serbest * 100:.0f} kadarı "
                        f"'Diğer'de. İşlemler sekmesinden kategorileri düzeltirseniz öneriler daha isabetli olur.")

    return tips, kazanc_toplam


def llm_ozeti(serbest, taksit, faiz, oranlar, tips):
    """Claude'a gidecek veri: yalnızca toplamlar. İşyeri adı, isim, kart numarası YOK."""
    return {
        "taksitsiz_harcama_kategori": {k: round(v, 2) for k, v in serbest.groupby("kategori")["tutar"].sum().items()},
        "taksit_toplami": round(taksit["tutar"].sum(), 2),
        "faiz": round(faiz, 2),
        "secilen_kisma_oranlari_yuzde": {k: v for k, v in oranlar.items() if v > 0},
        "kural_tabanli_oneriler": [t.replace("**", "") for t in tips],
    }


def llm_yorum(ozet):
    """İsteğe bağlı: Claude'dan kişisel yorum ister. ANTHROPIC_API_KEY gerekir."""
    import anthropic

    istemci = anthropic.Anthropic()
    yanit = istemci.messages.create(
        model="claude-sonnet-5-5",
        max_tokens=700,
        system=SISTEM,
        messages=[{
            "role": "user",
            "content": "Bu ayın özet verisi:\n" + json.dumps(ozet, ensure_ascii=False, indent=2)
                       + "\n\nBu verilere göre en fazla 150 kelimelik, 3 somut aksiyon içeren samimi bir koç yorumu yaz.",
        }],
    )
    return yanit.content[0].text


def api_anahtari_var():
    return bool(os.environ.get("ANTHROPIC_API_KEY"))
