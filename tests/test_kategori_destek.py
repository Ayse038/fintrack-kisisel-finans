"""Varsayılan kategoriler ve kategori seçeneklerinin testleri ."""
from pathlib import Path

import pytest

from src.data.database import (
    VARSAYILAN_KATEGORILER,
    baglanti_ac,
    kategori_secenekleri,
    varsayilan_kategorileri_ekle,
    veritabani_hazirla,
)


@pytest.fixture
def db_yolu(tmp_path: Path) -> Path:
    yol = tmp_path / "test.db"
    veritabani_hazirla(yol)
    return yol


def _kategori_sayisi(db_yolu: Path) -> int:
    with baglanti_ac(db_yolu) as baglanti:
        return baglanti.execute("SELECT COUNT(*) AS sayi FROM kategoriler").fetchone()["sayi"]


def test_varsayilan_kategoriler_eklenir(db_yolu: Path) -> None:
    varsayilan_kategorileri_ekle(db_yolu)
    assert _kategori_sayisi(db_yolu) == len(VARSAYILAN_KATEGORILER)


def test_iki_kez_cagirinca_tekrar_etmez(db_yolu: Path) -> None:
    varsayilan_kategorileri_ekle(db_yolu)
    varsayilan_kategorileri_ekle(db_yolu)
    assert _kategori_sayisi(db_yolu) == len(VARSAYILAN_KATEGORILER)


def test_var_olan_kategori_ile_cakismaz(db_yolu: Path) -> None:
    with baglanti_ac(db_yolu) as baglanti:  # örneğin Ezgi'nin kodu önceden 'Market' eklemiş olsun
        baglanti.execute("INSERT INTO kategoriler (ad, tur) VALUES ('Market', 'gider')")
    varsayilan_kategorileri_ekle(db_yolu)
    assert _kategori_sayisi(db_yolu) == len(VARSAYILAN_KATEGORILER)


def test_secenekler_sadece_istenen_turu_getirir(db_yolu: Path) -> None:
    varsayilan_kategorileri_ekle(db_yolu)
    gelirler = kategori_secenekleri("gelir", db_yolu)
    giderler = kategori_secenekleri("gider", db_yolu)
    assert "Maaş" in gelirler and "Market" not in gelirler
    assert "Market" in giderler and "Maaş" not in giderler
    assert all(isinstance(kategori_id, int) for kategori_id in gelirler.values())


def test_kategori_yokken_bos_sozluk_doner(db_yolu: Path) -> None:
    assert kategori_secenekleri("gider", db_yolu) == {}


def test_bilinmeyen_tur_bos_sozluk_doner(db_yolu: Path) -> None:
    varsayilan_kategorileri_ekle(db_yolu)
    assert kategori_secenekleri("baska", db_yolu) == {}
