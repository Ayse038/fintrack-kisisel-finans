"""butce.py testleri. Her test geçici bir veritabanı kullanır, gerçek fintrack.db'ye dokunmaz."""
from pathlib import Path

import pytest

from src.core.butce import (
    DURUM_SUTUNLARI,
    ButceHatasi,
    ay_araligi,
    butce_belirle,
    butce_durumu,
    butce_sil,
    kategori_butce_uyarisi,
)
from src.core.islemler import islem_ekle
from src.data.database import baglanti_ac, veritabani_hazirla

KULLANICI = 1
DIGER_KULLANICI = 2
MARKET = 1
ULASIM = 2
MAAS = 3
AY = "2026-12"


@pytest.fixture
def db_yolu(tmp_path: Path) -> Path:
    """İki kullanıcılı; Market ve Ulaşım (gider), Maaş (gelir) kategorili test veritabanı."""
    yol = tmp_path / "test.db"
    veritabani_hazirla(yol)
    with baglanti_ac(yol) as baglanti:
        baglanti.execute("INSERT INTO kullanicilar (kullanici_adi, sifre_hash, tuz) VALUES ('ayse', 'h', 't')")
        baglanti.execute("INSERT INTO kullanicilar (kullanici_adi, sifre_hash, tuz) VALUES ('ezgi', 'h', 't')")
        baglanti.execute("INSERT INTO kategoriler (ad, tur) VALUES ('Market', 'gider')")
        baglanti.execute("INSERT INTO kategoriler (ad, tur) VALUES ('Ulaşım', 'gider')")
        baglanti.execute("INSERT INTO kategoriler (ad, tur) VALUES ('Maaş', 'gelir')")
    return yol


def _gider(db_yolu: Path, tutar: float, tarih: str, kategori: int = MARKET, kullanici: int = KULLANICI) -> None:
    islem_ekle(kullanici, "gider", tutar, kategori, tarih, "", db_yolu)


# ---------- ay_araligi ----------
def test_ay_araligi_normal_ay() -> None:
    assert ay_araligi("2026-11") == ("2026-11-01", "2026-12-01")


def test_ay_araligi_aralik_ayi_yil_atlar() -> None:
    assert ay_araligi("2026-12") == ("2026-12-01", "2027-01-01")


@pytest.mark.parametrize("ay", ["", "2026-13", "2026-00", "2026/12", "26-12", "2026-1", "0000-05", None])
def test_gecersiz_ay_reddedilir(ay: object) -> None:
    with pytest.raises(ButceHatasi):
        ay_araligi(ay)  # type: ignore[arg-type]


# ---------- belirleme / güncelleme / silme ----------
def test_belirlenen_butce_durumda_gorunur(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 2000, db_yolu)
    durum = butce_durumu(KULLANICI, AY, db_yolu)
    assert len(durum) == 1
    satir = durum.iloc[0]
    assert satir["kategori"] == "Market"
    assert satir["aylik_limit"] == 2000
    assert satir["harcama"] == 0
    assert satir["kalan"] == 2000
    assert not satir["asildi"]


def test_ayni_kategoriye_ikinci_limit_gunceller(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 2000, db_yolu)
    butce_belirle(KULLANICI, MARKET, 3500, db_yolu)
    durum = butce_durumu(KULLANICI, AY, db_yolu)
    assert len(durum) == 1               # yeni satır eklenmez
    assert durum.iloc[0]["aylik_limit"] == 3500


@pytest.mark.parametrize("limit", [0, -100, float("nan"), float("inf"), "2000", None, True])
def test_gecersiz_limit_reddedilir(db_yolu: Path, limit: object) -> None:
    with pytest.raises(ButceHatasi):
        butce_belirle(KULLANICI, MARKET, limit, db_yolu)  # type: ignore[arg-type]


def test_olmayan_kategoriye_butce_konmaz(db_yolu: Path) -> None:
    with pytest.raises(ButceHatasi):
        butce_belirle(KULLANICI, 999, 1000, db_yolu)


def test_gelir_kategorisine_butce_konmaz(db_yolu: Path) -> None:
    with pytest.raises(ButceHatasi):
        butce_belirle(KULLANICI, MAAS, 1000, db_yolu)


def test_butce_silinir(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 2000, db_yolu)
    butce_sil(KULLANICI, MARKET, db_yolu)
    assert butce_durumu(KULLANICI, AY, db_yolu).empty


def test_olmayan_butce_silinemez(db_yolu: Path) -> None:
    with pytest.raises(ButceHatasi):
        butce_sil(KULLANICI, MARKET, db_yolu)


def test_baskasinin_butcesi_silinemez(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 2000, db_yolu)
    with pytest.raises(ButceHatasi):
        butce_sil(DIGER_KULLANICI, MARKET, db_yolu)
    assert len(butce_durumu(KULLANICI, AY, db_yolu)) == 1


# ---------- durum hesabı ----------
def test_durum_bos_ama_sutunlu_doner(db_yolu: Path) -> None:
    durum = butce_durumu(KULLANICI, AY, db_yolu)
    assert durum.empty
    assert tuple(durum.columns) == DURUM_SUTUNLARI


def test_harcama_limitle_karsilastirilir(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 1000, db_yolu)
    _gider(db_yolu, 250, "2026-12-03")
    _gider(db_yolu, 250, "2026-12-20")
    satir = butce_durumu(KULLANICI, AY, db_yolu).iloc[0]
    assert satir["harcama"] == 500
    assert satir["kalan"] == 500
    assert satir["yuzde"] == 50.0
    assert not satir["asildi"]


def test_limit_asilinca_asildi_isaretlenir(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 1000, db_yolu)
    _gider(db_yolu, 1200, "2026-12-10")
    satir = butce_durumu(KULLANICI, AY, db_yolu).iloc[0]
    assert satir["asildi"]
    assert satir["kalan"] == -200


def test_limite_tam_esitse_asilmis_sayilmaz(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 1000, db_yolu)
    _gider(db_yolu, 1000, "2026-12-10")
    assert not butce_durumu(KULLANICI, AY, db_yolu).iloc[0]["asildi"]


def test_sadece_o_ayin_harcamasi_sayilir(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 1000, db_yolu)
    _gider(db_yolu, 100, "2026-11-30")   # önceki ayın son günü: sayılmaz
    _gider(db_yolu, 200, "2026-12-01")   # ayın ilk günü: sayılır
    _gider(db_yolu, 300, "2026-12-31")   # ayın son günü: sayılır
    _gider(db_yolu, 400, "2027-01-01")   # sonraki ayın ilk günü: sayılmaz
    assert butce_durumu(KULLANICI, AY, db_yolu).iloc[0]["harcama"] == 500


def test_baska_kategorinin_harcamasi_karismaz(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 1000, db_yolu)
    _gider(db_yolu, 400, "2026-12-05", kategori=ULASIM)
    assert butce_durumu(KULLANICI, AY, db_yolu).iloc[0]["harcama"] == 0


def test_baska_kullanicinin_harcamasi_karismaz(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 1000, db_yolu)
    _gider(db_yolu, 400, "2026-12-05", kullanici=DIGER_KULLANICI)
    assert butce_durumu(KULLANICI, AY, db_yolu).iloc[0]["harcama"] == 0


def test_birden_fazla_butce_kategori_adina_gore_siralanir(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, ULASIM, 500, db_yolu)
    butce_belirle(KULLANICI, MARKET, 2000, db_yolu)
    assert list(butce_durumu(KULLANICI, AY, db_yolu)["kategori"]) == ["Market", "Ulaşım"]


def test_durumda_gecersiz_ay_reddedilir(db_yolu: Path) -> None:
    with pytest.raises(ButceHatasi):
        butce_durumu(KULLANICI, "aralık", db_yolu)


# ---------- uyarı ----------
def test_butce_yoksa_uyari_yok(db_yolu: Path) -> None:
    _gider(db_yolu, 5000, "2026-12-05")
    assert kategori_butce_uyarisi(KULLANICI, MARKET, "2026-12-05", db_yolu) is None


def test_harcama_azken_uyari_yok(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 1000, db_yolu)
    _gider(db_yolu, 500, "2026-12-05")
    assert kategori_butce_uyarisi(KULLANICI, MARKET, "2026-12-05", db_yolu) is None


def test_esik_asilinca_dikkat_uyarisi_verilir(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 1000, db_yolu)
    _gider(db_yolu, 850, "2026-12-05")
    uyari = kategori_butce_uyarisi(KULLANICI, MARKET, "2026-12-05", db_yolu)
    assert uyari is not None and "Dikkat" in uyari and "85" in uyari


def test_limit_asilinca_asim_uyarisi_verilir(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 1000, db_yolu)
    _gider(db_yolu, 1100, "2026-12-05")
    uyari = kategori_butce_uyarisi(KULLANICI, MARKET, "2026-12-05", db_yolu)
    assert uyari is not None and "aşıldı" in uyari and "Market" in uyari


def test_uyari_sadece_islemin_ayini_dikkate_alir(db_yolu: Path) -> None:
    butce_belirle(KULLANICI, MARKET, 1000, db_yolu)
    _gider(db_yolu, 1100, "2026-11-05")  # geçen ay aşılmış
    _gider(db_yolu, 100, "2026-12-05")
    assert kategori_butce_uyarisi(KULLANICI, MARKET, "2026-12-05", db_yolu) is None
