import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "default-secret")

class DevelopmentConfig(Config):
    DEBUG = True

class TestingConfig(Config):
    TESTING = True

class ProductionConfig(Config):
    DEBUG = False