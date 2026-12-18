import logging
from logging.handlers import RotatingFileHandler
from .settings import data_dir
def configure_logging():
    folder=data_dir()/'logs'; folder.mkdir(parents=True,exist_ok=True)
    root=logging.getLogger()
    if any(isinstance(h,RotatingFileHandler) and h.baseFilename==str((folder/'behzad.log').resolve()) for h in root.handlers): return
    handler=RotatingFileHandler(folder/'behzad.log',maxBytes=1000000,backupCount=2,encoding='utf-8')
    handler.setFormatter(logging.Formatter('%(asctime)s | %(levelname)s | %(name)s | %(message)s'))
    root.setLevel(logging.INFO); root.addHandler(handler)
