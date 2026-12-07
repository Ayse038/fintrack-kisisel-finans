"""Giriş / kayıt ekranı. Doğrulama auth.py'de yapılır; bu dosya yalnızca formu gösterir."""
from typing import Callable

import customtkinter as ctk

from src.core.auth import KayitHatasi, giris_yap, kayit_ol
from src.data.database import VeritabaniHatasi
from src.utils.logger import get_logger

# --- Ayarlar ---
BASLIK: str = "FinTrack"
ALT_BASLIK: str = "Kişisel Finans Yönetimi"
ALAN_GENISLIGI: int = 260
HATA_RENGI: str = "#d9534f"
BASARI_RENGI: str = "#2e8b57"
# ---------------

log = get_logger(__name__)

# Giriş başarılı olunca çağrılır: (kullanici_id, kullanici_adi)
GirisBasariliGeriCagrisi = Callable[[int, str], None]


class GirisEkrani(ctk.CTkFrame):
    """İki sekmeli form: 'Giriş Yap' ve 'Kayıt Ol'."""

    def __init__(self, ust: ctk.CTk, giris_basarili: GirisBasariliGeriCagrisi) -> None:
        super().__init__(ust)
        self._giris_basarili = giris_basarili
        self._arayuzu_kur()

    # ---------- Arayüz kurulumu ----------
    def _arayuzu_kur(self) -> None:
        kutu = ctk.CTkFrame(self)
        kutu.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(kutu, text=BASLIK, font=ctk.CTkFont(size=28, weight="bold")).pack(pady=(24, 0))
        ctk.CTkLabel(kutu, text=ALT_BASLIK).pack(pady=(0, 12))

        sekmeler = ctk.CTkTabview(kutu, width=ALAN_GENISLIGI + 60, height=300)
        sekmeler.pack(padx=24, pady=(0, 8))
        giris_sekmesi = sekmeler.add("Giriş Yap")
        kayit_sekmesi = sekmeler.add("Kayıt Ol")

        # Giriş sekmesi
        self._giris_kullanici = self._alan_olustur(giris_sekmesi, "Kullanıcı adı")
        self._giris_sifre = self._alan_olustur(giris_sekmesi, "Şifre", gizli=True)
        ctk.CTkButton(giris_sekmesi, text="Giriş Yap", width=ALAN_GENISLIGI,
                      command=self._giris_yap).pack(pady=(12, 0))
        self._giris_sifre.bind("<Return>", lambda _olay: self._giris_yap())

        # Kayıt sekmesi
        self._kayit_kullanici = self._alan_olustur(kayit_sekmesi, "Kullanıcı adı")
        self._kayit_sifre = self._alan_olustur(kayit_sekmesi, "Şifre", gizli=True)
        self._kayit_sifre_tekrar = self._alan_olustur(kayit_sekmesi, "Şifre (tekrar)", gizli=True)
        ctk.CTkButton(kayit_sekmesi, text="Kayıt Ol", width=ALAN_GENISLIGI,
                      command=self._kayit_ol).pack(pady=(12, 0))
        self._kayit_sifre_tekrar.bind("<Return>", lambda _olay: self._kayit_ol())

        # Hata / bilgi mesajı (iki sekme için ortak)
        self._mesaj = ctk.CTkLabel(kutu, text="", wraplength=ALAN_GENISLIGI + 40)
        self._mesaj.pack(pady=(0, 16))

    @staticmethod
    def _alan_olustur(ust: ctk.CTkFrame, ipucu: str, gizli: bool = False) -> ctk.CTkEntry:
        alan = ctk.CTkEntry(ust, placeholder_text=ipucu, width=ALAN_GENISLIGI,
                            show="•" if gizli else "")
        alan.pack(pady=4)
        return alan

    def _mesaj_goster(self, metin: str, hata: bool = True) -> None:
        self._mesaj.configure(text=metin, text_color=HATA_RENGI if hata else BASARI_RENGI)

    # ---------- Düğme işlemleri ----------
    def _giris_yap(self) -> None:
        kullanici_adi = self._giris_kullanici.get().strip()
        sifre = self._giris_sifre.get()
        if not kullanici_adi or not sifre:
            self._mesaj_goster("Kullanıcı adı ve şifre boş bırakılamaz.")
            return
        try:
            kullanici_id = giris_yap(kullanici_adi, sifre)
        except VeritabaniHatasi:
            self._mesaj_goster("Veritabanı hatası oluştu. Ayrıntılar logs/fintrack.log dosyasında.")
            return
        except Exception:  # noqa: BLE001 - beklenmedik hatada arayüz çökmesin
            log.exception("Giriş sırasında beklenmedik hata")
            self._mesaj_goster("Beklenmedik bir hata oluştu.")
            return

        if kullanici_id is None:
            self._mesaj_goster("Kullanıcı adı veya şifre hatalı.")
            return
        self._giris_sifre.delete(0, "end")  # şifre ekranda kalmasın
        self._giris_basarili(kullanici_id, kullanici_adi)

    def _kayit_ol(self) -> None:
        kullanici_adi = self._kayit_kullanici.get().strip()
        sifre = self._kayit_sifre.get()
        if sifre != self._kayit_sifre_tekrar.get():
            self._mesaj_goster("Şifreler aynı değil.")
            return
        try:
            kullanici_id = kayit_ol(kullanici_adi, sifre)
        except KayitHatasi as hata:
            self._mesaj_goster(str(hata))  # mesaj kullanıcıya gösterilmek için yazılmış
            return
        except VeritabaniHatasi:
            self._mesaj_goster("Veritabanı hatası oluştu. Ayrıntılar logs/fintrack.log dosyasında.")
            return
        except Exception:  # noqa: BLE001 - beklenmedik hatada arayüz çökmesin
            log.exception("Kayıt sırasında beklenmedik hata")
            self._mesaj_goster("Beklenmedik bir hata oluştu.")
            return

        for alan in (self._kayit_sifre, self._kayit_sifre_tekrar):
            alan.delete(0, "end")
        self._giris_basarili(kullanici_id, kullanici_adi)  # kayıttan sonra doğrudan içeri al
