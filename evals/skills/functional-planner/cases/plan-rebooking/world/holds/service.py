"""Hold rules for the members' app. Figures here follow docs/holds-policy.md."""

from datetime import date, timedelta

from holds.db import get_db

BRANCHES = ("Central", "Millbrook", "Eastgate", "Harbour Road", "Willow Park", "Stonebridge")
PICKUP_DAYS = 7          # a ready hold waits this many days at the branch
STAFF_EXTENSION_DAYS = 7  # the most a branch can add, once, when a member asks
MAX_ACTIVE_HOLDS = 15


class HoldError(Exception):
    """A request the holds policy does not allow."""


def active_count(member_id):
    row = get_db().execute(
        "SELECT COUNT(*) FROM holds WHERE member_id = ? AND status IN ('waiting', 'ready')",
        (member_id,),
    ).fetchone()
    return row[0]


def place_hold(member_id, title, branch, today=None):
    if branch not in BRANCHES:
        raise HoldError(f"Unknown branch: {branch}")
    if active_count(member_id) >= MAX_ACTIVE_HOLDS:
        raise HoldError(f"Members can have at most {MAX_ACTIVE_HOLDS} active holds.")
    today = today or date.today()
    db = get_db()
    cur = db.execute(
        "INSERT INTO holds (member_id, title, branch, placed_on) VALUES (?, ?, ?, ?)",
        (member_id, title, branch, today.isoformat()),
    )
    db.commit()
    return cur.lastrowid


def get_hold(hold_id):
    hold = get_db().execute("SELECT * FROM holds WHERE id = ?", (hold_id,)).fetchone()
    if hold is None:
        raise HoldError(f"No hold {hold_id}")
    return hold


def mark_ready(hold_id, today=None):
    """Called when the item is on the branch's holds shelf. Starts the pickup window."""
    hold = get_hold(hold_id)
    if hold["status"] != "waiting":
        raise HoldError("Only a waiting hold can be made ready.")
    today = today or date.today()
    until = today + timedelta(days=PICKUP_DAYS)
    db = get_db()
    db.execute(
        "UPDATE holds SET status = 'ready', ready_on = ?, pickup_until = ? WHERE id = ?",
        (today.isoformat(), until.isoformat(), hold_id),
    )
    db.commit()
    return until


def collect(hold_id):
    if get_hold(hold_id)["status"] != "ready":
        raise HoldError("Only a ready hold can be collected.")
    db = get_db()
    db.execute("UPDATE holds SET status = 'collected' WHERE id = ?", (hold_id,))
    db.commit()


def staff_extend(hold_id, staff_id, days=STAFF_EXTENSION_DAYS):
    """Branch staff extend a ready hold once, when the member phones or asks at the desk."""
    hold = get_hold(hold_id)
    if hold["status"] != "ready":
        raise HoldError("Only a ready hold can be extended.")
    if hold["extended_by"]:
        raise HoldError("This hold has already been extended once.")
    if not 1 <= days <= STAFF_EXTENSION_DAYS:
        raise HoldError(f"An extension is 1 to {STAFF_EXTENSION_DAYS} days.")
    until = date.fromisoformat(hold["pickup_until"]) + timedelta(days=days)
    db = get_db()
    db.execute(
        "UPDATE holds SET pickup_until = ?, extended_by = ? WHERE id = ?",
        (until.isoformat(), staff_id, hold_id),
    )
    db.commit()
    return until


def lapse_expired(today=None):
    """Nightly job: ready holds past their pickup date lapse. Returns the lapsed hold ids."""
    today = today or date.today()
    db = get_db()
    rows = db.execute(
        "SELECT id FROM holds WHERE status = 'ready' AND pickup_until < ?",
        (today.isoformat(),),
    ).fetchall()
    ids = [row["id"] for row in rows]
    db.executemany("UPDATE holds SET status = 'lapsed' WHERE id = ?", [(i,) for i in ids])
    db.commit()
    return ids


def holds_for_member(member_id):
    return get_db().execute(
        "SELECT * FROM holds WHERE member_id = ? ORDER BY placed_on DESC", (member_id,)
    ).fetchall()
