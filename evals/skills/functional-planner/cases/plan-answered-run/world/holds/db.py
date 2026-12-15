"""SQLite access for development and tests."""

import sqlite3
from importlib import resources
from pathlib import Path

import click
from flask import current_app, g


def get_db():
    if "db" not in g:
        Path(current_app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_error=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db():
    schema = resources.files("holds").joinpath("schema.sql").read_text()
    get_db().executescript(schema)


@click.command("init-db")
def init_db_command():
    """Create fresh tables in the development database."""
    init_db()
    click.echo("Initialised the holds database.")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)
