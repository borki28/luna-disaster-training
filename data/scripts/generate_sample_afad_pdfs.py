"""Generate structured AFAD-protocol sample PDF guides for RAG prototyping.

Creates two clean PDFs under data/afad-pdfs/ plus matching UTF-8 text sources
for deterministic RAG chunking in Debrief Agent and Agentic AI validation.
"""

from pathlib import Path

from fpdf import FPDF

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "afad-pdfs"
PDF_DIR.mkdir(parents=True, exist_ok=True)

DOCUMENTS: dict[str, dict] = {
    "AFAD_Deprem_Egitim_Rehberi_Sample": {
        "title": "AFAD Protokolu - Deprem Oncesi, Ani ve Sonrasi Egitim Rehberi (Ornek)",
        "sections": [
            (
                "1. Deprem Aninda Guvenli Davranis (COK - KAPAN - TUTUN)",
                [
                    "Sarsinti basladiginda panik yapmayin ve merdivenlere veya cikis kapisina kosmayin.",
                    "Pencere, cam, aynalar ve devrilebilecek yuksek dolaplardan hemen uzaklasin.",
                    "Saglam bir masanin veya yasam ucgeni olusturabilecek dayanikli bir esyanin yanina cokun.",
                    "Basinizi ve ensenizi kollarinizla koruyun, sarsinti bitene kadar saglam nesneye tutunun.",
                ],
            ),
            (
                "2. Sarsinti Durduktan Sonra Kontrol ve Tahliye",
                [
                    "Sarsinti tamamen durmadan odadan cikmaya calismak ciddi yaralanma riski olusturur.",
                    "Cikmadan once elektrik sigortasi, dogalgaz ve su vanalarinda tehlike olup olmadigini kontrol edin.",
                    "Cikis yakinindaki acil durum ve afet cantasini (su, fener, ilk yardim, duduk) yaniniza alin.",
                    "Asansoru kesinlikle kullanmayin; merdivenlerden sakin sekilde toplanma alanina tahliye olun.",
                ],
            ),
            (
                "3. Degerlendirme Rubrigi Referans Kurallari",
                [
                    "Kritik Hata: Sarsinti devam ederken cikis kapisina kosmak (-25 puan).",
                    "Zorunlu Adimlar: Pencereden uzaklasma, Cok-Kapan-Tutun, sarsinti bitimini bekleme, tehlike kontrolu, guvenli tahliye.",
                    "Kaynak Referans: T.C. Icisleri Bakanligi AFAD Afet Farkindalik Egitim Dokumanlari (afad.gov.tr/egitim-dokumanlari).",
                ],
            ),
        ],
    },
    "AFAD_Yangin_Egitim_Rehberi_Sample": {
        "title": "AFAD & Yangin Yonetmeligi - Yangin Mudehale ve Tahliye Rehberi (Ornek)",
        "sections": [
            (
                "1. Yangin Fark Edildiginde Ilk Adimlar",
                [
                    "Yangin fark edildiginde ilk olarak yangin ihbar butonuna basarak alarmi calistirin ve 112'yi arayin.",
                    "Duman yukari dogru yukselir; zehirli gazlardan korunmak icin egilerek veya surunerek ilerleyin.",
                    "Mumkunse agiz ve burnunuzu nemli bir bezle kapatin.",
                ],
            ),
            (
                "2. Kucuk Capli Yangina Ilk Mudehale (PASS Yontemi)",
                [
                    "Yalnizca baslangic asamasindaki kucuk yanginlarda yangin sondurme tupu kullanin.",
                    "PASS adimlari: Pimi cek (Pull), hortumu alevin tabanina yonelt (Aim), tetige bas (Squeeze), saga sola supur (Sweep).",
                    "Yangin buyuyorsa veya cikis yolunuz kapanma riskindeyse mudehaleyi birakip derhal tahliye olun.",
                ],
            ),
            (
                "3. Kapi Kontrolu ve Guvenli Tahliye",
                [
                    "Kapali bir kapiyi acmadan once elinizin tersiyle kapi yuzeyinin sicakligini kontrol edin.",
                    "Kapi sicaksa acmayin; duman girisini onlemek icin kapi altini bezle kapatin ve yardim bekleyin.",
                    "Tahliye sirasinda asansor kullanmayin; merdivenlerden cikarak toplanma alanina ulasin.",
                    "Kaynak Referans: AFAD Brosurler ve Binalarin Yangindan Korunmasi Hakkinda Yonetmelik.",
                ],
            ),
        ],
    },
}


def build_pdfs() -> list[Path]:
    created: list[Path] = []
    for stem, doc in DOCUMENTS.items():
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Helvetica", "B", 14)
        pdf.set_x(pdf.l_margin)
        pdf.multi_cell(pdf.epw, 8, doc["title"])
        pdf.ln(4)

        text_lines = [f"# {doc['title']}", ""]
        for heading, bullets in doc["sections"]:
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(pdf.epw, 7, heading)
            text_lines.append(f"## {heading}")
            pdf.set_font("Helvetica", "", 10)
            for b in bullets:
                pdf.set_x(pdf.l_margin)
                pdf.multi_cell(pdf.epw, 6, f"- {b}")
                text_lines.append(f"- {b}")
            pdf.ln(3)
            text_lines.append("")

        pdf_path = PDF_DIR / f"{stem}.pdf"
        pdf.output(str(pdf_path))
        (PDF_DIR / f"{stem}.txt").write_text("\n".join(text_lines), encoding="utf-8")
        created.append(pdf_path)
    return created


if __name__ == "__main__":
    paths = build_pdfs()
    for p in paths:
        print(f"Generated: {p}")
