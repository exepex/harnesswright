"""Riverbend Libraries holds app."""

from flask import Flask

from holds import db, views


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE="instance/holds.sqlite",
        SECRET_KEY="dev",
    )
    if config:
        app.config.update(config)

    db.init_app(app)
    app.register_blueprint(views.bp)
    return app
