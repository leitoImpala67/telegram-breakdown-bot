import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

def setup_logging(level: str = 'INFO') -> None:
    Path('logs').mkdir(exist_ok=True)
    fmt = logging.Formatter('%(asctime)s | %(levelname)s | %(name)s | %(message)s')
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.handlers.clear()
    for filename, logger_name, log_level in [
        ('app.log', None, logging.INFO),
        ('errors.log', None, logging.ERROR),
        ('requests.log', 'requests', logging.INFO),
    ]:
        handler = RotatingFileHandler(Path('logs')/filename, maxBytes=5_000_000, backupCount=5, encoding='utf-8')
        handler.setFormatter(fmt); handler.setLevel(log_level)
        target = logging.getLogger(logger_name) if logger_name else root
        target.addHandler(handler)
    console = logging.StreamHandler(); console.setFormatter(fmt); root.addHandler(console)
