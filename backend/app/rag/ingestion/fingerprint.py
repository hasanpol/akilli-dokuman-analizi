"""Doküman parmak izi (F1.3). v1 ile aynı: SHA-256 özetinin ilk 16 karakteri.

Aynı dosya her zaman aynı parmak izini verir; böylece aynı PDF iki kez eklenmez ve
v1'den taşınan dokümanların kimlikleri değişmez.
"""

import hashlib


def fingerprint(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]
