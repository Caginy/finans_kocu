import pdfplumber, glob

dosya = glob.glob("ekstreler/*.pdf")[0]
with pdfplumber.open(dosya) as pdf:
    print("Sayfa sayısı:", len(pdf.pages))
    print(pdf.pages[0].extract_text())
    print("TABLOLAR:", pdf.pages[0].extract_tables())