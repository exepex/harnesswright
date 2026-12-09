package store

import (
	"database/sql"

	_ "modernc.org/sqlite"
)

const schema = `
CREATE TABLE IF NOT EXISTS players (
  id TEXT PRIMARY KEY, season TEXT, first_name TEXT, last_name TEXT, birth_date TEXT,
  family_id TEXT, program TEXT, assistance INTEGER, registered_at TEXT
);
CREATE TABLE IF NOT EXISTS payments (
  family_id TEXT, season TEXT, amount_cents INTEGER, method TEXT, received_at TEXT
);`

func Open(path string) (*sql.DB, error) {
	db, err := sql.Open("sqlite", path)
	if err != nil {
		return nil, err
	}
	_, err = db.Exec(schema)
	return db, err
}
