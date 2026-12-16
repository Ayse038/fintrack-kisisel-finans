"""Gelir/gider işlemleri: ekleme, silme, güncelleme ve listeleme.

Tüm sorgular parametreli (?) yazılır; kullanıcıdan gelen değer SQL metnine eklenmez.
Kurallara uymayan girişte IslemHatasi, veritabanı sorununda VeritabaniHatasi fırlatılır.
"""
import math
import re
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional

import pandas as pd

from src.data.database import VARSAYILAN_DB, baglanti_ac
from src.utils.logger import get_logger

# --- Ayarlar ---
GECERLI_TURLER: tuple[str, ...] = ("gelir", "gider")
TARIH_DESENI: str = r"^\d{4}-\d{2}-\d{2}$"   # YYYY-MM-DD (strptime tek haneli ay/günü de kabul eder, desen engeller)
TARIH_BICIMI: str = "%Y-%m-%d"
MAX_ACIKLAMA_UZUNLUGU: int = 200
SUTUNLAR: tuple[str, ...] = ("id", "tur", "tutar", "kategori", "tarih", "aciklama")
# ---------------

log = get_logger(__name__)


class IslemHatasi(Exception):
    """İşlem bilgileri kurallara uymuyorsa fırlatılır; mesajı kullanıcıya gösterilebilir."""


def _tarihi_dogrula(tarih: str, alan_adi: str = "Tarih") -> str:
    """YYYY-MM-DD biçimini ve gerçek bir takvim günü olmasını kontrol eder (örn. 2026-02-30 geçersiz)."""
    if not isinstance(tarih, str) or not re.match(TARIH_DESENI, tarih.strip()):
        raise IslemHatasi(f"{alan_adi} YYYY-AA-GG biçiminde olmalı (örn. 2026-12-31).")
    tarih = tarih.strip()
    try:
        datetime.strptime(tarih, TARIH_BICIMI)
    except ValueError as hata:
        raise IslemHatasi(f"{alan_adi} geçerli bir takvim günü değil.") from hata
    return tarih


def _tutari_dogrula(tutar: float) -> float:
    # bool, int'in alt sınıfıdır; True'yu 1 TL saymasın diye ayrıca elenir
    if isinstance(tutar, bool) or not isinstance(tutar, (int, float)):
        raise IslemHatasi("Tutar bir sayı olmalı.")
    if not math.isfinite(tutar):
        raise IslemHatasi("Tutar geçerli bir sayı olmalı.")
    if tutar <= 0:
        raise IslemHatasi("Tutar sıfırdan büyük olmalı.")
    return float(tutar)


def _turu_dogrula(tur: str) -> str:
    if tur not in GECERLI_TURLER:
        raise IslemHatasi("Tür 'gelir' ya da 'gider' olmalı.")
    return tur


def _aciklamayi_dogrula(aciklama: str) -> str:
    aciklama = (aciklama or "").strip()
    if len(aciklama) > MAX_ACIKLAMA_UZUNLUGU:
        raise IslemHatasi(f"Açıklama en fazla {MAX_ACIKLAMA_UZUNLUGU} karakter olabilir.")
    return aciklama


def _kategoriyi_dogrula(baglanti: sqlite3.Connection, kategori_id: int, tur: str) -> None:
    """Kategori var mı ve işlemin türüyle (gelir/gider) uyumlu mu kontrol eder."""
    satir = baglanti.execute("SELECT tur FROM kategoriler WHERE id = ?", (kategori_id,)).fetchone()
    if satir is None:
        raise IslemHatasi("Seçilen kategori bulunamadı.")
    if satir["tur"] != tur:
        raise IslemHatasi(f"Bu kategori '{satir['tur']}' türünde; '{tur}' işlemi için kullanılamaz.")


def islem_ekle(
    kullanici_id: int,
    tur: str,
    tutar: float,
    kategori_id: int,
    tarih: str,
    aciklama: str = "",
    db_yolu: Path = VARSAYILAN_DB,
) -> int:
    """Yeni işlem ekler ve işlemin id'sini döndürür."""
    tur = _turu_dogrula(tur)
    tutar = _tutari_dogrula(tutar)
    tarih = _tarihi_dogrula(tarih)
    aciklama = _aciklamayi_dogrula(aciklama)

    with baglanti_ac(db_yolu) as baglanti:
        _kategoriyi_dogrula(baglanti, kategori_id, tur)
        imlec = baglanti.execute(
            "INSERT INTO islemler (kullanici_id, tur, tutar, kategori_id, tarih, aciklama) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (kullanici_id, tur, tutar, kategori_id, tarih, aciklama),
        )
        islem_id = imlec.lastrowid

    log.info("İşlem eklendi: id=%s kullanici_id=%s tur=%s", islem_id, kullanici_id, tur)
    return islem_id


def islem_guncelle(
    islem_id: int,
    kullanici_id: int,
    tur: str,
    tutar: float,
    kategori_id: int,
    tarih: str,
    aciklama: str = "",
    db_yolu: Path = VARSAYILAN_DB,
) -> None:
    """Kullanıcının kendi işlemini günceller. İşlem yoksa ya da başkasınaysa IslemHatasi fırlatır."""
    tur = _turu_dogrula(tur)
    tutar = _tutari_dogrula(tutar)
    tarih = _tarihi_dogrula(tarih)
    aciklama = _aciklamayi_dogrula(aciklama)

    with baglanti_ac(db_yolu) as baglanti:
        _kategoriyi_dogrula(baglanti, kategori_id, tur)
        imlec = baglanti.execute(
            "UPDATE islemler SET tur = ?, tutar = ?, kategori_id = ?, tarih = ?, aciklama = ? "
            "WHERE id = ? AND kullanici_id = ?",  # kullanici_id şartı: başkasının işlemine dokunulamaz
            (tur, tutar, kategori_id, tarih, aciklama, islem_id, kullanici_id),
        )
        if imlec.rowcount == 0:
            raise IslemHatasi("İşlem bulunamadı.")

    log.info("İşlem güncellendi: id=%s kullanici_id=%s", islem_id, kullanici_id)


def islem_sil(islem_id: int, kullanici_id: int, db_yolu: Path = VARSAYILAN_DB) -> None:
    """Kullanıcının kendi işlemini siler. İşlem yoksa ya da başkasınaysa IslemHatasi fırlatır."""
    with baglanti_ac(db_yolu) as baglanti:
        imlec = baglanti.execute(
            "DELETE FROM islemler WHERE id = ? AND kullanici_id = ?", (islem_id, kullanici_id)
        )
        if imlec.rowcount == 0:
            raise IslemHatasi("İşlem bulunamadı.")

    log.info("İşlem silindi: id=%s kullanici_id=%s", islem_id, kullanici_id)


def islemleri_getir(
    kullanici_id: int,
    baslangic: Optional[str] = None,
    bitis: Optional[str] = None,
    db_yolu: Path = VARSAYILAN_DB,
) -> pd.DataFrame:
    """Kullanıcının işlemlerini yeniden eskiye sıralı DataFrame olarak döndürür.

    Sütunlar: id, tur, tutar, kategori, tarih, aciklama (ortak sözleşme).
    baslangic ve bitis verilirse (YYYY-MM-DD, ikisi de dahil) o aralıktakiler gelir.
    İşlem yoksa boş ama sütunları hazır bir DataFrame döner.
    """
    sorgu = (
        "SELECT i.id, i.tur, i.tutar, k.ad AS kategori, i.tarih, i.aciklama "
        "FROM islemler AS i JOIN kategoriler AS k ON k.id = i.kategori_id "
        "WHERE i.kullanici_id = ?"
    )
    parametreler: list[object] = [kullanici_id]
    if baslangic is not None:
        sorgu += " AND i.tarih >= ?"   # YYYY-MM-DD yazıları alfabetik sıralamayla tarih sırasına denk gelir
        parametreler.append(_tarihi_dogrula(baslangic, "Başlangıç tarihi"))
    if bitis is not None:
        sorgu += " AND i.tarih <= ?"
        parametreler.append(_tarihi_dogrula(bitis, "Bitiş tarihi"))
    sorgu += " ORDER BY i.tarih DESC, i.id DESC"

    with baglanti_ac(db_yolu) as baglanti:
        satirlar = baglanti.execute(sorgu, parametreler).fetchall()

    return pd.DataFrame([tuple(s) for s in satirlar], columns=list(SUTUNLAR))
