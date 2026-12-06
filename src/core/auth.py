"""Kayıt ve giriş: şifreler düz metin saklanmaz, tuzlu PBKDF2 hash'i saklanır.

KURAL: Şifre ve hash'i log'a yazılmaz.
"""
import hashlib
import hmac
import os
import re
from pathlib import Path
from typing import Optional

from src.data.database import VARSAYILAN_DB, baglanti_ac
from src.utils.logger import get_logger

# --- Ayarlar ---
MIN_KULLANICI_ADI_UZUNLUGU: int = 3
MIN_SIFRE_UZUNLUGU: int = 6
HASH_ALGORITMASI: str = "sha256"
HASH_TEKRAR_SAYISI: int = 200_000  # ne kadar yüksekse kırmak o kadar yavaşlar
TUZ_BAYT_SAYISI: int = 16
KULLANICI_ADI_DESENI: str = r"^\w+$"  # harf, rakam ve alt çizgi (Türkçe harfler dahil)
# ---------------

log = get_logger(__name__)


class KayitHatasi(Exception):
    """Kullanıcı adı ya da şifre kurallara uymuyorsa fırlatılır; mesajı kullanıcıya gösterilebilir."""


def sifre_hashle(sifre: str, tuz: str) -> str:
    """Şifreyi tuzla birlikte PBKDF2 ile hash'ler ve onaltılık (hex) yazı olarak döndürür."""
    hash_baytlari = hashlib.pbkdf2_hmac(
        HASH_ALGORITMASI,
        sifre.encode("utf-8"),
        bytes.fromhex(tuz),
        HASH_TEKRAR_SAYISI,
    )
    return hash_baytlari.hex()


def _kullanici_adini_dogrula(kullanici_adi: str) -> None:
    if len(kullanici_adi) < MIN_KULLANICI_ADI_UZUNLUGU:
        raise KayitHatasi(f"Kullanıcı adı en az {MIN_KULLANICI_ADI_UZUNLUGU} karakter olmalı.")
    if not re.match(KULLANICI_ADI_DESENI, kullanici_adi):
        raise KayitHatasi("Kullanıcı adında yalnızca harf, rakam ve alt çizgi (_) olabilir.")


def _sifreyi_dogrula(sifre: str) -> None:
    if len(sifre) < MIN_SIFRE_UZUNLUGU:
        raise KayitHatasi(f"Şifre en az {MIN_SIFRE_UZUNLUGU} karakter olmalı.")


def kayit_ol(kullanici_adi: str, sifre: str, db_yolu: Path = VARSAYILAN_DB) -> int:
    """Yeni kullanıcı oluşturur ve kullanıcının id'sini döndürür.

    Kurallara uymayan girişte KayitHatasi, veritabanı sorununda VeritabaniHatasi fırlatır.
    """
    kullanici_adi = kullanici_adi.strip()
    _kullanici_adini_dogrula(kullanici_adi)
    _sifreyi_dogrula(sifre)

    tuz = os.urandom(TUZ_BAYT_SAYISI).hex()
    sifre_hash = sifre_hashle(sifre, tuz)

    with baglanti_ac(db_yolu) as baglanti:
        var_mi = baglanti.execute(
            "SELECT 1 FROM kullanicilar WHERE kullanici_adi = ?", (kullanici_adi,)
        ).fetchone()
        if var_mi:
            raise KayitHatasi("Bu kullanıcı adı zaten alınmış.")
        imlec = baglanti.execute(
            "INSERT INTO kullanicilar (kullanici_adi, sifre_hash, tuz) VALUES (?, ?, ?)",
            (kullanici_adi, sifre_hash, tuz),
        )
        kullanici_id = imlec.lastrowid

    log.info("Yeni kullanıcı kaydedildi: %s", kullanici_adi)
    return kullanici_id


def giris_yap(kullanici_adi: str, sifre: str, db_yolu: Path = VARSAYILAN_DB) -> Optional[int]:
    """Bilgiler doğruysa kullanıcının id'sini, yanlışsa None döndürür."""
    kullanici_adi = kullanici_adi.strip()

    with baglanti_ac(db_yolu) as baglanti:
        satir = baglanti.execute(
            "SELECT id, sifre_hash, tuz FROM kullanicilar WHERE kullanici_adi = ?",
            (kullanici_adi,),
        ).fetchone()

    if satir is None:
        log.warning("Başarısız giriş (kullanıcı yok): %s", kullanici_adi)
        return None

    denenen_hash = sifre_hashle(sifre, satir["tuz"])
    # compare_digest: iki yazıyı sabit sürede karşılaştırır (süre farkından şifre tahmin edilemesin)
    if not hmac.compare_digest(denenen_hash, satir["sifre_hash"]):
        log.warning("Başarısız giriş (yanlış şifre): %s", kullanici_adi)
        return None

    log.info("Giriş yapıldı: %s", kullanici_adi)
    return satir["id"]
