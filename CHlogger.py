# logger.py
import logging
import sys


def get_logger(name: str = "chess_helper") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger  # already configured

    logger.setLevel(logging.DEBUG)  # or INFO in production

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)

    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s", datefmt="%H:%M:%S"
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # Optional: file logging
    file_handler = logging.FileHandler("chess_helper.log")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    return logger
