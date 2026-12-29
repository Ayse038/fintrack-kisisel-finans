import customtkinter as ctk
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from src.data.kisi2_sorgular import islemleri_getir
from src.grafikler import gelir_gider_grafigi
from src.raporlar import en_cok_harcanan, ozet


class RaporEkrani(ctk.CTkFrame):
    def __init__(self, master, db_yolu, kullanici_id):
        super().__init__(master)
        self.db_yolu, self.kullanici_id = db_yolu, kullanici_id
        self.donem = ctk.CTkSegmentedButton(self, values=["Aylık", "Yıllık"], command=lambda _: self.yenile())
        self.donem.set("Aylık")
        self.donem.pack(pady=8)
        self.bilgi = ctk.CTkLabel(self, text="")
        self.bilgi.pack()
        self.metin = ctk.CTkTextbox(self, height=120, font=("Courier", 13))
        self.metin.pack(fill="x", padx=10, pady=8)
        self.grafik_alani = ctk.CTkFrame(self)
        self.grafik_alani.pack(fill="both", expand=True, padx=10, pady=8)
        self.tuval = None
        self.yenile()

    def yenile(self):
        df = islemleri_getir(self.db_yolu, self.kullanici_id)
        donem = "aylik" if self.donem.get() == "Aylık" else "yillik"
        en_cok = en_cok_harcanan(df)
        self.bilgi.configure(
            text=f"En çok harcanan: {en_cok[0]} ({en_cok[1]:.2f} TL)" if en_cok else "Henüz gider yok."
        )
        self.metin.configure(state="normal")
        self.metin.delete("1.0", "end")
        self.metin.insert("end", ozet(df, donem).to_string(index=False) if not df.empty else "Kayıt yok.")
        self.metin.configure(state="disabled")
        if self.tuval:
            self.tuval.get_tk_widget().destroy()
        self.tuval = FigureCanvasTkAgg(gelir_gider_grafigi(df, donem), master=self.grafik_alani)
        self.tuval.draw()
        self.tuval.get_tk_widget().pack(fill="both", expand=True)
