import pandas as pd


def ozet(df, donem="aylik"):
    frekans = {"aylik": "M", "yillik": "Y"}[donem]
    if df.empty:
        return pd.DataFrame(columns=["donem", "gelir", "gider", "net"])
    tablo = (
        df.assign(donem=df["tarih"].dt.to_period(frekans).astype(str))
        .pivot_table(index="donem", columns="tur", values="tutar", aggfunc="sum", fill_value=0)
        .reindex(columns=["gelir", "gider"], fill_value=0)
    )
    tablo["net"] = tablo["gelir"] - tablo["gider"]
    tablo.columns.name = None
    return tablo.reset_index()


def kategori_toplamlari(df):
    return df[df["tur"] == "gider"].groupby("kategori")["tutar"].sum().sort_values(ascending=False)


def en_cok_harcanan(df):
    toplam = kategori_toplamlari(df)
    return None if toplam.empty else (toplam.index[0], float(toplam.iloc[0]))
