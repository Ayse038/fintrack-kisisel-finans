from src.data.database import veritabani_hazirla, baglanti_ac
from src.core.auth import kayit_ol
from src.core.islemler import islem_ekle


def ornek_db(db_yolu):
    veritabani_hazirla(db_yolu)

    kullanici_id = kayit_ol(
        "testkullanici", "test123", db_yolu
    )

    with baglanti_ac(db_yolu) as baglanti:
        baglanti.executemany(
            "INSERT INTO kategoriler (ad, tur) VALUES (?, ?)",
            [
                ("Maaş", "gelir"),
                ("Market", "gider"),
                ("Fatura", "gider")
            ]
        )

    islemler = [
        ("gelir", 20000, 1, "2026-11-01", "Maaş"),
        ("gider", 3500, 2, "2026-11-05", "Market"),
        ("gelir", 20000, 1, "2026-12-01", "Maaş"),
        ("gider", 4200, 2, "2026-12-05", "Market"),
        ("gider", 900, 3, "2026-12-10", "Fatura")
    ]

    for tur, tutar, kategori_id, tarih, aciklama in islemler:
        islem_ekle(
            kullanici_id,
            tur,
            tutar,
            kategori_id,
            tarih,
            aciklama,
            db_yolu
        )