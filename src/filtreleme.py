import pandas as pd


def filtrele(df, baslangic=None, bitis=None, tur=None, kategori=None, metin=None):
    if baslangic:
        df = df[df["tarih"] >= pd.to_datetime(baslangic, format="%Y-%m-%d")]
    if bitis:
        df = df[df["tarih"] < pd.to_datetime(bitis, format="%Y-%m-%d") + pd.Timedelta(days=1)]
    if tur:
        df = df[df["tur"] == tur]
    if kategori:
        df = df[df["kategori"] == kategori]
    if metin:
        df = df[df["aciklama"].str.contains(metin, case=False, regex=False)]
    return df
