"""FinTrack giriş noktası: yalnızca uygulamayı başlatır, iş mantığı içermez."""
import sys

from src.data.database import VeritabaniHatasi, veritabani_hazirla
from src.utils.logger import get_logger

log = get_logger(__name__)


def main() -> int:
    """Veritabanını hazırlar. Başarılıysa 0, hata olursa 1 döndürür (çıkış kodu)."""
    try:
        veritabani_hazirla()
    except VeritabaniHatasi as hata:
        log.critical("Uygulama başlatılamadı: %s", hata)
        print(f"Hata: {hata} Ayrıntılar logs/fintrack.log dosyasında.")
        return 1

    log.info("Veritabanı hazır.")
    print("FinTrack: veritabanı hazır. (Arayüz henüz eklenmedi.)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
