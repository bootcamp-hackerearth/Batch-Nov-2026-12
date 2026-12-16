
from flask import Flask
from config import configurations
from api.web.stores import stores_bp
from api.web.regions import regions_bp


def create_app(config_name="development"):

    app = Flask(__name__)

    # Load selected configuration class
    app.config.from_object(configurations[config_name])


    # Register blueprints
    app.register_blueprint(
        stores_bp,
        url_prefix="/api/v1/stores"
    )
    app.register_blueprint(
    regions_bp,
    url_prefix="/api/v1/regions"
)

    return app
