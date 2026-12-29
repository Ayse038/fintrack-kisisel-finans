from matplotlib.figure import Figure

from src.raporlar import kategori_toplamlari, ozet


def gelir_gider_grafigi(df, donem="aylik"):
    sekil = Figure(figsize=(9, 4), layout="constrained")
    sol, sag = sekil.subplots(1, 2)
    tablo = ozet(df, donem).tail(12)
    if tablo.empty:
        sol.text(0.5, 0.5, "Veri yok", ha="center")
    else:
        x = range(len(tablo))
        sol.bar([i - 0.2 for i in x], tablo["gelir"], width=0.4, label="Gelir", color="seagreen")
        sol.bar([i + 0.2 for i in x], tablo["gider"], width=0.4, label="Gider", color="firebrick")
        sol.set_xticks(list(x), tablo["donem"], rotation=45, ha="right")
        sol.legend()
    sol.set_title("Gelir - Gider (TL)")
    toplam = kategori_toplamlari(df)
    toplam = toplam[toplam > 0]
    if toplam.empty:
        sag.text(0.5, 0.5, "Gider yok", ha="center")
        sag.axis("off")
    else:
        sag.pie(toplam, labels=toplam.index, autopct="%1.0f%%")
    sag.set_title("Giderlerin Dağılımı")
    return sekil
