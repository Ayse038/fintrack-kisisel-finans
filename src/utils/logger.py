"""Ortak logger: bilgi ve hataları logs/fintrack.log dosyasına yazar.

KURAL: Şifre ve şifre hash'i asla log'a yazılmaz.
"""
import logging
from pathlib import Path

# --- Ayarlar ---
LOG_KLASORU: Path = Path(__file__).resolve().parents[2] / "logs"
LOG_DOSYASI: str = "fintrack.log"
DOSYA_SEVIYESI: int = logging.INFO      # dosyaya INFO ve üstü yazılır
KONSOL_SEVIYESI: int = logging.WARNING  # konsolda yalnızca uyarı ve hatalar görünür
LOG_BICIMI: str = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
# ---------------

_KOK_AD = "fintrack"


def _kok_logger_kur() -> None:
    """Kök logger'ı bir kez kurar; tekrar çağrılırsa bir şey yapmaz."""
    kok = logging.getLogger(_KOK_AD)
    if kok.handlers:
        return

    kok.setLevel(logging.DEBUG)
    bicim = logging.Formatter(LOG_BICIMI)

    konsol = logging.StreamHandler()
    konsol.setLevel(KONSOL_SEVIYESI)
    konsol.setFormatter(bicim)
    kok.addHandler(konsol)

    try:
        LOG_KLASORU.mkdir(exist_ok=True)
        dosya = logging.FileHandler(LOG_KLASORU / LOG_DOSYASI, encoding="utf-8")
        dosya.setLevel(DOSYA_SEVIYESI)
        dosya.setFormatter(bicim)
        kok.addHandler(dosya)
    except OSError as hata:
        # Log dosyası açılamıyor diye uygulama çökmemeli; konsola devam edilir.
        kok.warning("Log dosyası açılamadı, yalnızca konsola yazılacak: %s", hata)


def get_logger(ad: str) -> logging.Logger:
    """Modül adı (örn. __name__) için logger döndürür."""
    _kok_logger_kur()
    return logging.getLogger(f"{_KOK_AD}.{ad}")
