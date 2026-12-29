from tkinter import filedialog, messagebox

import customtkinter as ctk

from src.data.kisi2_sorgular import islemleri_getir
from src.excel_aktar import excel_aktar
from src.pdf_aktar import pdf_aktar
from src.filtreleme import filtrele


class FiltreEkrani(ctk.CTkFrame):
    def __init__(self, master, db_yolu, kullanici_id):
        super().__init__(master)
        self.db_yolu, self.kullanici_id = db_yolu, kullanici_id
        ust = ctk.CTkFrame(self)
        ust.pack(fill="x", padx=10, pady=8)
        self.baslangic = ctk.CTkEntry(ust, placeholder_text="Başlangıç YYYY-AA-GG", width=160)
        self.bitis = ctk.CTkEntry(ust, placeholder_text="Bitiş YYYY-AA-GG", width=160)
        self.tur = ctk.CTkOptionMenu(ust, values=["Tümü", "gelir", "gider"], width=90)
        self.kategori = ctk.CTkComboBox(ust, values=["Tümü"], width=130)
        self.arama = ctk.CTkEntry(ust, placeholder_text="Açıklamada ara", width=140)
        for parca in (self.baslangic, self.bitis, self.tur, self.kategori, self.arama):
            parca.pack(side="left", padx=3)
        ctk.CTkButton(ust, text="Filtrele", width=80, command=self.yenile).pack(side="left", padx=3)
        self.metin = ctk.CTkTextbox(self, font=("Courier", 13), wrap="none")
        self.metin.pack(fill="both", expand=True, padx=10)
        alt = ctk.CTkFrame(self)
        alt.pack(fill="x", padx=10, pady=8)
        ctk.CTkButton(alt, text="Excel'e Aktar", command=lambda: self.aktar(excel_aktar, ".xlsx")).pack(side="left", padx=5)
        ctk.CTkButton(alt, text="PDF'e Aktar", command=lambda: self.aktar(pdf_aktar, ".pdf")).pack(side="left", padx=5)
        self.sonuc = None
        self.yenile()

    def yenile(self):
        df = islemleri_getir(self.db_yolu, self.kullanici_id)
        self.kategori.configure(values=["Tümü"] + sorted(df["kategori"].unique()))
        secim = lambda deger: None if deger in ("", "Tümü") else deger
        try:
            self.sonuc = filtrele(
                df,
                self.baslangic.get().strip(),
                self.bitis.get().strip(),
                secim(self.tur.get()),
                secim(self.kategori.get()),
                self.arama.get().strip(),
            )
        except ValueError:
            messagebox.showerror("Hata", "Tarih YYYY-AA-GG biçiminde olmalı.")
            return
        gosterim = self.sonuc.drop(columns="id")
        gosterim = gosterim.assign(tarih=gosterim["tarih"].dt.strftime("%Y-%m-%d"))
        self.metin.configure(state="normal")
        self.metin.delete("1.0", "end")
        self.metin.insert("end", "Kayıt yok." if gosterim.empty else gosterim.to_string(index=False))
        self.metin.configure(state="disabled")

    def aktar(self, islev, uzanti):
        if self.sonuc is None or self.sonuc.empty:
            messagebox.showwarning("Uyarı", "Aktarılacak kayıt yok.")
            return
        yol = filedialog.asksaveasfilename(defaultextension=uzanti, filetypes=[("Dosya", "*" + uzanti)])
        if not yol:
            return
        try:
            islev(self.sonuc, yol)
        except OSError as hata:
            messagebox.showerror("Hata", f"Dosya yazılamadı: {hata}")
            return
        messagebox.showinfo("Tamam", "Rapor kaydedildi.")
