from holds import create_app, db


def make_app(tmp_path):
    app = create_app({"TESTING": True, "DATABASE": str(tmp_path / "holds.sqlite")})
    with app.app_context():
        db.init_db()
        db.get_db().execute(
            "INSERT INTO members (id, card_number, name, email, home_branch) "
            "VALUES (1, 'RB-000123', 'Test Member', 'member@example.org', 'Central')"
        )
        db.get_db().commit()
    return app
