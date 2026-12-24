import pytest
from fastapi.testclient import TestClient
from app import main


def client():
    return TestClient(main.app, headers={"x-yulduz": "1"})


def post(c, op, **data):
    r = c.post(op, json=data)
    assert r.is_success, (op, r.status_code, r.text)
    return r.json()


def me(c):
    return c.get("/api/me").json()


def snapshot(a):
    return a.get("/desk/data").json()


@pytest.fixture
def users(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "bank.sqlite3")
    main.init()
    a, b, staff = client(), client(), client()
    for c, name in [(a, "Alina"), (b, "Boris")]:
        post(
            c,
            "/api/register",
            login=name.lower(),
            name=name,
            surname="A",
            password="testing-1",
        )
    post(staff, "/desk/setup", name="boss", password="testing-2")
    return a, b, staff


def test_peer(users):
    a, b, staff = users
    info = post(a, "/api/recipient", dst="profile", recipient="Boris")
    assert info["number"] == me(b)["numbers"]["DEB-1001"]
    assert info["number"] != me(a)["numbers"]["DEB-1001"]
    outgoing = post(
        a,
        "/api/transfer",
        src="DEB-1001",
        dst="profile",
        recipient="boris",
        amount=450,
        number=info["number"],
    )
    assert outgoing["approved"]
    assert me(a)["cards"]["DEB-1001"]["balance"] == 14550
    assert me(b)["cards"]["DEB-1001"]["balance"] == 15450
    ref = outgoing["transaction"]["transaction_id"]
    assert me(b)["events"][0]["transaction"]["transaction_id"] == ref
    assert (
        sum(
            e["transaction"]["transaction_id"] == ref
            for p in snapshot(staff)["people"]
            for e in p["events"]
        )
        == 1
    )
    before = me(a)["revision"]
    post(b, "/api/report", id=ref)
    sender = me(a)
    assert sender["revision"] > before
    assert sender["cases"][ref]["status"] == "open"
    assert sender["events"][0]["reported"]
    assert ref in snapshot(staff)["cases"]
    n = me(a)["numbers"]["CRD-2001"]
    post(
        b,
        "/api/transfer",
        src="DEB-1001",
        dst="number",
        recipient=n,
        number=n,
        amount=10.25,
    )
    main.init()
    assert me(a)["cards"]["CRD-2001"]["balance"] == 2510.25
    assert me(a)["numbers"]["CRD-2001"] == n


def test_blocked_and_stale(users):
    a, b, staff = users
    n = me(b)["numbers"]["DEB-1001"]
    data = dict(
        src="DEB-1001", dst="profile", recipient="boris", number=n, amount=11000
    )
    assert not post(a, "/api/transfer", **data)["approved"]
    assert me(b)["events"] == []
    assert len(me(a)["cases"]) == 1
    post(staff, "/desk/freeze", login="boris", id="DEB-1001")
    assert a.post("/api/transfer", json={**data, "amount": 50}).status_code == 400
    assert me(a)["cards"]["DEB-1001"]["balance"] == 15000
    assert (
        a.post(
            "/api/recipient", json=dict(dst="profile", recipient="alina")
        ).status_code
        == 400
    )


def test_topups(users):
    a, b, staff = users
    post(a, "/api/topup", card="DEB-1001", amount=60.25)
    assert me(a)["cards"]["DEB-1001"]["balance"] == 15000
    ref = me(a)["topups"][0]["id"]
    decision = dict(ref=ref, status="approved", login="alina")
    assert b.post("/desk/topup", json=decision).status_code == 401
    post(staff, "/desk/topup", **decision)
    assert staff.post("/desk/topup", json=decision).status_code == 409
    assert me(a)["cards"]["DEB-1001"]["balance"] == 15060.25
    assert me(a)["events"][0]["topup"]
    post(a, "/api/topup", card="DEB-1001", amount=100)
    ref = me(a)["topups"][0]["id"]
    post(staff, "/desk/topup", login="alina", ref=ref, status="rejected", reason="test")
    assert me(a)["topups"][0]["reason"] == "test"
    assert me(a)["cards"]["DEB-1001"]["balance"] == 15060.25
    post(a, "/api/state", id="DEB-1001", action="freeze")
    assert (
        a.post("/api/topup", json=dict(card="DEB-1001", amount=10)).status_code == 400
    )


def test_case(users):
    a, b, staff = users
    ref = post(a, "/api/transfer", src="DEB-1001", dst="DA", amount=12000)[
        "transaction"
    ]["transaction_id"]
    d = dict(
        login="alina",
        ref=ref,
        decision="suspicious",
        status="waiting",
        question="Yours?",
        assignee="boss",
        priority="critical",
        comment="Private note",
    )
    post(staff, "/desk/review", **d)
    v = me(a)["cases"][ref]
    assert v["question"] == "Yours?" and "Private note" not in str(me(a))
    answer = dict(ref=ref, answer="No", version=v["version"])
    assert b.post("/api/answer", json=answer).status_code == 404
    post(a, "/api/answer", **answer)
    assert a.post("/api/answer", json=answer).status_code == 409
    for status in ("fraud", "closed", "investigating"):
        snap = snapshot(staff)
        case = snap["cases"][ref]
        e = next(p for p in snap["people"] if p["login"] == "alina")["events"][0]
        d.update(
            status=status,
            decision="suspicious" if status == "investigating" else "fraud",
            version=e["review"]["version"],
            case_version=case["version"],
        )
        post(staff, "/desk/review", **d)
    assert len(snapshot(staff)["cases"][ref]["history"]) == 6
    assert not me(a)["events"][0]["approved"]
