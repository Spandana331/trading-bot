"""
Logging configuration.
Sets up both a rotating file handler (logs/) and a console handler.
"""

import logging
import logging.handlers
import os

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

# Format used in the log file — includes level, timestamp, module, and message
FILE_FORMAT = "%(asctime)s  %(levelname)-8s  %(name)-30s  %(message)s"
CONSOLE_FORMAT = "%(levelname)-8s  %(message)s"


def setup_logging(log_level: str = "INFO") -> None:
    """
    Configure root logger with:
      - A rotating file handler writing to logs/trading_bot.log
      - A stderr console handler (INFO and above only)

    Parameters
    ----------
    log_level: one of DEBUG / INFO / WARNING / ERROR
    """
    os.makedirs(LOG_DIR, exist_ok=True)

    numeric_level = getattr(logging, log_level.upper(), logging.INFO)

    root = logging.getLogger()
    root.setLevel(logging.DEBUG)  # capture everything; handlers filter

    # ---- File handler --------------------------------------------------
    file_handler = logging.handlers.RotatingFileHandler(
        LOG_FILE,
        maxBytes=5 * 1024 * 1024,  # 5 MB
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.DEBUG)  # log DEBUG and above to file
    file_handler.setFormatter(logging.Formatter(FILE_FORMAT))

    # ---- Console handler -----------------------------------------------
    console_handler = logging.StreamHandler()
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(logging.Formatter(CONSOLE_FORMAT))

    root.addHandler(file_handler)
    root.addHandler(console_handler)

    # Quieten noisy third-party libraries
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("requests").setLevel(logging.WARNING)
