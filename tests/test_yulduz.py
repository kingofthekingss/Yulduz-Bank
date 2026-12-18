from fastapi.testclient import TestClient
import pytest, pyotp
from app import main
from app.bank import workspace, transfer


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "DB", tmp_path / "test.db")
    main.init()
    return TestClient(main.app, headers={"x-yulduz": "1"})


@pytest.mark.parametrize(
    "amount,flags,reason",
    [
        (450, {}, None),
        (12500, {}, "AmountLimitHandler"),
        (800, dict(foreign=True), "GeoLocationHandler"),
        (1200, dict(night=True, new=True), "DeviceAndTimeHandler"),
        (300, dict(src="DEB-9999"), "AccountAccessProxy"),
        (100, dict(auditor=True), "AccountAccessProxy"),
        (50000, {}, "BalanceCheckHandler"),
        (499, dict(night=True, new=True), None),
        (500, dict(night=True, new=True), "DeviceAndTimeHandler"),
    ],
)
def test_rules(client, amount, flags, reason):
    client.post("/api/demo", json={})
    initial = client.get("/api/me").json()["cards"]
    assert client.post(
        "/desk/setup", json={"name": "manager", "password": "unit-test-123"}
    ).is_success
    result = client.post(
        "/desk/simulate",
        json={
            "login": "demo",
            "src": "DEB-1001",
            "dst": "DA",
            "amount": amount,
            **flags,
        },
    )
    assert result.is_success
    r = client.get("/desk/data").json()["people"][0]["events"][0]
    assert r["fraud_pipeline"]["blocked_by"] == reason
    assert len(r["notifications"]) == (3 if reason else 2)
    if reason:
        assert initial == client.get("/api/me").json()["cards"]


def test_rewards_and_fx():
    w = workspace("test", demo=True)
    assert transfer(w, "CRD-2001", "DA", 100)["cashback"] == 1
    assert w["cards"]["CRD-2001"]["balance"] == 2401
    r = transfer(w, "MCY-3001", "DA", 100, fx="KZT")
    assert r["payout"] == 50000 and w["cards"]["MCY-3001"]["balance"] == 3098.5
    transfer(w, "DEB-1001", "CRD-2001", 100)
    assert w["cards"]["CRD-2001"]["balance"] == 2501


def test_cards(client):
    client.post("/api/demo", json={})
    assert set(client.get("/api/me").json()["cards"]) == {
        "DEB-1001", "CRD-2001", "MCY-3001", "DEB-9999"
    }
    assert client.post("/api/card", json=dict(kind="debit", amount=0)).is_success
    key = list(client.get("/api/me").json()["cards"])[-1]
    for a in ("freeze", "unfreeze", "close"):
        assert client.post("/api/state", json=dict(id=key, action=a)).status_code == 200
    assert (
        client.post("/api/state", json=dict(id=key, action="unfreeze")).status_code
        == 400
    )


def test_profile(client):
    creds = dict(login="student", password="test-only-742")
    assert client.get("/api/me").status_code == 401
    assert client.post(
        "/api/register", json=dict(**creds, name="Student", surname="A")
    ).is_success
    initial = client.get("/api/me").json()["cards"]
    assert set(initial) == {"DEB-1001", "CRD-2001"}
    assert client.post("/api/card", json={"kind": "multicurrency"}).is_success
    profile = client.get("/api/me").json()
    added, = profile["cards"].keys() - initial.keys()
    assert profile["cards"][added]["account_type"] == "multicurrency"
    assert profile["cards"][added]["balance"] == 0
    assert len(profile["numbers"][added]) == 12
    k = client.post("/api/setup", json=creds).json()
    assert k["qr"]
    backup = client.post(
        "/api/enable", json=dict(**creds, code=pyotp.TOTP(k["key"]).now())
    ).json()["backup"]
    client.post("/api/logout", json={})
    assert client.post("/api/login", json=creds).json()["challenge"]
    assert client.post("/api/login", json=dict(**creds, code=backup)).is_success
    assert client.get("/api/me").json()["events"] == []
    client.post("/api/logout", json={})
    assert client.post("/api/login", json=dict(**creds, code=backup)).status_code == 400


def test_persist(client):
    client.post("/api/demo", json={})
    r = client.post(
        "/api/transfer", json=dict(src="DEB-1001", dst="DA", amount=10)
    ).json()
    main.init()
    assert client.get("/api/me").json()["events"][0] == r


@pytest.mark.parametrize(
    "field,value,error",
    [
        ("name", "Ян", "name"),
        ("surname", "  ", "surname"),
        ("password", "12345", "length"),
        ("name", "А 1", "name"),
    ],
)
def test_fields(client, field, value, error):
    payload = dict(
        name="Александр", surname="Л", login="demo-user", password="test-123"
    )
    payload[field] = value
    response = client.post("/api/register", json=payload)
    assert response.status_code == 400 and response.json()["detail"] == error


def test_short_names(client):
    credentials = dict(login="student-q", password="test-123")
    assert client.post(
        "/api/register", json=dict(**credentials, name="Лин", surname="Я")
    ).is_success
    assert client.get("/api/me").json()["cards"]["DEB-1001"]["owner_name"] == "Лин Я"
    assert client.post("/api/profile", json=dict(name="Али", surname="К")).is_success
    client.post("/api/logout", json={})
    assert client.post("/api/login", json=credentials).is_success
    assert client.get("/api/me").json()["surname"] == "К"


def office_client():
    return TestClient(main.app, headers={"x-yulduz": "1"})


def setup_staff():
    a = office_client()
    assert a.post(
        "/desk/setup", json={"name": "lead", "password": "unit-only-123"}
    ).is_success
    return a


def test_full_review(client):
    a = setup_staff()
    assert client.post("/api/join", json={"name": "Bob", "surname": "T"}).is_success
    assert set(client.get("/api/me").json()["cards"]) == {"DEB-1001", "CRD-2001"}
    login = client.get("/api/me").json()["login"]
    transfer_data = dict(src="DEB-1001", dst="DA", amount=12500)
    tx = client.post("/api/transfer", json=transfer_data).json()
    assert not tx["approved"]
    ref = tx["transaction"]["transaction_id"]
    assert a.get("/desk/data").json()["log"][0]["alert"]
    choice = dict(login=login, ref=ref, decision="fraud", comment="Training")
    assert a.post("/desk/review", json=choice).is_success
    assert a.post("/desk/review", json=choice).status_code == 409
    assert "review" not in client.get("/api/me").json()["events"][0]
    target = dict(login=login, id="DEB-1001")
    assert a.post("/desk/freeze", json=target).is_success
    transfer_data["amount"] = 23
    assert (
        client.post("/api/transfer", json=transfer_data).json()["fraud_pipeline"][
            "blocked_by"
        ]
        == "AccountAccessProxy"
    )
    assert (
        client.post(
            "/api/state", json=dict(id="DEB-1001", action="unfreeze")
        ).status_code
        == 403
    )
    assert a.post("/desk/unfreeze", json=target).is_success
    assert client.post("/api/transfer", json=transfer_data).json()["approved"]
    assert a.post("/desk/suspend", json=dict(login=login, blocked=True)).is_success
    assert client.get("/api/me").status_code == 401


def test_role_limits(client):
    a = setup_staff()
    assert client.get("/desk/data").status_code == 401
    creds = dict(name="analyst", password="unit-only-pass")
    assert a.post("/desk/role", json=dict(**creds, role="security")).is_success
    assert client.post("/desk/login", json=creds).is_success
    assert client.post("/desk/scenarios", json={"scenario": "all"}).status_code == 403
    assert (
        client.post("/desk/freeze", json=dict(login="demo", id="DEB-1001")).status_code
        == 403
    )
    assert (
        client.post("/desk/rules", json=dict(limit=500, night=100)).status_code == 403
    )
    assert a.post("/desk/rules", json=dict(limit=500, night=100)).is_success
    client.post("/api/demo", json={})
    assert not client.post(
        "/api/transfer", json=dict(src="DEB-1001", dst="DA", amount=501)
    ).json()["approved"]
    assert (
        client.post("/api/card", json=dict(kind="credit", amount=99)).status_code == 400
    )
    assert (
        client.post(
            "/api/transfer",
            json=dict(src="DEB-1001", dst="DA", amount=50, foreign=True),
        ).status_code
        == 403
    )
    assert a.post("/desk/role", json=dict(name="analyst", role="disabled")).is_success
    assert client.get("/desk/data").status_code == 401
    assert client.post("/desk/login", json=creds).status_code == 403


def test_live(client):
    a = setup_staff()
    assert client.post("/api/join", json={"name": "Dan", "surname": "X"}).is_success
    with a.websocket_connect(
        "/live/staff", headers={"origin": "http://testserver"}
    ) as admin:
        start = admin.receive_json()["revision"]
        with client.websocket_connect(
            "/live/client", headers={"origin": "http://testserver"}
        ) as phone:
            before = phone.receive_json()["revision"]
            client.post(
                "/api/transfer", json=dict(src="DEB-1001", dst="DA", amount=15000)
            )
            update = admin.receive_json()
            if update["presence"]:
                update = admin.receive_json()
            assert update["revision"] > start
            assert phone.receive_json()["revision"] > before


def test_quick_scenarios(client):
    staff = setup_staff()
    assert staff.post("/desk/rules", json={"limit": 200, "night": 50}).is_success
    before = staff.get("/desk/data").json()

    def run(name):
        response = staff.post("/desk/scenarios", json={"scenario": name})
        assert response.is_success
        return response.json()

    checks = [
        "BalanceCheckHandler",
        "AmountLimitHandler",
        "GeoLocationHandler",
        "DeviceAndTimeHandler",
    ]
    results = run("all")
    assert [item["scenario"] for item in results] == [
        "normal",
        "balance",
        "limit",
        "foreign",
        "night",
    ]
    for i, item in enumerate(results):
        assert item["approved"] is (i == 0)
        pipeline = item["fraud_pipeline"]
        assert pipeline["total_risk_score"] == [0, 40, 75, 85, 90][i]
        assert pipeline["blocked_by"] == (checks[i - 1] if i else None)
        assert [s["handler_name"] for s in pipeline["steps"]] == checks[: i or 4]
        (one,) = run(item["scenario"])
        assert one["fraud_pipeline"]["blocked_by"] == pipeline["blocked_by"]

    after = staff.get("/desk/data").json()
    for key in ("people", "cases", "revision", "log", "rules"):
        assert before[key] == after[key]
    for invalid in ("unknown", None, []):
        assert (
            staff.post("/desk/scenarios", json={"scenario": invalid}).status_code == 400
        )
