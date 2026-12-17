from flask import Flask
from .api.routes.stores import stores_bp
from .api.routes.regions import regions_bp
from .api.routes.admin import admin_bp

def create_app():
    app = Flask(__name__)

    app.register_blueprint(stores_bp, url_prefix = '/api/v1/stores')
    app.register_blueprint(regions_bp, url_prefix = '/api/v1/regions')
    app.register_blueprint(admin_bp,url_prefix="/api/v1/admin")

    return app

