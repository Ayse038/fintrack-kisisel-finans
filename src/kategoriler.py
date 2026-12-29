from src.data.database import baglanti_ac


def kategorileri_getir(db_yolu, kullanici_id):
    with baglanti_ac(db_yolu) as b:
        return b.execute(
            "SELECT id, ad, tur FROM kategoriler ORDER BY tur, ad"
        ).fetchall()


def kategori_ekle(db_yolu, kullanici_id, ad, tur):
    ad = ad.strip()

    if not ad:
        raise ValueError("Kategori adı boş olamaz.")

    if tur not in ("gelir", "gider"):
        raise ValueError("Geçersiz kategori türü.")

    with baglanti_ac(db_yolu) as b:
        mevcut = b.execute(
            "SELECT ad, tur FROM kategoriler"
        ).fetchall()

        if any(a.casefold() == ad.casefold() and t == tur
               for a, t in mevcut):
            raise ValueError("Bu kategori zaten var.")

        b.execute(
            "INSERT INTO kategoriler (ad, tur) VALUES (?, ?)",
            (ad, tur)
        )


def kategori_sil(db_yolu, kullanici_id, kategori_id):
    with baglanti_ac(db_yolu) as b:
        sayi = b.execute(
            "SELECT COUNT(*) FROM islemler WHERE kategori_id = ?",
            (kategori_id,)
        ).fetchone()[0]

        if sayi:
            raise ValueError("Bu kategoride işlem var, silinemez.")

        butce = b.execute(
            "SELECT COUNT(*) FROM butceler WHERE kategori_id = ?",
            (kategori_id,)
        ).fetchone()[0]

        if butce:
            raise ValueError("Bu kategori bütçede kullanılıyor.")

        b.execute(
            "DELETE FROM kategoriler WHERE id = ?",
            (kategori_id,)
        )