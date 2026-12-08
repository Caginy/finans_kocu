import io
 
import pandas as pd
import pdfplumber
import plotly.express as px
import streamlit as st
 
from analiz import KISMA_ORANLARI
from ayristir import ayristir
import koc
from kategorile import KURALLAR, kategori_bul
 
 
def tl(x):
    return f"{x:,.2f} TL"
 
 
def yukle(ad, bayt):
    """Yüklenen PDF'i okuyup işlem tablosuna çevirir."""
    with pdfplumber.open(io.BytesIO(bayt)) as pdf:
        metin = "\n".join((s.extract_text() or "") for s in pdf.pages)
    islemler, toplam, onceki, atlanan = ayristir(metin)
    df = pd.DataFrame(islemler)
    if not df.empty:
        df["kategori"] = [kategori_bul(a, t) for a, t in zip(df["aciklama"], df["tip"])]
        df["dosya"] = ad
    return df, toplam, onceki, atlanan
 
 
def main():
    st.set_page_config(page_title="Finans Koçu", page_icon="💰", layout="wide")
    st.title("💰 Bireysel Finans Koçu")
    st.caption("PDF'ler bilgisayarınızda işlenir; bu sayfa kendi makinenizde çalışır.")
 
    dosyalar = st.sidebar.file_uploader("Hesap özeti PDF'leri", type="pdf", accept_multiple_files=True)
    if not dosyalar:
        st.info("Başlamak için soldaki alandan bir veya daha fazla hesap özeti PDF'i yükleyin.")
        return
 
    parcalar = []
    for d in dosyalar:
        df, toplam, _, atlanan = yukle(d.name, d.getvalue())
        if df.empty:
            st.sidebar.error(f"{d.name}: işlem bulunamadı")
            continue
        if toplam is None:
            st.sidebar.warning(f"{d.name}: ekstre toplamı bulunamadı, doğrulanamadı")
        else:
            fark = round(df.loc[df["tip"] != "ODEME", "tutar"].sum() - toplam, 2)
            if abs(fark) < 0.01:
                st.sidebar.success(f"✔ {d.name}: toplam tutuyor")
            else:
                st.sidebar.warning(f"⚠ {d.name}: toplam tutmuyor (fark {fark} TL)")
        for s in atlanan:
            st.sidebar.caption(f"Okunamayan satır: {s}")
        parcalar.append(df)
    if not parcalar:
        return
 
    ham = pd.concat(parcalar, ignore_index=True)
    ham["taksitli"] = ham["taksit_adet"].notna()
    kategoriler = sorted({k for k, _ in KURALLAR} | {"Diğer", "Ödeme", "Faiz ve ücretler"})
 
    t_ozet, t_taksit, t_islem, t_koc = st.tabs(["📊 Özet", "📅 Taksitler", "🧾 İşlemler", "🎯 Koç"])
 
    # İşlemler sekmesi önce çalışır: kategori düzeltmeleri diğer sekmelere yansır
    with t_islem:
        st.caption("Kategoriyi buradan düzeltebilirsiniz; grafikler anında güncellenir.")
        duzenli = st.data_editor(
            ham[["tarih", "aciklama", "tutar", "tip", "kategori", "taksitli", "dosya"]],
            column_config={
                "kategori": st.column_config.SelectboxColumn("kategori", options=kategoriler, required=True),
                "tarih": st.column_config.DateColumn("tarih", format="DD.MM.YYYY"),
            },
            disabled=["tarih", "aciklama", "tutar", "tip", "taksitli", "dosya"],
            hide_index=True,
            height=520,
        )
    df = duzenli.join(ham[["taksit_no", "taksit_adet"]])
    harcama = df[df["tip"] != "ODEME"]
    serbest = harcama[~harcama["taksitli"]]
    taksit = harcama[harcama["taksitli"]]
    ekstre_sayisi = df["dosya"].nunique()
 
    oranlar = {}
    with t_ozet:
        m = st.columns(4)
        m[0].metric("Toplam borç yazılan", tl(harcama["tutar"].sum()))
        m[1].metric("Taksit (sabit yük)", tl(taksit["tutar"].sum()))
        m[2].metric("Taksitsiz harcama", tl(serbest["tutar"].sum()))
        m[3].metric("Faiz ve ücretler", tl(harcama.loc[harcama["kategori"] == "Faiz ve ücretler", "tutar"].sum()))
 
        sol, sag = st.columns([3, 2])
        kat = serbest.groupby("kategori")["tutar"].sum().sort_values(ascending=False).reset_index()
        with sol:
            st.subheader("Taksitsiz harcama dağılımı")
            if kat.empty:
                st.write("Taksitsiz harcama yok.")
            else:
                fig = px.pie(kat, names="kategori", values="tutar", hole=0.45)
                fig.update_traces(textinfo="label+percent")
                st.plotly_chart(fig)
        with sag:
            st.subheader("Tasarruf senaryosu")
            st.caption("Her kategoride kısmak istediğiniz oranı seçin.")
            kazanc = 0.0
            for _, r in kat.iterrows():
                if r["kategori"] == "Faiz ve ücretler":
                    continue
                oran = st.slider(f"{r['kategori']} ({tl(r['tutar'])})", 0, 100,
                                 int(KISMA_ORANLARI.get(r["kategori"], 0) * 100), 5, format="%d%%",
                                 key=f"oran_{r['kategori']}")
                oranlar[r["kategori"]] = oran
                kazanc += r["tutar"] * oran / 100
            aylik = kazanc / ekstre_sayisi
            st.metric("Aylık tasarruf potansiyeli", tl(aylik))
            st.metric("Yıllık", tl(aylik * 12))
 
        if ekstre_sayisi > 1:
            st.subheader("Ekstre karşılaştırması (taksitsiz)")
            kar = serbest.groupby(["kategori", "dosya"])["tutar"].sum().reset_index()
            st.plotly_chart(px.bar(kar, x="kategori", y="tutar", color="dosya", barmode="group"))
 
    with t_taksit:
        if taksit.empty:
            st.write("Taksitli işlem bulunamadı.")
        else:
            secili = df["dosya"].unique()[-1]
            if ekstre_sayisi > 1:
                secili = st.selectbox("Hangi ekstreye göre?", df["dosya"].unique(), index=ekstre_sayisi - 1)
            tk = taksit[taksit["dosya"] == secili].copy()
            tk["kalan_ay"] = (tk["taksit_adet"] - tk["taksit_no"]).astype(int)
            tk["taksit"] = tk["taksit_no"].astype(int).astype(str) + "/" + tk["taksit_adet"].astype(int).astype(str)
            st.subheader("Devam eden taksitler")
            st.dataframe(tk[["aciklama", "tutar", "taksit", "kalan_ay"]].sort_values("kalan_ay", ascending=False),
                         hide_index=True)
            satirlar = [{"Ay": f"{k}. ay sonra", "Taksit yükü": tk.loc[tk["kalan_ay"] >= k, "tutar"].sum()}
                        for k in range(1, int(tk["kalan_ay"].max()) + 1)]
            if satirlar:
                st.subheader("Gelecek aylarda kartınıza binecek taksit yükü")
                st.plotly_chart(px.bar(pd.DataFrame(satirlar), x="Ay", y="Taksit yükü", text_auto=".0f"))
 
    with t_koc:
        secili_k = df["dosya"].unique()[-1]
        if ekstre_sayisi > 1:
            secili_k = st.selectbox("Hangi ekstre için?", df["dosya"].unique(), index=ekstre_sayisi - 1, key="koc_ekstre")
        h = harcama[harcama["dosya"] == secili_k]
        s_k, t_k = h[~h["taksitli"]], h[h["taksitli"]]
        faiz = h.loc[h["kategori"] == "Faiz ve ücretler", "tutar"].sum()
        tips, kazanc_k = koc.oneriler(s_k, t_k, faiz, oranlar)
 
        st.subheader("Koçun önerileri")
        st.caption("Oranları Özet sekmesindeki kaydırıcılardan değiştirebilirsiniz.")
        for t in tips:
            st.markdown("- " + t)
        if kazanc_k > 0:
            st.success(f"Önerilerin hepsini uygularsanız bu ekstre için yaklaşık {tl(kazanc_k)} "
                       f"(yıllık ~{tl(kazanc_k * 12)}) ayırabilirsiniz.")
        st.caption("Bu öneriler genel bütçe farkındalığı içindir, yatırım tavsiyesi değildir.")
 
        st.divider()
        st.subheader("🤖 Claude'dan kişisel yorum (isteğe bağlı)")
        if not koc.api_anahtari_var():
            st.info("Bu özellik için ANTHROPIC_API_KEY ortam değişkeni gerekir. "
                    "Anahtarsız da yukarıdaki öneriler çalışır.")
        elif st.button("Claude'dan yorum al"):
            with st.spinner("Claude düşünüyor..."):
                try:
                    st.write(koc.llm_yorum(koc.llm_ozeti(s_k, t_k, faiz, oranlar, tips)))
                except Exception as e:
                    st.error(f"Claude'a ulaşılamadı: {e}")
            st.caption("Claude'a yalnızca kategori toplamları gönderildi; işyeri adı, isim ve kart numarası gönderilmez.")
 
 
if __name__ == "__main__":
    main()
 