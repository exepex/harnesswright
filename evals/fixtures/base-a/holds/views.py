"""JSON endpoints the members' site calls. Sign-in is handled by the library portal in front of us."""

from flask import Blueprint, abort, jsonify, request

from holds import service

bp = Blueprint("holds", __name__, url_prefix="/api")


def current_member_id():
    # The portal sets this header after sign-in; it never reaches us unsigned in production.
    member = request.headers.get("X-Member-Id")
    if member is None:
        abort(401)
    return int(member)


def as_dict(hold):
    return {key: hold[key] for key in hold.keys() if key != "extended_by"}


@bp.errorhandler(service.HoldError)
def hold_error(err):
    return jsonify(error=str(err)), 409


@bp.get("/holds")
def list_holds():
    member_id = current_member_id()
    return jsonify([as_dict(h) for h in service.holds_for_member(member_id)])


@bp.post("/holds")
def place_hold():
    member_id = current_member_id()
    body = request.get_json(force=True)
    hold_id = service.place_hold(member_id, body["title"], body["branch"])
    return jsonify(as_dict(service.get_hold(hold_id))), 201

