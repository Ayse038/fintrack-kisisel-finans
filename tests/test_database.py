"""database.py testleri. Her test geçici bir veritabanı dosyası kullanır, gerçek fintrack.db'ye dokunmaz."""
from pathlib import Path

import pytest

from src.data.database import VeritabaniHatasi, baglanti_ac, veritabani_hazirla

KULLANICI_EKLE = "INSERT INTO kullanicilar (kullanici_adi, sifre_hash, tuz) VALUES (?, ?, ?)"
KATEGORI_EKLE = "INSERT INTO kategoriler (ad, tur) VALUES (?, ?)"
ISLEM_EKLE = (
    "INSERT INTO islemler (kullanici_id, tur, tutar, kategori_id, tarih) "
    "VALUES (?, ?, ?, ?, ?)"
)


@pytest.fixture
def db_yolu(tmp_path: Path) -> Path:
    """Tabloları hazır, boş bir test veritabanı."""
    yol = tmp_path / "test.db"
    veritabani_hazirla(yol)
    return yol


def test_dort_tablo_olusur(db_yolu: Path) -> None:
    with baglanti_ac(db_yolu) as baglanti:
        satirlar = baglanti.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        tablolar = {satir["name"] for satir in satirlar}
    assert {"kullanicilar", "kategoriler", "islemler", "butceler"} <= tablolar


def test_hazirla_iki_kez_cagrilinca_hata_vermez(db_yolu: Path) -> None:
    veritabani_hazirla(db_yolu)


def test_ayni_kullanici_adi_eklenemez(db_yolu: Path) -> None:
    with baglanti_ac(db_yolu) as baglanti:
        baglanti.execute(KULLANICI_EKLE, ("ayse", "hash", "tuz"))
    with pytest.raises(VeritabaniHatasi):
        with baglanti_ac(db_yolu) as baglanti:
            baglanti.execute(KULLANICI_EKLE, ("ayse", "baska", "tuz2"))


def test_olmayan_kullaniciya_islem_eklenemez(db_yolu: Path) -> None:
    with baglanti_ac(db_yolu) as baglanti:
        baglanti.execute(KATEGORI_EKLE, ("Market", "gider"))
    with pytest.raises(VeritabaniHatasi):
        with baglanti_ac(db_yolu) as baglanti:
            baglanti.execute(ISLEM_EKLE, (999, "gider", 50.0, 1, "2026-12-01"))


@pytest.mark.parametrize("tutar", [0, -10.0])
def test_sifir_ya_da_negatif_tutar_reddedilir(db_yolu: Path, tutar: float) -> None:
    with baglanti_ac(db_yolu) as baglanti:
        baglanti.execute(KULLANICI_EKLE, ("ayse", "hash", "tuz"))
        baglanti.execute(KATEGORI_EKLE, ("Market", "gider"))
    with pytest.raises(VeritabaniHatasi):
        with baglanti_ac(db_yolu) as baglanti:
            baglanti.execute(ISLEM_EKLE, (1, "gider", tutar, 1, "2026-12-01"))


def test_hata_olunca_ayni_blogdaki_kayit_geri_alinir(db_yolu: Path) -> None:
    with pytest.raises(VeritabaniHatasi):
        with baglanti_ac(db_yolu) as baglanti:
            baglanti.execute(KULLANICI_EKLE, ("ali", "hash", "tuz"))  # geçerli
            baglanti.execute(KATEGORI_EKLE, ("Market", "yanlis_tur"))  # CHECK hatası
    with baglanti_ac(db_yolu) as baglanti:
        sayi = baglanti.execute("SELECT COUNT(*) AS sayi FROM kullanicilar").fetchone()["sayi"]
    assert sayi == 0


def test_olmayan_klasordeki_veritabanina_baglanilamaz(tmp_path: Path) -> None:
    olmayan_yol = tmp_path / "yok" / "test.db"
    with pytest.raises(VeritabaniHatasi):
        veritabani_hazirla(olmayan_yol)
