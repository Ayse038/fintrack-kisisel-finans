from tkinter import messagebox

import customtkinter as ctk

from src.kategoriler import kategori_ekle, kategori_sil, kategorileri_getir


class KategoriEkrani(ctk.CTkFrame):
    def __init__(self, master, db_yolu, kullanici_id):
        super().__init__(master)
        self.db_yolu, self.kullanici_id = db_yolu, kullanici_id
        ust = ctk.CTkFrame(self)
        ust.pack(fill="x", padx=10, pady=8)
        self.ad = ctk.CTkEntry(ust, placeholder_text="Kategori adı")
        self.ad.pack(side="left", padx=5)
        self.tur = ctk.CTkOptionMenu(ust, values=["gider", "gelir"])
        self.tur.pack(side="left", padx=5)
        ctk.CTkButton(ust, text="Ekle", command=self.ekle).pack(side="left", padx=5)
        self.liste = ctk.CTkScrollableFrame(self)
        self.liste.pack(fill="both", expand=True, padx=10, pady=8)
        self.yenile()

    def yenile(self):
        for parca in self.liste.winfo_children():
            parca.destroy()
        for kategori_id, ad, tur in kategorileri_getir(self.db_yolu, self.kullanici_id):
            satir = ctk.CTkFrame(self.liste)
            satir.pack(fill="x", pady=2)
            ctk.CTkLabel(satir, text=f"{ad} ({tur})").pack(side="left", padx=8)
            ctk.CTkButton(satir, text="Sil", width=60, command=lambda i=kategori_id: self.sil(i)).pack(side="right")

    def ekle(self):
        try:
            kategori_ekle(self.db_yolu, self.kullanici_id, self.ad.get(), self.tur.get())
        except ValueError as hata:
            messagebox.showerror("Hata", str(hata))
            return
        self.ad.delete(0, "end")
        self.yenile()

    def sil(self, kategori_id):
        if not messagebox.askyesno("Onay", "Kategori silinsin mi?"):
            return
        try:
            kategori_sil(self.db_yolu, self.kullanici_id, kategori_id)
        except ValueError as hata:
            messagebox.showerror("Hata", str(hata))
        self.yenile()
