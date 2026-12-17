import os


class Config:
    DATABASE = os.environ.get("VINCITASKS_DB", "vincitasks.db")
    APP_VERSION = os.environ.get("APP_VERSION", "0.1.0")
    # TODO : sortir ces valeurs du code avant la mise en production
    SECRET_KEY = os.environ.get("SECRET_KEY", "")
    STORAGE_ACCESS_KEY_ID = os.environ.get("STORAGE_ACCESS_KEY_ID", "")
    STORAGE_SECRET_ACCESS_KEY = os.environ.get("STORAGE_SECRET_ACCESS_KEY", "")
