"""Transactional workflows. Each action runs inside the caller's SQLite transaction."""

from datetime import datetime, timezone
import json, secrets
from fastapi import HTTPException
from .bank import owner, transfer
from . import operations as ops


def stamp():
    return datetime.now(timezone.utc).isoformat()


def init(c):
    c.execute(
        "create table if not exists routes(number text primary key, login text, card text, unique(login,card))"
    )
    c.execute(
        "create table if not exists cases(id integer primary key, ref text unique, customer text, data text)"
    )
    for r in c.execute("select login,data from profiles").fetchall():
        w = json.loads(r["data"])
        route_cards(c, r["login"], w)
        for e in w["events"]:
            if not e.get("mirror") and needs_case(e):
                ensure_case(c, r["login"], e)


def route_cards(c, login, w):
    for key in w["cards"]:
        if not c.execute(
            "select 1 from routes where login=? and card=?", (login, key)
        ).fetchone():
            while not c.execute(
                "insert or ignore into routes values(?,?,?)",
                (str(secrets.randbelow(9 * 10**11) + 10**11), login, key),
            ).rowcount:
                pass


def numbers(c, login):
    return dict(c.execute("select card,number from routes where login=?", (login,)))


def get_profile(c, login):
    r = c.execute("select data from profiles where login=?", (login,)).fetchone()
    if not r:
        raise HTTPException(400, "recipient")
    return json.loads(r[0])


def resolve(c, login, d):
    query = str(d.get("recipient", "")).strip().lower()
    if d.get("dst") == "number":
        num = query.replace(" ", "").replace("-", "")
        row = c.execute(
            "select login,card from routes where number=?", (num,)
        ).fetchone()
        if not row:
            raise HTTPException(400, "recipient")
        peer, key = row
    elif d.get("dst") == "profile":
        peer = query
        key = None
    else:
        raise HTTPException(400, "recipient")
    if peer == login:
        raise HTTPException(400, "self")
    w = get_profile(c, peer)
    if not key:
        key = next(
            (
                k
                for k, v in w["cards"].items()
                if v["status"] == "ACTIVE" and v["account_type"] == "debit"
            ),
            None,
        )
    if w.get("suspended") or not key or w["cards"][key]["status"] != "ACTIVE":
        raise HTTPException(400, "recipient")
    number = numbers(c, peer)[key]
    return peer, key, w, dict(name=owner(w), number=number)


def peer_transfer(c, req, login, w, d):
    peer, key, target, info = resolve(c, login, d)
    if d.get("number") != info["number"]:
        raise HTTPException(409, "recipient")
    src = d["src"]
    if src not in w["cards"] or d.get("fx", "USD") != "USD":
        raise HTTPException(400, "card")
    # A distinct key avoids collisions between profiles with identical demo card IDs.
    alias = "YB-" + info["number"]
    card = target["cards"][key]
    w["cards"][alias] = {**card, "account_id": alias}
    try:
        e = transfer(
            w,
            src,
            alias,
            float(d["amount"]),
            note=str(d.get("note", ""))[:80],
            limits=ops.rules(c),
            ip=req.client.host,
            location="Local network",
            payee=info["name"],
        )
    finally:
        updated = w["cards"].pop(alias)
    e.update(direction="out", peer_name=info["name"], peer_login=peer, peer_card=key)
    if e["approved"]:
        card["balance"] = updated["balance"]
        v = e["transaction"]
        ref = v["transaction_id"]
        received = dict(
            approved=True,
            direction="in",
            mirror=True,
            peer_login=login,
            peer_name=owner(w),
            transaction={
                **v,
                "sender_account_id": "YB-" + numbers(c, login)[src],
                "receiver_account_id": key,
                "fee": 0,
            },
            payout=v["amount"],
            payout_currency="USD",
            notifications=[],
            fraud_pipeline=dict(steps=[], total_risk_score=0, blocked_by=None),
        )
        target["events"].insert(0, received)
        message = f"Поступление · ${v['amount']:,.2f} · {owner(w)}"
        ops.push(target, message, ref)
        ops.save(c, peer, target)
        ops.log(c, req, login, peer, "RECEIVED", message, ref)
    return e


def request_topup(c, req, login, w, d):
    key = d["card"]
    amount = float(d["amount"])
    if not 0 < amount <= 1000000 or amount != round(amount, 2):
        raise HTTPException(400, "amount")
    if w["cards"][key]["status"] != "ACTIVE":
        raise HTTPException(400, "card")
    ref = "TOP-" + secrets.token_hex(6).upper()
    w.setdefault("topups", []).insert(
        0, dict(id=ref, card=key, amount=amount, status="pending", created=stamp())
    )
    title = f"Заявка на пополнение · ${amount:,.2f}"
    ops.log(c, req, login, login, "TOPUP", title + " · " + ref)
    ops.push(w, title)


def decide_topup(c, req, actor, login, w, d):
    item = next((a for a in w.get("topups", []) if a["id"] == d.get("ref")), None)
    ops.require(item and item["status"] == "pending", 409)
    verdict = d.get("status")
    reason = str(d.get("reason", "")).strip()
    ops.require(
        verdict in ("approved", "rejected")
        and len(reason) <= 300
        and (verdict != "rejected" or reason),
        400,
    )
    key, amount, ref = item["card"], item["amount"], item["id"]
    card = w["cards"][key]
    approved = verdict == "approved"
    item.update(status=verdict, reason=reason, actor=actor, decided=stamp())
    if approved:
        ops.require(not w.get("suspended") and card["status"] == "ACTIVE", 409)
        card["balance"] = round(card["balance"] + amount, 2)
        w["events"].insert(
            0,
            dict(
                approved=True,
                topup=True,
                direction="in",
                payout=amount,
                payout_currency="USD",
                notifications=[],
                transaction=dict(
                    transaction_id=ref,
                    sender_account_id="TOPUP",
                    receiver_account_id=key,
                    amount=amount,
                    currency="USD",
                    fee=0,
                    status="APPROVED",
                    timestamp=item["decided"],
                    description=reason,
                ),
                fraud_pipeline=dict(total_risk_score=0, steps=[], blocked_by=None),
            ),
        )
    title = (
        "Пополнение одобрено" if approved else "Пополнение отклонено"
    ) + f" · ${amount:,.2f} · {key}"
    ops.push(w, title + (" · " + reason if reason else ""), ref if approved else "")
    ops.log(
        c,
        req,
        actor,
        login,
        "TOPUP_" + verdict.upper(),
        title + " · " + ref + " " + reason,
    )


STATES = {
    "open": "Открыто",
    "investigating": "В работе",
    "waiting": "Ждём клиента",
    "fraud": "Мошенничество",
    "false": "Ложное срабатывание",
    "closed": "Закрыто",
}
PRIORITIES = {"low", "medium", "high", "critical"}


def needs_case(e):
    return (
        not e["approved"]
        or e.get("reported")
        or e.get("review")
        or e["fraud_pipeline"]["total_risk_score"] >= 50
    )


def ensure_case(c, login, e):
    ref = e["transaction"]["transaction_id"]
    current = c.execute("select id,data from cases where ref=?", (ref,)).fetchone()
    if current:
        return {"id": current[0], **json.loads(current[1])}
    score = e["fraud_pipeline"]["total_risk_score"]
    review = e.get("review", {})
    status = {"fraud": "fraud", "false": "false", "normal": "closed"}.get(
        review.get("decision"), "investigating" if review else "open"
    )
    at = stamp()
    case = dict(
        ref=ref,
        assignee=review.get("actor", ""),
        status=status,
        priority="critical" if score >= 90 else "high" if score >= 70 else "medium",
        created=at,
        version=0,
        history=[
            dict(stamp=at, actor="Yulduz", text="Открыто расследование", status=status)
        ],
    )
    case["id"] = c.execute(
        "insert into cases(ref,customer,data) values(?,?,?)",
        (ref, login, json.dumps(case)),
    ).lastrowid
    return case


def update_case(c, case, actor, text):
    case["version"] += 1
    case["history"].insert(
        0,
        dict(
            actor=actor,
            text=text,
            stamp=stamp(),
            status=case["status"],
            assignee=case["assignee"],
            priority=case["priority"],
        ),
    )
    c.execute("update cases set data=? where id=?", (json.dumps(case), case["id"]))


def cases(c, login=None):
    out = {}
    for row in c.execute(
        "select id,ref,data from cases" + (" where customer=?" if login else ""),
        (login,) if login else (),
    ):
        case = json.loads(row["data"])
        case["id"] = row["id"]
        if login:
            case = {k: case.get(k) for k in ("id", "status", "question", "version")}
        out[row["ref"]] = case
    return out


def report(c, req, login, w, e):
    ref = e["transaction"]["transaction_id"]
    subject = e.get("peer_login") if e.get("mirror") else login
    if e.get("mirror"):
        original = get_profile(c, subject)
        other = next(
            o for o in original["events"] if o["transaction"]["transaction_id"] == ref
        )
        other["reported"] = True
        ops.save(c, subject, original)
    case = ensure_case(c, subject, e)
    if case["status"] in ("closed", "false", "fraud"):
        case["status"] = "open"
    update_case(
        c, case, "Клиент", "Жалоба получателя" if e.get("mirror") else "Жалоба клиента"
    )
    if e.get("mirror"):
        # The report itself advances only the recipient's live revision.
        ops.log(c, req, login, subject, "CASE_NOTICE", STATES[case["status"]], ref)


def review(c, req, actor, login, w, e, d):
    case = ensure_case(c, login, e)
    ops.require(case["version"] == d.get("case_version", 0), 409)
    decision = d.get("decision")
    state = d.get("status") or {
        "fraud": "fraud",
        "false": "false",
        "normal": "closed",
    }.get(decision, "investigating")
    assignee = d.get("assignee", actor)
    priority = d.get("priority", case["priority"])
    ops.require(state in STATES and priority in PRIORITIES, 400)
    ops.require(
        (state == "open" and not assignee)
        or c.execute(
            "select 1 from staff where name=? and role!='disabled'", (assignee,)
        ).fetchone(),
        400,
    )
    if case["status"] == "closed":
        ops.require(state == "investigating", 409)
    if state == "closed":
        ops.require(decision in ("normal", "fraud", "false"), 400)
    if state in ("fraud", "false"):
        decision = state
    if state in ("open", "investigating", "waiting"):
        ops.require(decision in ("high", "suspicious"), 400)
    question = str(d.get("question", "")).strip() if state == "waiting" else ""
    ops.require(state != "waiting" or 0 < len(question) <= 300, 400)
    comment = str(d.get("comment", "")).strip()
    case.update(status=state, assignee=assignee, priority=priority, question=question)
    ops.ReviewCommand(e, decision, comment).execute(c, req, actor, login, w)
    update_case(
        c, case, actor, comment + (" · Вопрос: " + question if question else "")
    )
    w["inbox"][0]["text"] = f"INC-{case['id']:06} · {STATES[state]}" + (
        " · " + question if question else ""
    )
    if e.get("peer_login") and e["approved"]:
        peer = get_profile(c, e["peer_login"])
        ops.push(
            peer, f"Проверка перевода {case['ref']} · {STATES[state]}", case["ref"]
        )
        ops.save(c, e["peer_login"], peer)
        ops.log(
            c, req, actor, e["peer_login"], "CASE_NOTICE", STATES[state], case["ref"]
        )


def respond(c, req, login, w, d):
    row = c.execute(
        "select id,data from cases where ref=? and customer=?", (d.get("ref"), login)
    ).fetchone()
    ops.require(row, 404)
    case = json.loads(row["data"])
    case["id"] = row["id"]
    ops.require(
        case["status"] == "waiting" and case["version"] == d.get("version"), 409
    )
    answer = str(d.get("answer", "")).strip()
    ops.require(0 < len(answer) <= 500, 400)
    case.update(status="investigating", question="")
    update_case(c, case, "Клиент", answer)
    ops.push(w, "Ответ передан сотруднику", case["ref"])
    ops.log(c, req, login, login, "ANSWER", "Ответ клиента", case["ref"], True)
