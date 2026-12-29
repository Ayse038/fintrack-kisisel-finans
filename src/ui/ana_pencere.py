"""Ana pencere: önce giriş ekranını, giriş başarılı olunca uygulama ekranını gösterir."""
from typing import Optional

import customtkinter as ctk

from src.ui.butce_ekrani import ButceEkrani
from src.ui.giris_ekrani import GirisEkrani
from src.ui.islem_ekrani import IslemEkrani

# --- Ayarlar ---
PENCERE_BASLIGI: str = "FinTrack - Kişisel Finans Yönetim ve Analiz Sistemi"
PENCERE_BOYUTU: str = "900x600"
MIN_GENISLIK: int = 700
MIN_YUKSEKLIK: int = 500
TEMA_MODU: str = "System"      # "System", "Light" veya "Dark"
RENK_TEMASI: str = "blue"
SEKME_ISLEMLER: str = "İşlemler"
SEKME_BUTCE: str = "Bütçe"
# ---------------


class AnaPencere(ctk.CTk):
    """Uygulamanın tek penceresi; ekranlar (frame) birbirinin yerine konur."""

    def __init__(self) -> None:
        ctk.set_appearance_mode(TEMA_MODU)
        ctk.set_default_color_theme(RENK_TEMASI)
        super().__init__()
        self.title(PENCERE_BASLIGI)
        self.geometry(PENCERE_BOYUTU)
        self.minsize(MIN_GENISLIK, MIN_YUKSEKLIK)

        self.kullanici_id: Optional[int] = None
        self.kullanici_adi: Optional[str] = None
        self._aktif_ekran: Optional[ctk.CTkFrame] = None
        self._giris_ekranini_goster()

    def _ekrani_degistir(self, yeni_ekran: ctk.CTkFrame) -> None:
        """Eski ekranı kaldırıp yenisini pencereyi dolduracak şekilde koyar."""
        if self._aktif_ekran is not None:
            self._aktif_ekran.destroy()
        self._aktif_ekran = yeni_ekran
        yeni_ekran.pack(fill="both", expand=True)

    def _giris_ekranini_goster(self) -> None:
        self.kullanici_id = None
        self.kullanici_adi = None
        self._ekrani_degistir(GirisEkrani(self, self._giris_basarili))

    def _giris_basarili(self, kullanici_id: int, kullanici_adi: str) -> None:
        self.kullanici_id = kullanici_id
        self.kullanici_adi = kullanici_adi
        self._ekrani_degistir(self._ana_ekran_olustur(kullanici_id, kullanici_adi))

    @staticmethod
    def _sekme_degisti(sekmeler: ctk.CTkTabview, butce_ekrani: ButceEkrani) -> None:
        """Bütçe sekmesi açılınca, işlem sekmesinde yapılan değişiklikler görünsün diye yenilenir."""
        if sekmeler.get() == SEKME_BUTCE:
            butce_ekrani.yenile()

    def _ana_ekran_olustur(self, kullanici_id: int, kullanici_adi: str) -> ctk.CTkFrame:
        """Giriş sonrası ekran: üstte karşılama şeridi, altında İşlemler ve Bütçe sekmeleri (rapor sonra eklenecek)."""
        ekran = ctk.CTkFrame(self)

        ust_serit = ctk.CTkFrame(ekran)
        ust_serit.pack(fill="x", padx=12, pady=12)
        ctk.CTkLabel(ust_serit, text=f"Hoş geldin, {kullanici_adi}",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(side="left", padx=12, pady=10)
        ctk.CTkButton(ust_serit, text="Çıkış", width=80,
                      command=self._giris_ekranini_goster).pack(side="right", padx=12, pady=10)

        sekmeler = ctk.CTkTabview(ekran, command=lambda: self._sekme_degisti(sekmeler, butce_ekrani))
        sekmeler.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        IslemEkrani(sekmeler.add(SEKME_ISLEMLER), kullanici_id).pack(fill="both", expand=True)
        butce_ekrani = ButceEkrani(sekmeler.add(SEKME_BUTCE), kullanici_id)
        butce_ekrani.pack(fill="both", expand=True)
        return ekran
