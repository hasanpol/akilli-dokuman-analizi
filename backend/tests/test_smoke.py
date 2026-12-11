"""Duman testi: paket kuruluysa içe aktarılabilmeli (F0.5).

Gerçek testler F1'den itibaren unit/, integration/ ve api/ klasörlerine gelir.
"""

import app


def test_paket_ice_aktarilabiliyor() -> None:
    assert app.__version__ == "0.1.0"
