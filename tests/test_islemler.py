"""islemler.py testleri. Her test geçici bir veritabanı kullanır, gerçek fintrack.db'ye dokunmaz."""
from pathlib import Path

import pytest

from src.core.islemler import (
    SUTUNLAR,
    IslemHatasi,
    islem_ekle,
    islem_guncelle,
    islem_sil,
    islemleri_getir,
)
from src.data.database import baglanti_ac, veritabani_hazirla

KULLANICI = 1
DIGER_KULLANICI = 2
GIDER_KATEGORI = 1
GELIR_KATEGORI = 2


@pytest.fixture
def db_yolu(tmp_path: Path) -> Path:
    """İki kullanıcılı, bir gider ve bir gelir kategorisi hazır test veritabanı."""
    yol = tmp_path / "test.db"
    veritabani_hazirla(yol)
    with baglanti_ac(yol) as baglanti:
        baglanti.execute("INSERT INTO kullanicilar (kullanici_adi, sifre_hash, tuz) VALUES ('ayse', 'h', 't')")
        baglanti.execute("INSERT INTO kullanicilar (kullanici_adi, sifre_hash, tuz) VALUES ('ezgi', 'h', 't')")
        baglanti.execute("INSERT INTO kategoriler (ad, tur) VALUES ('Market', 'gider')")
        baglanti.execute("INSERT INTO kategoriler (ad, tur) VALUES ('Maaş', 'gelir')")
    return yol


def _gider_ekle(db_yolu: Path, tutar: float = 100.0, tarih: str = "2026-12-01", kullanici: int = KULLANICI) -> int:
    return islem_ekle(kullanici, "gider", tutar, GIDER_KATEGORI, tarih, "test", db_yolu)


# ---------- ekleme ve listeleme ----------
def test_eklenen_islem_listede_gorunur(db_yolu: Path) -> None:
    islem_id = islem_ekle(KULLANICI, "gider", 125.5, GIDER_KATEGORI, "2026-12-01", "  haftalık alışveriş ", db_yolu)
    df = islemleri_getir(KULLANICI, db_yolu=db_yolu)
    assert len(df) == 1
    satir = df.iloc[0]
    assert satir["id"] == islem_id
    assert satir["tur"] == "gider"
    assert satir["tutar"] == 125.5
    assert satir["kategori"] == "Market"       # id değil, kategori adı gelir (sözleşme)
    assert satir["tarih"] == "2026-12-01"
    assert satir["aciklama"] == "haftalık alışveriş"  # baştaki/sondaki boşluk temizlenir


def test_sutunlar_sozlesmedeki_gibi(db_yolu: Path) -> None:
    _gider_ekle(db_yolu)
    assert tuple(islemleri_getir(KULLANICI, db_yolu=db_yolu).columns) == SUTUNLAR


def test_islem_yokken_bos_ama_sutunlu_tablo_doner(db_yolu: Path) -> None:
    df = islemleri_getir(KULLANICI, db_yolu=db_yolu)
    assert df.empty
    assert tuple(df.columns) == SUTUNLAR


def test_islemler_yeniden_eskiye_siralanir(db_yolu: Path) -> None:
    _gider_ekle(db_yolu, tarih="2026-11-05")
    _gider_ekle(db_yolu, tarih="2026-12-20")
    _gider_ekle(db_yolu, tarih="2026-12-01")
    assert list(islemleri_getir(KULLANICI, db_yolu=db_yolu)["tarih"]) == ["2026-12-20", "2026-12-01", "2026-11-05"]


def test_kullanici_sadece_kendi_islemlerini_gorur(db_yolu: Path) -> None:
    _gider_ekle(db_yolu, kullanici=KULLANICI)
    _gider_ekle(db_yolu, kullanici=DIGER_KULLANICI)
    assert len(islemleri_getir(KULLANICI, db_yolu=db_yolu)) == 1
    assert len(islemleri_getir(DIGER_KULLANICI, db_yolu=db_yolu)) == 1


def test_tarih_araligi_iki_ucu_dahil_filtrelenir(db_yolu: Path) -> None:
    for tarih in ("2026-10-31", "2026-11-01", "2026-11-15", "2026-11-30", "2026-12-01"):
        _gider_ekle(db_yolu, tarih=tarih)
    df = islemleri_getir(KULLANICI, "2026-11-01", "2026-11-30", db_yolu)
    assert sorted(df["tarih"]) == ["2026-11-01", "2026-11-15", "2026-11-30"]


def test_sadece_baslangic_verilebilir(db_yolu: Path) -> None:
    _gider_ekle(db_yolu, tarih="2026-10-01")
    _gider_ekle(db_yolu, tarih="2026-12-01")
    assert list(islemleri_getir(KULLANICI, baslangic="2026-11-01", db_yolu=db_yolu)["tarih"]) == ["2026-12-01"]


def test_bozuk_filtre_tarihi_reddedilir(db_yolu: Path) -> None:
    with pytest.raises(IslemHatasi):
        islemleri_getir(KULLANICI, baslangic="dün", db_yolu=db_yolu)


# ---------- geçersiz girişler ----------
@pytest.mark.parametrize("tutar", [0, -10, -0.01, float("nan"), float("inf"), "100", None, True])
def test_gecersiz_tutar_reddedilir(db_yolu: Path, tutar: object) -> None:
    with pytest.raises(IslemHatasi):
        islem_ekle(KULLANICI, "gider", tutar, GIDER_KATEGORI, "2026-12-01", "", db_yolu)  # type: ignore[arg-type]


@pytest.mark.parametrize("tarih", ["", "bugün", "2026-13-01", "2026-02-30", "2026-1-5", "01.12.2026", "20261201", None])
def test_gecersiz_tarih_reddedilir(db_yolu: Path, tarih: object) -> None:
    with pytest.raises(IslemHatasi):
        islem_ekle(KULLANICI, "gider", 50, GIDER_KATEGORI, tarih, "", db_yolu)  # type: ignore[arg-type]


@pytest.mark.parametrize("tur", ["", "Gider", "borç", None])
def test_gecersiz_tur_reddedilir(db_yolu: Path, tur: object) -> None:
    with pytest.raises(IslemHatasi):
        islem_ekle(KULLANICI, tur, 50, GIDER_KATEGORI, "2026-12-01", "", db_yolu)  # type: ignore[arg-type]


def test_olmayan_kategori_reddedilir(db_yolu: Path) -> None:
    with pytest.raises(IslemHatasi):
        islem_ekle(KULLANICI, "gider", 50, 999, "2026-12-01", "", db_yolu)


def test_tur_ile_uyumsuz_kategori_reddedilir(db_yolu: Path) -> None:
    with pytest.raises(IslemHatasi):  # 'gider' işlemi, 'gelir' kategorisiyle
        islem_ekle(KULLANICI, "gider", 50, GELIR_KATEGORI, "2026-12-01", "", db_yolu)


def test_cok_uzun_aciklama_reddedilir(db_yolu: Path) -> None:
    with pytest.raises(IslemHatasi):
        islem_ekle(KULLANICI, "gider", 50, GIDER_KATEGORI, "2026-12-01", "a" * 201, db_yolu)


def test_reddedilen_islem_veritabanina_yazilmaz(db_yolu: Path) -> None:
    with pytest.raises(IslemHatasi):
        islem_ekle(KULLANICI, "gider", -5, GIDER_KATEGORI, "2026-12-01", "", db_yolu)
    assert islemleri_getir(KULLANICI, db_yolu=db_yolu).empty


# ---------- güncelleme ve silme ----------
def test_guncellenen_islem_yeni_degerleri_gosterir(db_yolu: Path) -> None:
    islem_id = _gider_ekle(db_yolu)
    islem_guncelle(islem_id, KULLANICI, "gelir", 3000, GELIR_KATEGORI, "2026-12-05", "maaş", db_yolu)
    satir = islemleri_getir(KULLANICI, db_yolu=db_yolu).iloc[0]
    assert (satir["tur"], satir["tutar"], satir["kategori"], satir["tarih"]) == ("gelir", 3000, "Maaş", "2026-12-05")


def test_baskasinin_islemi_guncellenemez(db_yolu: Path) -> None:
    islem_id = _gider_ekle(db_yolu, kullanici=KULLANICI)
    with pytest.raises(IslemHatasi):
        islem_guncelle(islem_id, DIGER_KULLANICI, "gider", 1, GIDER_KATEGORI, "2026-12-05", "", db_yolu)
    assert islemleri_getir(KULLANICI, db_yolu=db_yolu).iloc[0]["tutar"] == 100.0  # değişmedi


def test_gecersiz_guncelleme_eski_degeri_korur(db_yolu: Path) -> None:
    islem_id = _gider_ekle(db_yolu)
    with pytest.raises(IslemHatasi):
        islem_guncelle(islem_id, KULLANICI, "gider", -1, GIDER_KATEGORI, "2026-12-05", "", db_yolu)
    assert islemleri_getir(KULLANICI, db_yolu=db_yolu).iloc[0]["tutar"] == 100.0


def test_islem_silinir(db_yolu: Path) -> None:
    islem_id = _gider_ekle(db_yolu)
    islem_sil(islem_id, KULLANICI, db_yolu)
    assert islemleri_getir(KULLANICI, db_yolu=db_yolu).empty


def test_baskasinin_islemi_silinemez(db_yolu: Path) -> None:
    islem_id = _gider_ekle(db_yolu, kullanici=KULLANICI)
    with pytest.raises(IslemHatasi):
        islem_sil(islem_id, DIGER_KULLANICI, db_yolu)
    assert len(islemleri_getir(KULLANICI, db_yolu=db_yolu)) == 1


def test_olmayan_islem_silinemez(db_yolu: Path) -> None:
    with pytest.raises(IslemHatasi):
        islem_sil(999, KULLANICI, db_yolu)
