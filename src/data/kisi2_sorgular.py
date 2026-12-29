import sqlite3
from contextlib import closing

import pandas as pd

KOLONLAR = ["id", "tarih", "tur", "kategori", "tutar", "aciklama"]


def _baglan(db_yolu):
    baglanti = sqlite3.connect(db_yolu)
    baglanti.execute("PRAGMA foreign_keys = ON")
    return closing(baglanti)


def islemleri_getir(db_yolu, kullanici_id):
    sorgu = """
        SELECT i.id, i.tarih, i.tur, COALESCE(k.ad, 'Kategorisiz') AS kategori,
               i.tutar, COALESCE(i.aciklama, '') AS aciklama
        FROM islemler i LEFT JOIN kategoriler k ON k.id = i.kategori_id
        WHERE i.kullanici_id = ?
        ORDER BY i.tarih DESC, i.id DESC
    """
    with _baglan(db_yolu) as b:
        df = pd.read_sql_query(sorgu, b, params=(kullanici_id,))
    df["tarih"] = pd.to_datetime(df["tarih"], format="mixed")
    df["tutar"] = df["tutar"].astype(float)
    return df[KOLONLAR]
