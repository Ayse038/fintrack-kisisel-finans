"""İşlem ekranı: solda yeni işlem formu, sağda kullanıcının işlem listesi.

İş kuralları (tutar, tarih, kategori kontrolü) islemler.py'dedir; bu dosya sadece
formu gösterir, hataları yakalar ve kullanıcıya mesaj olarak iletir.
"""
from datetime import date
from tkinter import messagebox
from typing import Any, Optional

import customtkinter as ctk

from src.core.butce import ButceHatasi, kategori_butce_uyarisi
from src.core.islemler import IslemHatasi, islem_ekle, islem_sil, islemleri_getir
from src.data.database import VeritabaniHatasi, kategori_secenekleri
from src.utils.bicimlendirme import tutar_yaz
from src.utils.logger import get_logger

# --- Ayarlar ---
MAX_LISTE_SATIRI: int = 100        # çok satır ekranı yavaşlatır, en yeni 100 işlem gösterilir
FORM_GENISLIGI: int = 240
VARSAYILAN_TUR: str = "Gider"
GELIR_RENGI: str = "#2e8b57"
GIDER_RENGI: str = "#d9534f"
HATA_RENGI: str = "#d9534f"
BASARI_RENGI: str = "#2e8b57"
UYARI_RENGI: str = "#e08e0b"
DB_HATA_MESAJI: str = "Veritabanı hatası oluştu. Ayrıntılar logs/fintrack.log dosyasında."
# ---------------

log = get_logger(__name__)


class IslemEkrani(ctk.CTkFrame):
    """Giriş yapmış kullanıcının gelir/gider işlemlerini yönettiği ekran."""

    def __init__(self, ust: ctk.CTkFrame, kullanici_id: int) -> None:
        super().__init__(ust, fg_color="transparent")
        self._kullanici_id = kullanici_id
        self._kategoriler: dict[str, int] = {}   # kategori adı -> id
        self._arayuzu_kur()
        self._kategorileri_yukle()
        self._listeyi_yenile()

    # ---------- Arayüz kurulumu ----------
    def _arayuzu_kur(self) -> None:
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # Sol: form
        form = ctk.CTkFrame(self)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        ctk.CTkLabel(form, text="Yeni işlem", font=ctk.CTkFont(size=16, weight="bold")).pack(
            padx=16, pady=(16, 8)
        )

        self._tur = ctk.CTkSegmentedButton(
            form, values=["Gider", "Gelir"], command=self._tur_degisti, width=FORM_GENISLIGI
        )
        self._tur.set(VARSAYILAN_TUR)
        self._tur.pack(padx=16, pady=4)

        self._tutar = ctk.CTkEntry(form, placeholder_text="Tutar (örn. 125.50)", width=FORM_GENISLIGI)
        self._tutar.pack(padx=16, pady=4)

        self._kategori_menu = ctk.CTkOptionMenu(form, values=["-"], width=FORM_GENISLIGI)
        self._kategori_menu.pack(padx=16, pady=4)

        self._tarih = ctk.CTkEntry(form, placeholder_text="Tarih (YYYY-AA-GG)", width=FORM_GENISLIGI)
        self._tarih.insert(0, date.today().isoformat())  # bugünün tarihi hazır gelir
        self._tarih.pack(padx=16, pady=4)

        self._aciklama = ctk.CTkEntry(form, placeholder_text="Açıklama (isteğe bağlı)", width=FORM_GENISLIGI)
        self._aciklama.pack(padx=16, pady=4)
        self._aciklama.bind("<Return>", lambda _olay: self._ekle())

        ctk.CTkButton(form, text="Ekle", width=FORM_GENISLIGI, command=self._ekle).pack(padx=16, pady=(12, 4))

        self._mesaj = ctk.CTkLabel(form, text="", wraplength=FORM_GENISLIGI)
        self._mesaj.pack(padx=16, pady=(4, 16))

        # Sağ: işlem listesi
        sag = ctk.CTkFrame(self)
        sag.grid(row=0, column=1, sticky="nsew")
        sag.rowconfigure(1, weight=1)
        sag.columnconfigure(0, weight=1)
        ctk.CTkLabel(sag, text=f"İşlemlerin (en yeni {MAX_LISTE_SATIRI})",
                     font=ctk.CTkFont(size=16, weight="bold")).grid(row=0, column=0, sticky="w", padx=16, pady=(16, 8))
        self._liste = ctk.CTkScrollableFrame(sag)
        self._liste.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

    def _mesaj_goster(self, metin: str, renk: str = HATA_RENGI) -> None:
        self._mesaj.configure(text=metin, text_color=renk)

    # ---------- Kategori listesi ----------
    def _tur_degisti(self, _secim: str) -> None:
        self._kategorileri_yukle()

    def _kategorileri_yukle(self) -> None:
        """Seçili türe (gelir/gider) ait kategorileri seçim listesine koyar."""
        tur = self._tur.get().lower()
        try:
            self._kategoriler = kategori_secenekleri(tur)
        except VeritabaniHatasi:
            self._kategoriler = {}
            self._mesaj_goster(DB_HATA_MESAJI)
        adlar = list(self._kategoriler) or ["Kategori yok"]
        self._kategori_menu.configure(values=adlar)
        self._kategori_menu.set(adlar[0])

    # ---------- İşlem ekleme ----------
    def _ekle(self) -> None:
        try:
            tutar = float(self._tutar.get().strip().replace(",", "."))  # virgülle yazılırsa da çalışsın
        except ValueError:
            self._mesaj_goster("Tutar bir sayı olmalı (örn. 125.50).")
            return

        kategori_id = self._kategoriler.get(self._kategori_menu.get())
        if kategori_id is None:
            self._mesaj_goster("Önce bir kategori seçmelisin.")
            return

        tur = self._tur.get().lower()
        tarih = self._tarih.get().strip()
        try:
            islem_ekle(self._kullanici_id, tur, tutar, kategori_id, tarih, self._aciklama.get())
        except IslemHatasi as hata:
            self._mesaj_goster(str(hata))  # mesaj kullanıcıya gösterilmek için yazılmış
            return
        except VeritabaniHatasi:
            self._mesaj_goster(DB_HATA_MESAJI)
            return
        except Exception:  # noqa: BLE001 - beklenmedik hatada arayüz çökmesin
            log.exception("İşlem eklenirken beklenmedik hata")
            self._mesaj_goster("Beklenmedik bir hata oluştu.")
            return

        self._tutar.delete(0, "end")
        self._aciklama.delete(0, "end")
        uyari = self._butce_uyarisi(tur, kategori_id, tarih)
        if uyari:
            self._mesaj_goster(f"İşlem eklendi. {uyari}", renk=UYARI_RENGI)
        else:
            self._mesaj_goster("İşlem eklendi.", renk=BASARI_RENGI)
        self._listeyi_yenile()

    def _butce_uyarisi(self, tur: str, kategori_id: int, tarih: str) -> Optional[str]:
        """Gider eklendikten sonra kategorinin bütçesi aşıldıysa uyarı metni döndürür, yoksa None."""
        if tur != "gider":
            return None
        try:
            return kategori_butce_uyarisi(self._kullanici_id, kategori_id, tarih)
        except (ButceHatasi, VeritabaniHatasi):
            return None  # uyarı verilemese de işlem zaten kaydedildi, ekranı bozma

    # ---------- İşlem listesi ----------
    def _listeyi_yenile(self) -> None:
        for parca in self._liste.winfo_children():
            parca.destroy()

        try:
            islemler = islemleri_getir(self._kullanici_id)
        except (VeritabaniHatasi, IslemHatasi):
            ctk.CTkLabel(self._liste, text=DB_HATA_MESAJI, text_color=HATA_RENGI).pack(pady=16)
            return

        if islemler.empty:
            ctk.CTkLabel(self._liste, text="Henüz işlem yok. Soldaki formdan ekleyebilirsin.").pack(pady=16)
            return

        for islem in islemler.head(MAX_LISTE_SATIRI).itertuples(index=False):
            self._satir_olustur(islem)

    def _satir_olustur(self, islem: Any) -> None:
        """Listeye tek bir işlem satırı ekler (tarih, kategori, açıklama, tutar, Sil)."""
        gelir_mi = islem.tur == "gelir"
        satir = ctk.CTkFrame(self._liste)
        satir.pack(fill="x", pady=2, padx=2)

        ctk.CTkLabel(satir, text=islem.tarih, width=90, anchor="w").pack(side="left", padx=(8, 0), pady=6)
        ctk.CTkLabel(satir, text=islem.kategori, width=110, anchor="w").pack(side="left")
        ctk.CTkLabel(satir, text=islem.aciklama, anchor="w").pack(side="left", fill="x", expand=True, padx=8)

        ctk.CTkButton(
            satir, text="Sil", width=56, fg_color=GIDER_RENGI,
            command=lambda islem_id=islem.id: self._sil(islem_id),  # islem_id=... : her satır kendi id'sini tutar
        ).pack(side="right", padx=8)
        isaret = "+" if gelir_mi else "-"
        ctk.CTkLabel(
            satir, text=f"{isaret}{tutar_yaz(islem.tutar)}", width=120, anchor="e",
            text_color=GELIR_RENGI if gelir_mi else GIDER_RENGI,
        ).pack(side="right")

    def _sil(self, islem_id: int) -> None:
        if not messagebox.askyesno("Silme onayı", "Bu işlem silinsin mi?"):
            return
        try:
            islem_sil(islem_id, self._kullanici_id)
        except IslemHatasi as hata:
            self._mesaj_goster(str(hata))
            return
        except VeritabaniHatasi:
            self._mesaj_goster(DB_HATA_MESAJI)
            return
        self._mesaj_goster("İşlem silindi.", renk=BASARI_RENGI)
        self._listeyi_yenile()
