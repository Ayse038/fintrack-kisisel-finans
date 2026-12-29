"""Kategori bazlı aylık bütçe limitleri: belirleme, silme, harcamayla karşılaştırma ve uyarı.

Bütçe yalnızca gider kategorileri için konur. Kurallara uymayan girişte ButceHatasi,
veritabanı sorununda VeritabaniHatasi fırlatılır.
"""
import math
import re
from datetime import date
from pathlib import Path
from typing import Optional

import pandas as pd

from src.data.database import VARSAYILAN_DB, baglanti_ac
from src.utils.bicimlendirme import tutar_yaz
from src.utils.logger import get_logger

# --- Ayarlar ---
UYARI_ESIGI_YUZDE: float = 80.0               # harcama limitin bu yüzdesini geçince "dikkat" uyarısı verilir
AY_DESENI: str = r"^\d{4}-(0[1-9]|1[0-2])$"   # YYYY-AA
DURUM_SUTUNLARI: tuple[str, ...] = (
    "kategori_id", "kategori", "aylik_limit", "harcama", "kalan", "yuzde", "asildi",
)
# ---------------

log = get_logger(__name__)


class ButceHatasi(Exception):
    """Bütçe bilgisi kurallara uymuyorsa fırlatılır; mesajı kullanıcıya gösterilebilir."""


def ay_araligi(ay: str) -> tuple[str, str]:
    """'2026-12' -> ('2026-12-01', '2027-01-01'): ayın ilk günü ve sonraki ayın ilk günü."""
    if not isinstance(ay, str) or not re.match(AY_DESENI, ay):
        raise ButceHatasi("Ay YYYY-AA biçiminde olmalı (örn. 2026-12).")
    yil, ay_no = int(ay[:4]), int(ay[5:])
    try:
        sonraki = date(yil + 1, 1, 1) if ay_no == 12 else date(yil, ay_no + 1, 1)
        date(yil, ay_no, 1)
    except ValueError as hata:  # örn. yıl 0000
        raise ButceHatasi("Geçerli bir ay girilmeli.") from hata
    return f"{ay}-01", sonraki.isoformat()


def _limiti_dogrula(aylik_limit: float) -> float:
    # bool, int'in alt sınıfıdır; True'yu 1 TL saymasın diye ayrıca elenir
    if isinstance(aylik_limit, bool) or not isinstance(aylik_limit, (int, float)):
        raise ButceHatasi("Limit bir sayı olmalı.")
    if not math.isfinite(aylik_limit):
        raise ButceHatasi("Limit geçerli bir sayı olmalı.")
    if aylik_limit <= 0:
        raise ButceHatasi("Limit sıfırdan büyük olmalı.")
    return float(aylik_limit)


def butce_belirle(
    kullanici_id: int, kategori_id: int, aylik_limit: float, db_yolu: Path = VARSAYILAN_DB
) -> None:
    """Kategoriye aylık limit koyar; o kategoride zaten limit varsa günceller."""
    aylik_limit = _limiti_dogrula(aylik_limit)

    with baglanti_ac(db_yolu) as baglanti:
        satir = baglanti.execute("SELECT tur FROM kategoriler WHERE id = ?", (kategori_id,)).fetchone()
        if satir is None:
            raise ButceHatasi("Seçilen kategori bulunamadı.")
        if satir["tur"] != "gider":
            raise ButceHatasi("Bütçe yalnızca gider kategorileri için belirlenebilir.")
        # UNIQUE(kullanici_id, kategori_id) sayesinde: yoksa ekler, varsa limiti günceller
        baglanti.execute(
            "INSERT INTO butceler (kullanici_id, kategori_id, aylik_limit) VALUES (?, ?, ?) "
            "ON CONFLICT (kullanici_id, kategori_id) DO UPDATE SET aylik_limit = excluded.aylik_limit",
            (kullanici_id, kategori_id, aylik_limit),
        )

    log.info("Bütçe belirlendi: kullanici_id=%s kategori_id=%s", kullanici_id, kategori_id)


def butce_sil(kullanici_id: int, kategori_id: int, db_yolu: Path = VARSAYILAN_DB) -> None:
    """Kategorideki bütçe limitini kaldırır. Böyle bir bütçe yoksa ButceHatasi fırlatır."""
    with baglanti_ac(db_yolu) as baglanti:
        imlec = baglanti.execute(
            "DELETE FROM butceler WHERE kullanici_id = ? AND kategori_id = ?", (kullanici_id, kategori_id)
        )
        if imlec.rowcount == 0:
            raise ButceHatasi("Bu kategori için bir bütçe bulunamadı.")

    log.info("Bütçe silindi: kullanici_id=%s kategori_id=%s", kullanici_id, kategori_id)


def butce_durumu(kullanici_id: int, ay: str, db_yolu: Path = VARSAYILAN_DB) -> pd.DataFrame:
    """Kullanıcının her bütçesi için o aydaki harcamayı limitle karşılaştırır.

    Sütunlar: kategori_id, kategori, aylik_limit, harcama, kalan, yuzde, asildi.
    Yalnızca 'gider' işlemleri sayılır. Bütçe yoksa boş ama sütunları hazır tablo döner.
    """
    baslangic, sonraki_ay = ay_araligi(ay)

    # Tek sorguda: her bütçenin o ayki gider toplamı (harcaması olmayan kategori için 0)
    with baglanti_ac(db_yolu) as baglanti:
        satirlar = baglanti.execute(
            "SELECT b.kategori_id, k.ad AS kategori, b.aylik_limit, COALESCE(SUM(i.tutar), 0) AS harcama "
            "FROM butceler AS b "
            "JOIN kategoriler AS k ON k.id = b.kategori_id "
            "LEFT JOIN islemler AS i ON i.kategori_id = b.kategori_id AND i.kullanici_id = b.kullanici_id "
            "AND i.tur = 'gider' AND i.tarih >= ? AND i.tarih < ? "
            "WHERE b.kullanici_id = ? GROUP BY b.id ORDER BY k.ad",
            (baslangic, sonraki_ay, kullanici_id),
        ).fetchall()

    durum = pd.DataFrame(
        [tuple(satir) for satir in satirlar],
        columns=["kategori_id", "kategori", "aylik_limit", "harcama"],
    ).astype({"aylik_limit": float, "harcama": float})

    # Hesaplar döngüsüz, tüm sütun üzerinde (vektörize) yapılır
    durum["harcama"] = durum["harcama"].round(2)
    durum["kalan"] = durum["aylik_limit"] - durum["harcama"]
    durum["yuzde"] = (durum["harcama"] / durum["aylik_limit"] * 100).round(1)
    durum["asildi"] = durum["harcama"] > durum["aylik_limit"]
    return durum[list(DURUM_SUTUNLARI)]


def kategori_butce_uyarisi(
    kullanici_id: int, kategori_id: int, tarih: str, db_yolu: Path = VARSAYILAN_DB
) -> Optional[str]:
    """Verilen tarihin ayında bu kategorinin bütçesi aşıldıysa ya da dolmaya yaklaştıysa uyarı metni döndürür.

    Bütçe yoksa ya da durum normalse None döner. Gider eklendikten sonra çağrılır.
    """
    durum = butce_durumu(kullanici_id, tarih[:7], db_yolu)
    satir = durum[durum["kategori_id"] == kategori_id]
    if satir.empty:
        return None

    kayit = satir.iloc[0]
    if kayit["asildi"]:
        return (
            f"Uyarı: '{kayit['kategori']}' bütçesi aşıldı "
            f"({tutar_yaz(kayit['harcama'])} / {tutar_yaz(kayit['aylik_limit'])})."
        )
    if kayit["yuzde"] >= UYARI_ESIGI_YUZDE:
        return f"Dikkat: '{kayit['kategori']}' bütçesinin %{kayit['yuzde']:.0f}'ini kullandın."
    return None
