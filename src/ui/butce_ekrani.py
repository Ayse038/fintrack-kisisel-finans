"""Bütçe ekranı: solda limit belirleme formu, sağda seçili ayın bütçe durumu.

İş kuralları butce.py'dedir; bu dosya yalnızca formu gösterir, hataları yakalar
ve sonucu kullanıcıya mesaj olarak iletir.
"""
from datetime import date
from tkinter import messagebox
from typing import Any

import customtkinter as ctk

from src.core.butce import ButceHatasi, UYARI_ESIGI_YUZDE, butce_belirle, butce_durumu, butce_sil
from src.data.database import VeritabaniHatasi, kategori_secenekleri
from src.utils.bicimlendirme import tutar_yaz
from src.utils.logger import get_logger

# --- Ayarlar ---
FORM_GENISLIGI: int = 240
HATA_RENGI: str = "#d9534f"
BASARI_RENGI: str = "#2e8b57"
UYARI_RENGI: str = "#e08e0b"       # limite yaklaşınca çubuk bu renk olur
NORMAL_RENK: str = "#2e8b57"
ASIM_RENGI: str = "#d9534f"        # limit aşılınca çubuk bu renk olur
DB_HATA_MESAJI: str = "Veritabanı hatası oluştu. Ayrıntılar logs/fintrack.log dosyasında."
# ---------------

log = get_logger(__name__)


class ButceEkrani(ctk.CTkFrame):
    """Giriş yapmış kullanıcının gider kategorileri için aylık limit koyduğu ekran."""

    def __init__(self, ust: ctk.CTkFrame, kullanici_id: int) -> None:
        super().__init__(ust, fg_color="transparent")
        self._kullanici_id = kullanici_id
        self._kategoriler: dict[str, int] = {}   # kategori adı -> id
        self._arayuzu_kur()
        self.yenile()

    # ---------- Arayüz kurulumu ----------
    def _arayuzu_kur(self) -> None:
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)

        # Sol: bütçe belirleme formu
        form = ctk.CTkFrame(self)
        form.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        ctk.CTkLabel(form, text="Bütçe belirle", font=ctk.CTkFont(size=16, weight="bold")).pack(
            padx=16, pady=(16, 8)
        )
        self._kategori_menu = ctk.CTkOptionMenu(form, values=["-"], width=FORM_GENISLIGI)
        self._kategori_menu.pack(padx=16, pady=4)
        self._limit = ctk.CTkEntry(form, placeholder_text="Aylık limit (örn. 2000)", width=FORM_GENISLIGI)
        self._limit.pack(padx=16, pady=4)
        self._limit.bind("<Return>", lambda _olay: self._kaydet())
        ctk.CTkButton(form, text="Kaydet", width=FORM_GENISLIGI, command=self._kaydet).pack(padx=16, pady=(12, 4))
        ctk.CTkLabel(
            form, text="Aynı kategoriye tekrar limit girersen eski limit güncellenir.",
            wraplength=FORM_GENISLIGI, text_color="gray",
        ).pack(padx=16, pady=(4, 4))
        self._mesaj = ctk.CTkLabel(form, text="", wraplength=FORM_GENISLIGI)
        self._mesaj.pack(padx=16, pady=(4, 16))

        # Sağ: ay seçimi ve durum listesi
        sag = ctk.CTkFrame(self)
        sag.grid(row=0, column=1, sticky="nsew")
        sag.rowconfigure(1, weight=1)
        sag.columnconfigure(0, weight=1)

        ust_serit = ctk.CTkFrame(sag, fg_color="transparent")
        ust_serit.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        ctk.CTkLabel(ust_serit, text="Bütçe durumu", font=ctk.CTkFont(size=16, weight="bold")).pack(side="left")
        ctk.CTkButton(ust_serit, text="Göster", width=70, command=self._listeyi_yenile).pack(side="right")
        self._ay = ctk.CTkEntry(ust_serit, width=90, placeholder_text="YYYY-AA")
        self._ay.insert(0, date.today().strftime("%Y-%m"))  # içinde bulunulan ay hazır gelir
        self._ay.pack(side="right", padx=8)
        self._ay.bind("<Return>", lambda _olay: self._listeyi_yenile())
        ctk.CTkLabel(ust_serit, text="Ay:").pack(side="right")

        self._liste = ctk.CTkScrollableFrame(sag)
        self._liste.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))

    def _mesaj_goster(self, metin: str, renk: str = HATA_RENGI) -> None:
        self._mesaj.configure(text=metin, text_color=renk)

    # ---------- Dışarıdan çağrılan yenileme ----------
    def yenile(self) -> None:
        """Kategori listesini ve bütçe durumunu baştan yükler (sekme açılınca çağrılır)."""
        self._kategorileri_yukle()
        self._listeyi_yenile()

    def _kategorileri_yukle(self) -> None:
        try:
            self._kategoriler = kategori_secenekleri("gider")
        except VeritabaniHatasi:
            self._kategoriler = {}
            self._mesaj_goster(DB_HATA_MESAJI)
        adlar = list(self._kategoriler) or ["Kategori yok"]
        self._kategori_menu.configure(values=adlar)
        if self._kategori_menu.get() not in adlar:
            self._kategori_menu.set(adlar[0])

    # ---------- Bütçe kaydetme ----------
    def _kaydet(self) -> None:
        try:
            limit = float(self._limit.get().strip().replace(",", "."))  # virgülle yazılırsa da çalışsın
        except ValueError:
            self._mesaj_goster("Limit bir sayı olmalı (örn. 2000).")
            return

        kategori_id = self._kategoriler.get(self._kategori_menu.get())
        if kategori_id is None:
            self._mesaj_goster("Önce bir kategori seçmelisin.")
            return

        try:
            butce_belirle(self._kullanici_id, kategori_id, limit)
        except ButceHatasi as hata:
            self._mesaj_goster(str(hata))  # mesaj kullanıcıya gösterilmek için yazılmış
            return
        except VeritabaniHatasi:
            self._mesaj_goster(DB_HATA_MESAJI)
            return
        except Exception:  # noqa: BLE001 - beklenmedik hatada arayüz çökmesin
            log.exception("Bütçe kaydedilirken beklenmedik hata")
            self._mesaj_goster("Beklenmedik bir hata oluştu.")
            return

        self._limit.delete(0, "end")
        self._mesaj_goster("Bütçe kaydedildi.", renk=BASARI_RENGI)
        self._listeyi_yenile()

    # ---------- Durum listesi ----------
    def _listeyi_yenile(self) -> None:
        for parca in self._liste.winfo_children():
            parca.destroy()

        try:
            durum = butce_durumu(self._kullanici_id, self._ay.get().strip())
        except ButceHatasi as hata:
            self._mesaj_goster(str(hata))
            return
        except VeritabaniHatasi:
            self._mesaj_goster(DB_HATA_MESAJI)
            return

        if durum.empty:
            ctk.CTkLabel(
                self._liste, text="Henüz bütçe yok. Soldaki formdan bir limit belirleyebilirsin."
            ).pack(pady=16)
            return

        for kayit in durum.itertuples(index=False):
            self._satir_olustur(kayit)

    def _satir_olustur(self, kayit: Any) -> None:
        """Tek kategori için: ad, doluluk çubuğu, 'harcama / limit' yazısı ve Kaldır düğmesi."""
        satir = ctk.CTkFrame(self._liste)
        satir.pack(fill="x", pady=3, padx=2)

        ctk.CTkLabel(satir, text=kayit.kategori, width=110, anchor="w").pack(side="left", padx=(8, 0), pady=8)

        ctk.CTkButton(
            satir, text="Kaldır", width=64, fg_color=ASIM_RENGI,
            command=lambda kategori_id=kayit.kategori_id, ad=kayit.kategori: self._kaldir(kategori_id, ad),
        ).pack(side="right", padx=8)

        orta = ctk.CTkFrame(satir, fg_color="transparent")
        orta.pack(side="left", fill="x", expand=True, padx=8)
        if kayit.asildi:
            renk = ASIM_RENGI
        elif kayit.yuzde >= UYARI_ESIGI_YUZDE:
            renk = UYARI_RENGI
        else:
            renk = NORMAL_RENK
        cubuk = ctk.CTkProgressBar(orta, progress_color=renk)
        cubuk.set(min(1.0, kayit.yuzde / 100))  # çubuk en fazla %100 dolu görünür, aşım yazıda ve renkte
        cubuk.pack(fill="x", pady=(0, 2))
        ctk.CTkLabel(
            orta,
            text=f"{tutar_yaz(kayit.harcama)} / {tutar_yaz(kayit.aylik_limit)}  (%{kayit.yuzde:.0f})",
            anchor="w",
        ).pack(fill="x")

    def _kaldir(self, kategori_id: int, kategori_adi: str) -> None:
        if not messagebox.askyesno("Silme onayı", f"'{kategori_adi}' bütçesi kaldırılsın mı?"):
            return
        try:
            butce_sil(self._kullanici_id, kategori_id)
        except ButceHatasi as hata:
            self._mesaj_goster(str(hata))
            return
        except VeritabaniHatasi:
            self._mesaj_goster(DB_HATA_MESAJI)
            return
        self._mesaj_goster("Bütçe kaldırıldı.", renk=BASARI_RENGI)
        self._listeyi_yenile()
