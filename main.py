"""FinTrack giriş noktası: yalnızca uygulamayı başlatır, iş mantığı içermez."""
import sys

from src.data.database import VeritabaniHatasi, varsayilan_kategorileri_ekle, veritabani_hazirla
from src.ui.ana_pencere import AnaPencere
from src.utils.logger import get_logger

log = get_logger(__name__)


def main() -> int:
    """Veritabanını hazırlar, pencereyi açar. Başarılıysa 0, hata olursa 1 döndürür (çıkış kodu)."""
    try:
        veritabani_hazirla()
        varsayilan_kategorileri_ekle()
    except VeritabaniHatasi as hata:
        log.critical("Uygulama başlatılamadı: %s", hata)
        print(f"Hata: {hata} Ayrıntılar logs/fintrack.log dosyasında.")
        return 1

    log.info("Uygulama başlatılıyor.")
    AnaPencere().mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
