import logging
from pathlib import Path

logger = logging.getLogger("banking")
if not logger.handlers:
    handler = logging.FileHandler(Path(__file__).with_name("banking_log.txt"), encoding="utf-8", delay=True)
    handler.setFormatter(logging.Formatter("%(asctime)s - %(levelname)s - %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


def log_event(event):
    logger.info(event)


def log_error(error):
    logger.error(error)


def log_login(email, success=True):
    logger.info("Login attempt by %r - %s", email, "SUCCESS" if success else "FAILED")
