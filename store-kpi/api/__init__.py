from flask import Flask

from config import configurations
from database.connection import SessionLocal

from api.web.stores import stores_bp
from api.web.regions import regions_bp
from api.web.admin import admin_bp


def create_app(config_name="development", session_factory=None):

    app = Flask(__name__)

    app.config.from_object(configurations[config_name])

    app.config["SESSION_FACTORY"] = (
        session_factory or SessionLocal
    )

    app.register_blueprint(
        stores_bp,
        url_prefix="/api/v1/stores"
    )

    app.register_blueprint(
        regions_bp,
        url_prefix="/api/v1/regions"
    )

    app.register_blueprint(
        admin_bp,
        url_prefix="/api/v1/admin"
    )

    return app

