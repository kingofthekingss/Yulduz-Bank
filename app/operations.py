"""Local staff console, persisted event feed and WebSocket observers."""

import asyncio, base64, io, json, os, secrets, time
from datetime import datetime, timezone
import qrcode, qrcode.image.svg
from fastapi import WebSocket, WebSocketDisconnect, HTTPException, Request, Response
from . import workflows as flows
from .bank import transfer, change, open_card, owner, workspace

LAN = os.getenv("YULDUZ_LAN", "")
PORT = int(os.getenv("YULDUZ_PORT", "8012"))
JOIN = f"http://{LAN}:{PORT}/join" if LAN else ""
ROLES = {"super", "admin", "security"}
CLASSES = {"normal", "suspicious", "high", "fraud", "false"}
DEFAULT = {"limit": 10000, "night": 500}


def schema(c):
    for query in (
        "create table if not exists staff(name text primary key,hash text,role text,seen integer default 0)",
        "create table if not exists desk(id text primary key,name text,expires real)",
        "create table if not exists log(seq integer primary key,stamp text,actor text,customer text,kind text,detail text,ref text,alert integer,ip text,device text)",
        "create table if not exists policy(id integer primary key,data text)",
        "create table if not exists devices(login text,device text,primary key(login,device))",
    ):
        c.execute(query)


def rules(c):
    r = c.execute("select data from policy where id=1").fetchone()
    return json.loads(r[0]) if r else DEFAULT.copy()


def local(req):
    return (
        req.client
        and req.client.host in {"127.0.0.1", "::1", "testclient"}
        and req.url.hostname in {"127.0.0.1", "localhost", "testserver"}
    )


def require(ok, code=403):
    if not ok:
        raise HTTPException(code, "denied")


def device(req):
    ua = req.headers.get("user-agent", "")
    return next(
        (
            s
            for s in ("iPhone", "iPad", "Android", "Macintosh", "Windows", "Linux")
            if s in ua
        ),
        "Browser",
    )


def log(c, request, actor, customer, kind, detail="", ref="", alert=False):
    cur = c.execute(
        "insert into log(stamp,actor,customer,kind,detail,ref,alert,ip,device) values(?,?,?,?,?,?,?,?,?)",
        (
            datetime.now(timezone.utc).isoformat(),
            actor,
            customer,
            kind,
            detail,
            ref,
            int(alert),
            request.client.host,
            device(request),
        ),
    )
    return cur.lastrowid


def push(w, title, ref=""):
    w.setdefault("inbox", []).insert(
        0,
        dict(
            text=title,
            ref=ref,
            stamp=datetime.now(timezone.utc).isoformat(),
            read=False,
        ),
    )


def save(c, login, w):
    c.execute("update profiles set data=? where login=?", (json.dumps(w), login))


def event(c, req, login, w, e, actor=None):
    v = e["transaction"]
    ref = v["transaction_id"]
    if flows.needs_case(e):
        flows.ensure_case(c, login, e)
    e["limits"] = rules(c)
    e["source_ip"] = req.client.host
    e["device"] = device(req)
    msg = f"{'Перевод выполнен' if e['approved'] else 'Перевод отклонён'} · ${v['amount']:,.2f}"
    if e.get("direction") == "own" and e["approved"]:
        msg += f" · зачислено на {v['receiver_account_id']}"
    push(w, msg, ref)
    log(
        c,
        req,
        actor or login,
        login,
        v["status"],
        msg,
        ref,
        not e["approved"] or e["fraud_pipeline"]["total_risk_score"] >= 50,
    )


def signin(c, req, resp, login, op):
    w = json.loads(
        c.execute("select data from profiles where login=?", (login,)).fetchone()[0]
    )
    require(not w.get("suspended"))
    marker = req.cookies.get("yb_device") or secrets.token_urlsafe(18)
    resp.set_cookie(
        "yb_device", marker, httponly=True, samesite="strict", max_age=31536000
    )
    new = c.execute(
        "insert or ignore into devices values(?,?)", (login, marker)
    ).rowcount
    if new and op == "login":
        push(w, "Вход с нового устройства · " + device(req))
        save(c, login, w)
        log(c, req, login, login, "NEW_DEVICE", device(req), alert=True)
    log(c, req, login, login, op.upper(), owner(w))


def customer_view(w):
    for k in ("audit", "reviews"):
        w.pop(k, None)
    for e in w["events"]:
        for k in ("review", "source_ip", "device"):
            e.pop(k, None)
        e["notifications"] = [
            n for n in e["notifications"] if n["channel"] != "SECURITY_ALERT"
        ]
        if e.get("direction") == "own":
            e["notifications"] = e["notifications"][:1]
    return w


def staff(c, req):
    require(local(req))
    s = c.execute(
        "select staff.* from staff join desk using(name) where id=? and expires>?",
        (req.cookies.get("yb_staff", ""), time.time()),
    ).fetchone()
    require(s is not None, 401)
    return s


class ReviewCommand:
    def __init__(self, entry, decision, comment):
        self.entry = entry
        self.decision = decision
        self.comment = comment

    def execute(self, c, req, actor, login, w):
        require(self.decision in CLASSES and 0 < len(self.comment) <= 500, 400)
        ref = self.entry["transaction"]["transaction_id"]
        last = self.entry.get("review", {}).get("version", 0)
        version = log(
            c,
            req,
            actor,
            login,
            "REVIEW",
            self.decision + " · " + self.comment,
            ref,
            self.decision == "fraud",
        )
        self.entry["review"] = dict(
            decision=self.decision,
            comment=self.comment,
            actor=actor,
            version=version,
            previous=last,
        )
        msg = {
            "fraud": "Подтверждено мошенничество",
            "normal": "Проверка завершена, нарушений нет",
            "false": "Ложное срабатывание",
            "high": "Высокий риск, идёт проверка",
            "suspicious": "Операция на проверке",
        }[self.decision]
        push(w, msg + " · " + ref, ref)


class CardCommand:
    def __init__(self, key, operation):
        self.key, self.operation = key, operation

    def execute(self, c, req, actor, login, w):
        card = w["cards"].get(self.key)
        require(card and not card.get("closed"), 400)
        freeze = self.operation == "freeze"
        require(freeze != bool(card["is_frozen"]), 409)
        if card["is_frozen"] != freeze:
            change(card, self.operation)
        card["admin_lock"] = freeze
        push(
            w,
            self.key
            + (
                " · Приостановлена службой безопасности"
                if freeze
                else " · Карта разблокирована"
            ),
        )
        log(c, req, actor, login, self.operation.upper(), self.key, alert=freeze)


def qr():
    if not JOIN:
        return ""
    buf = io.BytesIO()
    qrcode.make(JOIN, image_factory=qrcode.image.svg.SvgPathImage).save(buf)
    return base64.b64encode(buf.getvalue()).decode()


QR = qr()
connected = {}


def revision(c, name):
    return c.execute(
        "select coalesce(max(seq),0) from log" + (" where customer=?" if name else ""),
        (name,) if name else (),
    ).fetchone()[0]


class WebSocketObserver:
    def __init__(self, ws, desk, conn):
        self.ws, self.desk, self.conn = ws, desk, conn

    async def run(self):
        ws = self.ws
        if ws.headers.get("origin") != "http://" + ws.headers.get("host", "") or (
            self.desk and not local(ws)
        ):
            return await ws.close(code=1008)
        await ws.accept()
        last = None
        try:
            while True:
                with self.conn() as c:
                    if self.desk:
                        s = staff(c, ws)
                        name = None
                    else:
                        row = c.execute(
                            "select login from sessions where id=? and expires>?",
                            (ws.cookies.get("yb", ""), time.time()),
                        ).fetchone()
                        require(row, 401)
                        name = row[0]
                        connected[ws] = (name, ws.client.host, device(ws))
                    now = (
                        revision(c, name),
                        tuple(sorted(connected.values())) if self.desk else (),
                    )
                if now != last:
                    await ws.send_json(
                        dict(
                            revision=now[0],
                            presence=last is not None and now[0] == last[0],
                        )
                    )
                    last = now
                try:
                    if (await asyncio.wait_for(ws.receive(), 0.65))[
                        "type"
                    ] == "websocket.disconnect":
                        break
                except asyncio.TimeoutError:
                    pass
        except HTTPException:
            await ws.close(code=4401)
        except (WebSocketDisconnect, RuntimeError, OSError):
            pass
        finally:
            connected.pop(ws, None)


# Each preset has a fresh in-memory account and the same policy on every run.
SCENARIOS = {
    "normal": (500, {}),
    "balance": (20000, {}),
    "limit": (12500, {}),
    "foreign": (800, {"foreign": True}),
    "night": (1200, {"night": True, "new": True}),
}


def run_scenarios(key):
    require(isinstance(key, str) and (key == "all" or key in SCENARIOS), 400)
    results = []
    for name in SCENARIOS if key == "all" else [key]:
        amount, flags = SCENARIOS[name]
        result = transfer(
            workspace("Simulator"), "DEB-1001", "DA", amount, limits=DEFAULT, **flags
        )
        results.append(
            {
                "scenario": name,
                "amount": amount,
                "approved": result["approved"],
                "fraud_pipeline": result["fraud_pipeline"],
            }
        )
    return results


def install(app, conn, ph, password):
    @app.websocket("/live/{area}")
    async def socket(ws: WebSocket, area: str):
        await WebSocketObserver(ws, area == "staff", conn).run()

    @app.get("/desk/status")
    def status(request: Request):
        require(local(request))
        with conn() as c:
            return {"setup": not c.execute("select 1 from staff").fetchone()}

    @app.get("/desk/data")
    def snapshot(request: Request):
        with conn() as c:
            s = staff(c, request)
            people = []
            for r in c.execute("select login,data from profiles order by rowid desc"):
                w = json.loads(r["data"])
                people.append(
                    dict(
                        login=r["login"],
                        name=owner(w),
                        blocked=w.get("suspended", False),
                        cards=w["cards"],
                        events=[e for e in w["events"] if not e.get("mirror")],
                        topups=w.get("topups", []),
                        audit=w["audit"],
                    )
                )
            return dict(
                login=s["name"],
                role=s["role"],
                seen=s["seen"],
                people=people,
                cases=flows.cases(c),
                agents=[
                    r[0]
                    for r in c.execute(
                        "select name from staff where role!='disabled' order by name"
                    )
                ],
                online=list(set(connected.values())),
                url=JOIN,
                qr=QR,
                rules=rules(c),
                revision=revision(c, None),
                staff=[dict(r) for r in c.execute("select name,role from staff")]
                if s["role"] == "super"
                else [],
                log=[dict(r) for r in c.execute("select * from log order by seq desc")],
            )

    @app.post("/desk/{op}")
    def manage(op: str, d: dict, request: Request, response: Response):
        require(local(request))
        with conn() as c:
            name = str(d.get("name", "")).strip().lower()
            pw = str(d.get("password", ""))
            if op in ("setup", "login"):
                if op == "setup":
                    require(not c.execute("select 1 from staff").fetchone(), 409)
                    require(3 <= len(name) <= 35 and 8 <= len(pw) <= 128, 400)
                    c.execute(
                        "insert into staff(name,hash,role) values(?,?,'super')",
                        (name, ph.hash(pw)),
                    )
                r = c.execute(
                    "select hash as pw from staff where name=?", (name,)
                ).fetchone()
                require(password(r, pw), 401)
                require(
                    c.execute(
                        "select role from staff where name=?", (name,)
                    ).fetchone()[0]
                    in ROLES
                )
                token = secrets.token_urlsafe(32)
                c.execute(
                    "delete from desk where expires<=? or id=?",
                    (time.time(), request.cookies.get("yb_staff", "")),
                )
                c.execute(
                    "insert into desk values(?,?,?)", (token, name, time.time() + 28800)
                )
                response.set_cookie(
                    "yb_staff", token, httponly=True, samesite="strict", max_age=28800
                )
                log(c, request, name, "", "STAFF_LOGIN")
                return {}
            s = staff(c, request)
            actor, role = s["name"], s["role"]
            if op == "logout":
                c.execute(
                    "delete from desk where id=?", (request.cookies.get("yb_staff"),)
                )
                log(c, request, actor, "", "STAFF_LOGOUT")
                return {}
            if op == "seen":
                c.execute(
                    "update staff set seen=? where name=?", (revision(c, None), actor)
                )
                return {}
            if op == "role":
                require(role == "super" and name != actor)
                new = d.get("role")
                require(
                    new in ("security", "admin", "disabled") and 3 <= len(name) <= 35,
                    400,
                )
                old = c.execute(
                    "select role from staff where name=?", (name,)
                ).fetchone()
                require(not old or old[0] != "super")
                if old:
                    c.execute("update staff set role=? where name=?", (new, name))
                    c.execute("delete from desk where name=?", (name,))
                else:
                    require(8 <= len(pw) <= 128 and new != "disabled", 400)
                    c.execute(
                        "insert into staff(name,hash,role) values(?,?,?)",
                        (name, ph.hash(pw), new),
                    )
                log(c, request, actor, "", "ROLE", name + " · " + new)
                return {}
            if op == "scenarios":
                require(role == "super")
                return run_scenarios(d.get("scenario"))
            if op == "rules":
                require(role == "super")
                try:
                    values = {k: float(d[k]) for k in DEFAULT}
                except (TypeError, KeyError, ValueError):
                    raise HTTPException(400)
                require(0 < values["night"] <= values["limit"] <= 1000000, 400)
                c.execute(
                    "insert or replace into policy values(1,?)", (json.dumps(values),)
                )
                log(c, request, actor, "", "RULES", json.dumps(values))
                return {}
            login = str(d.get("login", ""))
            row = c.execute(
                "select data from profiles where login=?", (login,)
            ).fetchone()
            require(row, 404)
            w = json.loads(row[0])
            if op == "topup":
                require(role in ("super", "admin"))
                flows.decide_topup(c, request, actor, login, w, d)
            elif op == "review":
                e = next(
                    (
                        e
                        for e in w["events"]
                        if e["transaction"]["transaction_id"] == d.get("ref")
                    ),
                    None,
                )
                require(
                    e and e.get("review", {}).get("version", 0) == d.get("version", 0),
                    409,
                )
                require(not e.get("mirror"))
                flows.review(c, request, actor, login, w, e, d)
            elif op in ("freeze", "unfreeze"):
                require(role in ("super", "admin"))
                CardCommand(d.get("id"), op).execute(c, request, actor, login, w)
            elif op == "suspend":
                require(role in ("super", "admin") and login != "demo")
                w["suspended"] = bool(d.get("blocked"))
                if w["suspended"]:
                    c.execute("delete from sessions where login=?", (login,))
                log(
                    c, request, actor, login, "SUSPEND" if w["suspended"] else "RESTORE"
                )
            elif op == "issue":
                require(role == "super" and login == "demo")
                try:
                    amount = float(d.get("amount", 0))
                    require(0 <= amount <= 1000000, 400)
                    open_card(w, d["kind"], amount)
                    flows.route_cards(c, login, w)
                except (KeyError, TypeError, ValueError):
                    raise HTTPException(400)
                log(c, request, actor, login, "CARD", str(amount))
            elif op == "simulate":
                require(role == "super" and login == "demo")
                try:
                    e = transfer(
                        w,
                        d["src"],
                        d["dst"],
                        float(d["amount"]),
                        fx=d.get("fx", "USD"),
                        limits=rules(c),
                        **{
                            k: bool(d.get(k))
                            for k in ("night", "new", "foreign", "auditor")
                        },
                    )
                except (KeyError, TypeError, ValueError):
                    raise HTTPException(400)
                event(c, request, login, w, e, actor)
                save(c, login, w)
                return {"ref": e["transaction"]["transaction_id"]}
            else:
                raise HTTPException(404)
            save(c, login, w)
            return {}
