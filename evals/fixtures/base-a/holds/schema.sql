-- Development schema. Production runs on the shared library database; see README.
DROP TABLE IF EXISTS holds;
DROP TABLE IF EXISTS members;

CREATE TABLE members (
    id INTEGER PRIMARY KEY,
    card_number TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    email TEXT NOT NULL,
    home_branch TEXT NOT NULL
);

CREATE TABLE holds (
    id INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members (id),
    title TEXT NOT NULL,
    branch TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'waiting',  -- waiting, ready, collected, lapsed, cancelled
    placed_on TEXT NOT NULL,
    ready_on TEXT,
    pickup_until TEXT,
    extended_by TEXT                          -- staff id of the person who extended it, if any
);
