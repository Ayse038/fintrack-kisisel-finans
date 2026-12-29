"""Ekranda gösterilecek değerlerin biçimlendirilmesi."""


def tutar_yaz(tutar: float) -> str:
    """1234.5 -> '1.234,50 ₺' (Türkçe yazım: binlik ayracı nokta, ondalık ayracı virgül)."""
    metin = f"{tutar:,.2f}"  # 1,234.50
    return metin.replace(",", "_").replace(".", ",").replace("_", ".") + " ₺"
