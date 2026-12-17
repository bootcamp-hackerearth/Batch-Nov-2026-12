import os

from dotenv import load_dotenv
from flask_migrate import Migrate

from api import create_app

load_dotenv()

app = create_app()
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-insecure-change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("DATABASE_URL")
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Reuse the SQLAlchemy instance already registered inside create_app()
db = app.extensions["sqlalchemy"]
migrate = Migrate(app, db)

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)