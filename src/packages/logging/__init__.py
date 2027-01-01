import copy
import logging
import sys
from enum import Enum, auto
from logging.handlers import RotatingFileHandler

from docmind.config.settings import settings

log_map = {"info": logging.INFO, "debug": logging.DEBUG}


class UvicornStyleFormatter(logging.Formatter):
    # Standard ANSI color codes matching Uvicorn's palette
    COLORS = {
        "DEBUG": "\033[36m",  # Cyan
        "INFO": "\033[32m",  # Green
        "WARNING": "\033[33m",  # Yellow
        "ERROR": "\033[31m",  # Red
        "CRITICAL": "\033[1;31m",  # Bold Red
    }
    RESET = "\033[0m"

    def __init__(
        self,
        fmt: str | None = "%(levelprefix)s %(message)s",
        datefmt: str | None = None,
        use_colors: bool = True,
    ) -> None:
        super().__init__(fmt, datefmt)
        # Automatically disable colors if output is piped to a file (not a TTY)
        self.use_colors = use_colors and sys.stdout.isatty()

    def formatMessage(self, record: logging.LogRecord) -> str:
        # Copy the record so we don't mutate it for other handlers (like file handlers)
        record_copy = copy.copy(record)
        levelname = record_copy.levelname

        # Pad the colon so messages align vertically: "INFO:     Message"
        seperator = " " * (8 - len(levelname))
        if self.use_colors:
            color = self.COLORS.get(levelname, "")
            record_copy.levelprefix = f"{color}{levelname}{self.RESET}:{seperator}"
        else:
            record_copy.levelprefix = f"{levelname}:{seperator}"

        return super().formatMessage(record_copy)


class _Sentinel(Enum):
    NO_ARGS = auto()


def get_logger(
    name: str = "app",
    handlers: list[logging.Handler] | _Sentinel = _Sentinel.NO_ARGS,
) -> logging.Logger:
    logger = logging.getLogger(name)
    level = log_map.get(settings.LOG_LEVEL, logging.INFO)
    logger.setLevel(level)

    if logger.handlers:
        return logger

    log_format = "[%(levelname)s] %(asctime)s %(filename)s:%(lineno)d - %(message)s"
    date_format = "%Y-%m-%d %H:%M:%S"
    formatter = logging.Formatter(fmt=log_format, datefmt=date_format)
    formatter = UvicornStyleFormatter()

    if handlers == _Sentinel.NO_ARGS:
        file_handler = RotatingFileHandler(
            "app.log", maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        file_handler.setLevel(level)

        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setFormatter(formatter)
        console_handler.setLevel(level)

        logger.addHandler(file_handler)
        logger.addHandler(console_handler)

    else:
        for handler in handlers:
            handler.setLevel(level)
            handler.setFormatter(formatter)
            logger.addHandler(handler)

    return logger
