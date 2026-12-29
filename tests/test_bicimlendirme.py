"""bicimlendirme.py testleri."""
import pytest

from src.utils.bicimlendirme import tutar_yaz


@pytest.mark.parametrize(
    ("tutar", "beklenen"),
    [
        (0, "0,00 ₺"),
        (50, "50,00 ₺"),
        (1234.5, "1.234,50 ₺"),
        (1234567.891, "1.234.567,89 ₺"),
        (-5, "-5,00 ₺"),
    ],
)
def test_tutar_turkce_yazilir(tutar: float, beklenen: str) -> None:
    assert tutar_yaz(tutar) == beklenen
