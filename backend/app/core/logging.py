"""Günlük (logging) ayarı (F1.2).

Günlük hem konsola hem de data/logs/app.log dosyasına yazılır. Dosya 2 MB'ı geçince
yenisine geçilir (son 5 dosya saklanır), böylece disk dolmaz.
"""

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_FORMAT = "%(asctime)s %(levelname)-7s %(name)s: %(message)s"


def configure_logging(log_dir: Path | None = None, level: int = logging.INFO) -> None:
    """Kök günlükçüyü ayarlar. Birden fazla çağrılırsa eski işleyicileri değiştirir."""
    root = logging.getLogger()
    root.setLevel(level)
    for handler in list(root.handlers):
        root.removeHandler(handler)
        handler.close()

    formatter = logging.Formatter(LOG_FORMAT)
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    root.addHandler(console)

    if log_dir is not None:
        log_dir.mkdir(parents=True, exist_ok=True)
        file_handler = RotatingFileHandler(
            log_dir / "app.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)

    # Üçüncü parti paketlerin gürültüsünü azalt.
    for noisy in ("httpx", "chromadb", "urllib3"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
