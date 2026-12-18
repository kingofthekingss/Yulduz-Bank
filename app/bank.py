"""Per-profile banking workspace. Money in the ledger is always in USD."""

from datetime import datetime, timedelta, timezone
from app.module3_behavioral.fraud_chain import build_default_fraud_pipeline
from app.module2_structural.banking_facade import BankingFacade
from app.module2_structural.repository import AccountRepository
from app.module1_creational.account_factory import get_account_factory

RATES = {"USD": 1, "EUR": 0.92, "KZT": 500, "GBP": 0.78}
CONTACTS = {
    "DA": "Daniyar Akhmetov",
    "EL": "Elena Kim",
    "AS": "Amina Sadykova",
    "ST": "Studio North",
    "CF": "Coffee Lab",
    "AB": "Arman Bekov",
}


class Active:
    def transition(self, card, action):
        if action == "freeze":
            card["is_frozen"] = True
        elif action == "close" and card["balance"] == 0:
            card["closed"] = True
        else:
            raise ValueError("state")


class Frozen:
    def transition(self, card, action):
        if action != "unfreeze":
            raise ValueError("state")
        card["is_frozen"] = False


class Closed:
    def transition(self, card, action):
        raise ValueError("state")


def change(card, action):
    state = (
        Closed() if card.get("closed") else Frozen() if card["is_frozen"] else Active()
    )
    state.transition(card, action)
    card["status"] = (
        "CLOSED" if card.get("closed") else "FROZEN" if card["is_frozen"] else "ACTIVE"
    )


class Transfer:
    def __init__(self, bank):
        self.bank = bank

    def execute(self, **data):
        return self.bank.execute_transfer(**data).to_dict()


class Cashback:
    """Decorator for approved, outgoing credit card payments to simulated contacts."""

    def __init__(self, wrapped, source):
        self.wrapped, self.source = wrapped, source

    def execute(self, **data):
        out = self.wrapped.execute(**data)
        reward = round(min(data["amount"] * 0.01, 20), 2) if out["approved"] else 0
        if reward:
            self.source.deposit(reward)
        out["cashback"] = reward
        return out


def owner(w):
    return (w["name"] + " " + w.get("surname", "")).strip()


def open_card(w, kind, amount, ident=None, frozen=False):
    bank = BankingFacade(seed_demo_data=False)
    card = bank.create_account(
        kind, owner(w), amount, account_id=ident, is_frozen=frozen
    )
    w["cards"][card.account_id] = card.to_dict()
    w["audit"] = bank.list_audit_logs() + w["audit"]


def transfer(
    w,
    src,
    dst,
    amount,
    *,
    fx="USD",
    night=False,
    new=False,
    foreign=False,
    auditor=False,
    note="",
    days=0,
    seed=False,
    limits=None,
    payee=None,
    ip="192.168.1.42",
    location="Almaty, KZ",
):
    if (
        src == dst
        or fx not in RATES
        or not 0 < amount <= 10000000
        or amount != round(amount, 2)
    ):
        raise ValueError("amount")
    cards = w["cards"]
    if src not in cards and not seed:
        raise ValueError("card")
    if fx != "USD" and (
        dst not in CONTACTS or cards[src]["account_type"] != "multicurrency"
    ):
        raise ValueError("currency")
    repo = AccountRepository()
    for key in [src, dst]:
        if key in CONTACTS:
            repo.save(
                get_account_factory("debit").open_account(
                    CONTACTS[key], 100000, account_id=key
                )
            )
        else:
            c = cards[key]
            if c.get("closed"):
                raise ValueError("card")
            repo.save(
                get_account_factory(c["account_type"]).open_account(
                    payee if key == dst and payee else owner(w),
                    c["balance"],
                    account_id=key,
                    is_frozen=c["is_frozen"],
                )
            )
    chain = (
        build_default_fraud_pipeline(limits["limit"], limits["night"])
        if limits
        else None
    )
    bank = BankingFacade(account_repo=repo, seed_demo_data=False, fraud_pipeline=chain)
    op = Transfer(bank)
    source = repo.get_required(src)
    if source.account_type == "credit" and dst in CONTACTS:
        op = Cashback(op, source)
    out = op.execute(
        sender_id=src,
        receiver_id=dst,
        amount=amount,
        currency=fx,
        ip_address="198.51.100.12" if foreign else ip,
        geolocation="High-risk foreign IP" if foreign else location,
        is_new_device=new,
        is_night_time=night,
        actor_role="AUDITOR" if auditor else "CUSTOMER",
        description=note,
    )
    stamp = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    out.update(
        direction="in" if src in CONTACTS else "out" if dst in CONTACTS else "own",
        payout=round(amount * RATES[fx], 2),
        payout_currency=fx,
        auditor=auditor,
    )
    tx = out["transaction"]
    tx.update(timestamp=stamp, currency="USD")
    logs = bank.list_audit_logs()
    for item in logs + out["notifications"]:
        item["timestamp"] = stamp
    for key in [src, dst]:
        if key in cards:
            cards[key].update(repo.get_required(key).to_dict())
    w["audit"] = logs + w["audit"]
    w["events"].insert(0, out)
    return out


def workspace(name, demo=False, surname=""):
    w = dict(
        name=name, surname=surname, cards={}, audit=[], events=[], seen="", hidden=False
    )
    open_card(w, "debit", 15000, "DEB-1001")
    open_card(w, "credit", 2500, "CRD-2001")
    if demo:
        open_card(w, "multicurrency", 3200, "MCY-3001")
        open_card(w, "debit", 900, "DEB-9999", True)
        for day, inc, spend in [
            (29, 2400, 900),
            (26, 980, 710),
            (23, 1550, 1220),
            (19, 800, 340),
            (16, 1960, 680),
            (13, 600, 720),
            (10, 1800, 490),
            (8, 1200, 800),
            (6, 480, 160),
            (5, 1240, 510),
            (4, 780, 320),
            (3, 1550, 840),
            (2, 1150, 270),
            (1, 2100, 630),
            (0, 1620, 450),
        ]:
            transfer(
                w, ["ST", "AS", "AB"][day % 3], "DEB-1001", inc, days=day, seed=True
            )
            if day == 1:
                transfer(w, "DEB-1001", "EL", 1200, night=True, new=True, days=day)
            transfer(w, "DEB-1001", ["DA", "CF", "EL"][day % 3], spend, days=day)
        w["seen"] = w["events"][1]["transaction"]["transaction_id"]
    return w
