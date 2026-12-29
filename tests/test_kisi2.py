import pytest

from kisi2_demo import ornek_db
from src.data.kisi2_sorgular import islemleri_getir
from src.kategoriler import kategori_ekle, kategori_sil, kategorileri_getir
from src.excel_aktar import excel_aktar
from src.pdf_aktar import pdf_aktar
from src.grafikler import gelir_gider_grafigi
from src.filtreleme import filtrele
from src.raporlar import en_cok_harcanan, ozet


@pytest.fixture
def db(tmp_path):
    yol = tmp_path / "test.db"
    ornek_db(yol)
    return yol


def test_rapor(db):
    df = islemleri_getir(db, 1)
    assert list(ozet(df)["net"]) == [16500, 14900]
    assert ozet(df, "yillik")["gider"].iloc[0] == 8600
    assert en_cok_harcanan(df) == ("Market", 7700)


def test_filtre(db):
    df = islemleri_getir(db, 1)
    assert len(filtrele(df, "2026-12-01", "2026-12-05")) == 2
    assert len(filtrele(df, tur="gider", kategori="Market")) == 2


def test_kategori(db):
    kategori_ekle(db, 1, "Kira", "gider")
    with pytest.raises(ValueError):
        kategori_ekle(db, 1, "kira", "gider")
    with pytest.raises(ValueError):
        kategori_sil(db, 1, 2)
    kira = next(i for i, ad, _ in kategorileri_getir(db, 1) if ad == "Kira")
    kategori_sil(db, 1, kira)
    assert len(kategorileri_getir(db, 1)) == 3


@pytest.mark.parametrize("kullanici", [1, 99])
def test_cikti(db, tmp_path, kullanici):
    df = islemleri_getir(db, kullanici)
    excel_aktar(df, tmp_path / "r.xlsx")
    pdf_aktar(df, tmp_path / "r.pdf")
    gelir_gider_grafigi(df)
    assert (tmp_path / "r.xlsx").stat().st_size > 0
    assert (tmp_path / "r.pdf").stat().st_size > 0
