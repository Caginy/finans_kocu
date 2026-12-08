# 💰 Bireysel Finans Koçu

Kredi kartı hesap özetinizi (PDF) yükleyin; harcamalarınız otomatik kategorilere ayrılsın, taksit yükünüz çıkarılsın ve size kişiye özel tasarruf önerileri sunulsun.

> **Not:** Bu proje genel bütçe farkındalığı içindir. Yatırım tavsiyesi değildir.

## Ne yapar?

- **PDF'ten işlem çıkarma:** Hesap özetindeki tarih, açıklama, tutar ve puan bilgilerini okur. Türkçe sayı formatını (`1.234,56`) çözer.
- **Doğrulama:** Okunan işlemlerin toplamını ekstredeki toplam borçla karşılaştırır; satır kaçtıysa uyarır.
- **Kategorize etme:** Market, yemek siparişi, abonelik, ulaşım gibi kategorileri anahtar kelime kurallarıyla atar. Arayüzden elle düzeltilebilir.
- **Analiz:** Taksit ile taksitsiz harcamayı ayırır, abonelik maliyetini ve gelecek ayların taksit yükünü hesaplar.
- **Koç önerileri:** Örneğin *"Bu ay dışarıda yemek harcamasına X TL harcadınız. Bu tutarın %30 oranında bir kısmını birikim veya yatırım için ayırabilirsiniz."*
- **Tasarruf senaryosu:** Her kategori için kaydırıcıyla "yüzde kaçını kısarım" seçip aylık ve yıllık kazancı görürsünüz.
- **İsteğe bağlı:** Claude API ile kişisel yorum (yalnızca kategori toplamları gönderilir).

## Gizlilik

- Uygulama PDF'leri diske kaydetmez ve bir veritabanına yazmaz.
- Yerelde çalıştırdığınızda verileriniz bilgisayarınızdan çıkmaz.
- Claude yorum özelliği kapalıdır; yalnızca siz bir API anahtarı tanımlarsanız çalışır ve sadece kategori toplamlarını gönderir (işyeri adı, isim, kart numarası gönderilmez).
- Bu depoya **kendi ekstrenizi veya kişisel verilerinizi yüklemeyin.**

## Desteklenen formatlar

Ayrıştırıcı (`ayristir.py`) şu an **tek bir bankanın kredi kartı hesap özeti düzenine** göre yazılmıştır ve **metin tabanlı** PDF'lerde çalışır. Taranmış (görüntü) PDF'ler desteklenmez. Başka bir banka için `ayristir.py` içindeki düzenli ifadelerin (regex) uyarlanması gerekir.

## Kurulum (Windows, PowerShell)

Python 3.11 veya üstü gerekir.

```powershell
git clone https://github.com/Caginy/finans-kocu.git
cd finans-kocu
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

Tarayıcıda açılan sayfada soldaki alana hesap özeti PDF'inizi sürükleyin.

PowerShell script çalıştırmayı engellerse bir kez şunu çalıştırın:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## Dosya yapısı

| Dosya | Görevi |
|---|---|
| `app.py` | Streamlit arayüzü (Özet, Taksitler, İşlemler, Koç sekmeleri) |
| `ayristir.py` | PDF metninden işlemleri çıkarır ve toplamı doğrular |
| `kategorile.py` | Anahtar kelime kurallarıyla kategori atar |
| `analiz.py` | Taksit takvimi, abonelik ve tasarruf senaryosu hesapları |
| `koc.py` | Kural tabanlı koç önerileri ve isteğe bağlı Claude yorumu |
| `incele.py` | PDF'in ham metnini görmek için yardımcı betik |

## Kendi kategorinizi ekleme

`kategorile.py` içindeki `KURALLAR` listesine işyeri adını **büyük harf ve Türkçe karaktersiz** yazarak ekleyin:

```python
("Dışarıda yemek", ["ASPAVA", "RESTORAN", "ORNEKISYERI"]),
```

Sıra önemlidir: ilk eşleşen kategori kazanır.

## Claude ile kişisel yorum (isteğe bağlı)

```powershell
pip install anthropic
$env:ANTHROPIC_API_KEY="anahtariniz"
streamlit run app.py
```

API anahtarınızı koda veya depoya yazmayın.

## Yol haritası

- [ ] Başka bankalar için ayrıştırıcılar
- [ ] CSV / Excel yükleme seçeneği
- [ ] Banka hesap özeti ile gelir-gider ve tasarruf oranı
- [ ] Enflasyona göre düzeltilmiş ay ay karşılaştırma
- [ ] Taranmış PDF'ler için OCR

## Teknolojiler

Python, pandas, pdfplumber, Streamlit, Plotly, Anthropic API (isteğe bağlı)
