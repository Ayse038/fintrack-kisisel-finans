from pathlib import Path

from src.excel_aktar import excel_aktar
from src.pdf_aktar import pdf_aktar


def disari_aktar(df, yol):
    islevler = {".xlsx": excel_aktar, ".pdf": pdf_aktar}
    uzanti = Path(yol).suffix.lower()
    if uzanti not in islevler:
        raise ValueError("Dosya uzantısı .xlsx veya .pdf olmalı.")
    islevler[uzanti](df, yol)
