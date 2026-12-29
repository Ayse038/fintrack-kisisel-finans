"""SQLite bağlantısı ve tablo tanımları.

Tüm veritabanı işlemleri baglanti_ac() ile yapılır; başarısız işlem
VeritabaniHatasi olarak yükselir, arayüz bunu yakalayıp kullanıcıya mesaj gösterir.
"""
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from src.utils.logger import get_logger

# --- Ayarlar ---
PROJE_KOKU: Path = Path(__file__).resolve().parents[2]
VARSAYILAN_DB: Path = PROJE_KOKU / "fintrack.db"
# Uygulama ilk açıldığında eklenen kategoriler: (ad, tur)
VARSAYILAN_KATEGORILER: tuple[tuple[str, str], ...] = (
    ("Maaş", "gelir"),
    ("Ek Gelir", "gelir"),
    ("Diğer Gelir", "gelir"),
    ("Market", "gider"),
    ("Fatura", "gider"),
    ("Kira", "gider"),
    ("Ulaşım", "gider"),
    ("Eğlence", "gider"),
    ("Sağlık", "gider"),
    ("Diğer Gider", "gider"),
)
# ---------------

log = get_logger(__name__)

TABLOLAR: tuple[str, ...] = (
    """
    CREATE TABLE IF NOT EXISTS kullanicilar (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        kullanici_adi TEXT NOT NULL UNIQUE,
        sifre_hash    TEXT NOT NULL,
        tuz           TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS kategoriler (
        id  INTEGER PRIMARY KEY AUTOINCREMENT,
        ad  TEXT NOT NULL,
        tur TEXT NOT NULL CHECK (tur IN ('gelir', 'gider')),
        UNIQUE (ad, tur)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS islemler (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        kullanici_id INTEGER NOT NULL REFERENCES kullanicilar(id) ON DELETE CASCADE,
        tur         TEXT NOT NULL CHECK (tur IN ('gelir', 'gider')),
        tutar       REAL NOT NULL CHECK (tutar > 0),
        kategori_id INTEGER NOT NULL REFERENCES kategoriler(id),
        tarih       TEXT NOT NULL,
        aciklama    TEXT NOT NULL DEFAULT ''
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS butceler (
        id           INTEGER PRIMARY KEY AUTOINCREMENT,
        kullanici_id INTEGER NOT NULL REFERENCES kullanicilar(id) ON DELETE CASCADE,
        kategori_id  INTEGER NOT NULL REFERENCES kategoriler(id) ON DELETE CASCADE,
        aylik_limit  REAL NOT NULL CHECK (aylik_limit > 0),
        UNIQUE (kullanici_id, kategori_id)
    )
    """,
)


class VeritabaniHatasi(Exception):
    """Veritabanı işlemi başarısız olduğunda fırlatılır."""


@contextmanager
def baglanti_ac(db_yolu: Path = VARSAYILAN_DB) -> Iterator[sqlite3.Connection]:
    """Bağlantı açar; with bloğu bitince kaydeder, hata olursa geri alır, sonunda kapatır.

    Kullanım:
        with baglanti_ac() as baglanti:
            baglanti.execute("INSERT INTO ...", (deger,))
    """
    try:
        baglanti = sqlite3.connect(db_yolu)
        baglanti.row_factory = sqlite3.Row  # sütunlara adıyla erişmek için: satir["tutar"]
        baglanti.execute("PRAGMA foreign_keys = ON")  # SQLite'ta yabancı anahtar kontrolü varsayılan KAPALI
    except sqlite3.Error as hata:
        log.error("Veritabanına bağlanılamadı (%s): %s", db_yolu, hata)
        raise VeritabaniHatasi("Veritabanına bağlanılamadı.") from hata

    try:
        yield baglanti
        baglanti.commit()
    except sqlite3.Error as hata:
        baglanti.rollback()
        log.error("Veritabanı işlemi başarısız: %s", hata)
        raise VeritabaniHatasi("Veritabanı işlemi başarısız oldu.") from hata
    except Exception:
        baglanti.rollback()
        raise
    finally:
        baglanti.close()


def veritabani_hazirla(db_yolu: Path = VARSAYILAN_DB) -> None:
    """Tablolar yoksa oluşturur; varsa dokunmaz (iki kez çağırmak güvenlidir)."""
    with baglanti_ac(db_yolu) as baglanti:
        for sorgu in TABLOLAR:
            baglanti.execute(sorgu)
    log.info("Veritabanı hazır: %s", db_yolu)


def varsayilan_kategorileri_ekle(db_yolu: Path = VARSAYILAN_DB) -> None:
    """Varsayılan kategorileri ekler; zaten olanlara dokunmaz (kaç kez çağrılırsa çağrılsın güvenlidir)."""
    with baglanti_ac(db_yolu) as baglanti:
        # INSERT OR IGNORE: UNIQUE(ad, tur) kuralına takılan satırı hata vermeden atlar
        baglanti.executemany(
            "INSERT OR IGNORE INTO kategoriler (ad, tur) VALUES (?, ?)", VARSAYILAN_KATEGORILER
        )


def kategori_secenekleri(tur: str, db_yolu: Path = VARSAYILAN_DB) -> dict[str, int]:
    """Verilen türdeki ('gelir' ya da 'gider') kategorileri {ad: id} olarak döndürür.

    Ekrandaki seçim listesi için geçici çözümdür; kategoriler.py gelince onunla değiştirilebilir.
    """
    with baglanti_ac(db_yolu) as baglanti:
        satirlar = baglanti.execute(
            "SELECT id, ad FROM kategoriler WHERE tur = ? ORDER BY ad", (tur,)
        ).fetchall()
    return {satir["ad"]: satir["id"] for satir in satirlar}
