"""Logging met tijdstempels naar logs/runtime, buiten Git."""
import logging
import time
from datetime import datetime
from pathlib import Path

FORMAT = "%(asctime)s | %(levelname)s | %(message)s"


def setup_logging(logs_dir):
    logs_dir = Path(logs_dir) / "runtime"
    logs_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    logfile = logs_dir / f"flowvis_{stamp}.log"
    handler = logging.FileHandler(logfile, encoding="utf-8")
    handler.setFormatter(logging.Formatter(FORMAT, datefmt="%Y-%m-%d %H:%M:%S"))
    logger = logging.getLogger("cfd_flowvis")
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)
    logger.propagate = False
    logger.info("logbestand %s", logfile)
    return logger


class TimedReader:
    """Hulp die per leesactie de duur logt, ook bij een fout."""

    def __init__(self, logger):
        self.logger = logger

    def read(self, name, func, *args, **kwargs):
        t0 = time.perf_counter()
        try:
            result = func(*args, **kwargs)
        except Exception as exc:
            elapsed = time.perf_counter() - t0
            self.logger.error("[%s] lezen mislukt na %.2f s: %s", name, elapsed, exc)
            raise
        elapsed = time.perf_counter() - t0
        self.logger.info("[%s] gelezen in %.2f s", name, elapsed)
        return result
