from openpyxl import Workbook
from openpyxl.styles import Font
from openpyxl.styles.numbers import FORMAT_NUMBER_COMMA_SEPARATED1

from src.raporlar import ozet

BASLIKLAR = ["Tarih", "Tür", "Kategori", "Tutar (TL)", "Açıklama"]


def satirlar(df):
    return [
        [s.tarih.strftime("%Y-%m-%d"), s.tur, s.kategori, round(s.tutar, 2), s.aciklama]
        for s in df.itertuples()
    ]


def excel_aktar(df, yol):
    kitap = Workbook()
    islemler = kitap.active
    islemler.title = "İşlemler"
    islemler.append(BASLIKLAR)
    for satir in satirlar(df):
        islemler.append(satir)
        for hucre in islemler[islemler.max_row]:
            if isinstance(hucre.value, str):
                hucre.data_type = "s"
    aylik = kitap.create_sheet("Aylık Özet")
    aylik.append(["Dönem", "Gelir", "Gider", "Net"])
    for satir in ozet(df).itertuples(index=False):
        aylik.append(list(satir))
    for sayfa in (islemler, aylik):
        sayfa.freeze_panes = "A2"
        for hucre in sayfa[1]:
            hucre.font = Font(bold=True)
        for harf in "ABCDE":
            sayfa.column_dimensions[harf].width = 18
    for satir in islemler.iter_rows(min_row=2, min_col=4, max_col=4):
        satir[0].number_format = FORMAT_NUMBER_COMMA_SEPARATED1
    for satir in aylik.iter_rows(min_row=2, min_col=2, max_col=4):
        for hucre in satir:
            hucre.number_format = FORMAT_NUMBER_COMMA_SEPARATED1
    kitap.save(yol)
