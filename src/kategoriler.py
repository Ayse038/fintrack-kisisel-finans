import sqlite3

from src.data.kisi2_sorgular import _baglan


def kategorileri_getir(db_yolu, kullanici_id):
    with _baglan(db_yolu) as b:
        return b.execute(
            "SELECT id, ad, tur FROM kategoriler WHERE kullanici_id = ? ORDER BY tur, ad",
            (kullanici_id,),
        ).fetchall()


def kategori_ekle(db_yolu, kullanici_id, ad, tur):
    ad = ad.strip()
    if not ad:
        raise ValueError("Kategori adı boş olamaz.")
    if tur not in ("gelir", "gider"):
        raise ValueError("Tür 'gelir' veya 'gider' olmalı.")
    mevcut = kategorileri_getir(db_yolu, kullanici_id)
    if any(a.casefold() == ad.casefold() and t == tur for _, a, t in mevcut):
        raise ValueError("Bu kategori zaten var.")
    with _baglan(db_yolu) as b, b:
        b.execute(
            "INSERT INTO kategoriler (kullanici_id, ad, tur) VALUES (?, ?, ?)",
            (kullanici_id, ad, tur),
        )


def kategori_sil(db_yolu, kullanici_id, kategori_id):
    try:
        with _baglan(db_yolu) as b, b:
            sayi = b.execute(
                "SELECT COUNT(*) FROM islemler WHERE kategori_id = ? AND kullanici_id = ?",
                (kategori_id, kullanici_id),
            ).fetchone()[0]
            if sayi:
                raise ValueError(f"Bu kategoride {sayi} işlem var, silinemez.")
            b.execute(
                "DELETE FROM kategoriler WHERE id = ? AND kullanici_id = ?",
                (kategori_id, kullanici_id),
            )
    except sqlite3.IntegrityError as hata:
        raise ValueError("Kategori başka bir kayıtta kullanılıyor, silinemez.") from hata
