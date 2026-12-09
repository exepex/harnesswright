from flask import Flask
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def create_app() -> Flask:
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(SQLALCHEMY_DATABASE_URI="sqlite:///dev.db")
    db.init_app(app)

    from . import orders, picking

    app.register_blueprint(orders.bp)
    app.register_blueprint(picking.bp)
    return app
