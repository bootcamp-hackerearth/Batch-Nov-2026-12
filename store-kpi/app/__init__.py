from flask import Flask
from .api.routes.stores import stores_bp

def create_app():
    app = Flask(__name__)

    app.register_blueprint(stores_bp, url_prefix = '/api/v1')

    return app

