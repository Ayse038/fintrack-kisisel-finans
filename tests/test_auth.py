"""auth.py testleri. Her test geçici bir veritabanı kullanır, gerçek fintrack.db'ye dokunmaz."""
from pathlib import Path

import pytest

from src.core.auth import KayitHatasi, giris_yap, kayit_ol
from src.data.database import baglanti_ac, veritabani_hazirla


@pytest.fixture
def db_yolu(tmp_path: Path) -> Path:
    """Tabloları hazır, boş bir test veritabanı."""
    yol = tmp_path / "test.db"
    veritabani_hazirla(yol)
    return yol


def test_kayit_olan_dogru_sifreyle_girer(db_yolu: Path) -> None:
    kullanici_id = kayit_ol("ayse", "gizli123", db_yolu)
    assert giris_yap("ayse", "gizli123", db_yolu) == kullanici_id


def test_yanlis_sifreyle_giris_olmaz(db_yolu: Path) -> None:
    kayit_ol("ayse", "gizli123", db_yolu)
    assert giris_yap("ayse", "yanlis999", db_yolu) is None


def test_olmayan_kullanici_giris_yapamaz(db_yolu: Path) -> None:
    assert giris_yap("kimse", "gizli123", db_yolu) is None


def test_ayni_kullanici_adi_iki_kez_alinamaz(db_yolu: Path) -> None:
    kayit_ol("ayse", "gizli123", db_yolu)
    with pytest.raises(KayitHatasi):
        kayit_ol("ayse", "baska456", db_yolu)


@pytest.mark.parametrize(
    ("kullanici_adi", "sifre"),
    [
        ("ab", "gizli123"),         # kullanıcı adı çok kısa
        ("", "gizli123"),           # boş kullanıcı adı
        ("   ", "gizli123"),        # sadece boşluk
        ("ayse ak", "gizli123"),    # boşluk içeriyor
        ("ayse!", "gizli123"),      # özel karakter
        ("ayse", "12345"),          # şifre çok kısa
        ("ayse", ""),               # boş şifre
    ],
)
def test_gecersiz_kayit_reddedilir(db_yolu: Path, kullanici_adi: str, sifre: str) -> None:
    with pytest.raises(KayitHatasi):
        kayit_ol(kullanici_adi, sifre, db_yolu)


def test_basindaki_sondaki_bosluk_onemsenmez(db_yolu: Path) -> None:
    kullanici_id = kayit_ol("  ayse  ", "gizli123", db_yolu)
    assert giris_yap("ayse", "gizli123", db_yolu) == kullanici_id


def test_turkce_karakterli_kullanici_adi_ve_sifre_calisir(db_yolu: Path) -> None:
    kullanici_id = kayit_ol("şeyma", "şifreÇ123", db_yolu)
    assert giris_yap("şeyma", "şifreÇ123", db_yolu) == kullanici_id


def test_sifre_duz_metin_saklanmaz(db_yolu: Path) -> None:
    kayit_ol("ayse", "gizli123", db_yolu)
    with baglanti_ac(db_yolu) as baglanti:
        satir = baglanti.execute("SELECT sifre_hash, tuz FROM kullanicilar").fetchone()
    assert "gizli123" not in satir["sifre_hash"]
    assert "gizli123" not in satir["tuz"]


def test_ayni_sifreli_iki_kullanicinin_hash_i_farkli_olur(db_yolu: Path) -> None:
    kayit_ol("ayse", "gizli123", db_yolu)
    kayit_ol("ezgi", "gizli123", db_yolu)
    with baglanti_ac(db_yolu) as baglanti:
        hashler = [satir["sifre_hash"] for satir in baglanti.execute("SELECT sifre_hash FROM kullanicilar")]
    assert hashler[0] != hashler[1]  # tuz her kullanıcıda farklı olduğu için
