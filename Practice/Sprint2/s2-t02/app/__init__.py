from flask import Flask, jsonify
from flask_cors import CORS
import app.config


def create_app(config_object=app.config.DevelopmentConfig):

    app = Flask(__name__)

    app.config.from_object(config_object)

    # Enable CORS
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": "http://localhost:5001"
            }
        }
    )

    # Register blueprint
    from app.api.routes.students import students_bp

    app.register_blueprint(
        students_bp,
        url_prefix="/api/students"
    )

    # Custom error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"error": "Resource not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({"error": "Method not allowed"}), 405

    @app.errorhandler(500)
    def internal_server_error(error):
        return jsonify({"error": "Internal server error"}), 500

    return app