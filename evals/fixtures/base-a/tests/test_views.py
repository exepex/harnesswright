from tests.helpers import make_app

MEMBER = {"X-Member-Id": "1"}


def test_place_and_list(tmp_path):
    client = make_app(tmp_path).test_client()
    body = {"title": "Wolf Hall", "branch": "Stonebridge"}
    resp = client.post("/api/holds", json=body, headers=MEMBER)
    assert resp.status_code == 201
    assert resp.get_json()["status"] == "waiting"
    holds = client.get("/api/holds", headers=MEMBER).get_json()
    assert [h["title"] for h in holds] == ["Wolf Hall"]


def test_needs_signed_in_member(tmp_path):
    client = make_app(tmp_path).test_client()
    assert client.get("/api/holds").status_code == 401
