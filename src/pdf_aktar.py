from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.excel_aktar import BASLIKLAR, satirlar
from src.raporlar import en_cok_harcanan, ozet

def pdf_aktar(df, yol):
    klasor = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
    pdfmetrics.registerFont(TTFont("DejaVu", str(klasor / "DejaVuSans.ttf")))
    stiller = getSampleStyleSheet()
    for ad in ("Title", "Normal", "Heading2"):
        stiller[ad].fontName = "DejaVu"

    def tablo(veri, genislik):
        t = Table(veri, colWidths=genislik, repeatRows=1)
        t.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), "DejaVu"),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        return t

    icerik = [Paragraph("FinTrack Finans Raporu", stiller["Title"])]
    en_cok = en_cok_harcanan(df)
    if en_cok:
        metin = f"En çok harcanan kategori: {escape(en_cok[0])} ({en_cok[1]:.2f} TL)"
        icerik.append(Paragraph(metin, stiller["Normal"]))
    icerik.append(Paragraph("Aylık Özet", stiller["Heading2"]))
    aylik = [[s.donem, f"{s.gelir:.2f}", f"{s.gider:.2f}", f"{s.net:.2f}"] for s in ozet(df).itertuples()]
    icerik.append(tablo([["Dönem", "Gelir", "Gider", "Net"]] + aylik, [110] * 4))
    icerik += [Spacer(1, 12), Paragraph("İşlemler", stiller["Heading2"])]
    govde = [
        [t, tur, Paragraph(escape(k), stiller["Normal"]), f"{m:.2f}", Paragraph(escape(a), stiller["Normal"])]
        for t, tur, k, m, a in satirlar(df)
    ]
    icerik.append(tablo([BASLIKLAR] + govde, [65, 40, 100, 70, 175]))
    SimpleDocTemplate(str(yol)).build(icerik)
