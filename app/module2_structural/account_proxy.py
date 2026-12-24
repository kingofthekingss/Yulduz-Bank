"""Protection Proxy pattern for secure account access & auditing (Module 2 — Member 2).

Wraps real Account objects behind the identical AccountInterface to enforce:
1. Frozen/blocked account checks before any balance modification.
2. Role-based access control (RBAC) validation.
3. Comprehensive audit logging of every allowed and denied access attempt.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from app.module1_creational.accounts import Account, AccountInterface


class AccountAccessDeniedError(PermissionError):
    """Raised by AccountAccessProxy when an operation violates security policy."""


@dataclass
class AuditLogEntry:
    """Immutable audit record created for every proxied account access."""

    timestamp: datetime
    account_id: str
    actor_role: str
    operation: str
    allowed: bool
    reason: str
    amount: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "account_id": self.account_id,
            "actor_role": self.actor_role,
            "operation": self.operation,
            "allowed": self.allowed,
            "reason": self.reason,
            "amount": self.amount,
        }


class AuditLogger:
    """Centralized in-memory audit log sink injected into AccountAccessProxy."""

    def __init__(self) -> None:
        self._entries: list[AuditLogEntry] = []

    def record(
        self,
        account_id: str,
        actor_role: str,
        operation: str,
        allowed: bool,
        reason: str,
        amount: float | None = None,
    ) -> AuditLogEntry:
        entry = AuditLogEntry(
            timestamp=datetime.now(timezone.utc),
            account_id=account_id,
            actor_role=actor_role,
            operation=operation,
            allowed=allowed,
            reason=reason,
            amount=amount,
        )
        self._entries.insert(0, entry)
        return entry

    def list_entries(self) -> list[AuditLogEntry]:
        return list(self._entries)


class AccountAccessProxy(AccountInterface):
    """Protection Proxy wrapping a real Account with RBAC, freeze checks, and auditing."""

    WRITE_ROLES: frozenset[str] = frozenset({"CUSTOMER", "ADMIN", "SYSTEM"})
    READ_ROLES: frozenset[str] = frozenset({"CUSTOMER", "ADMIN", "SYSTEM", "AUDITOR"})

    def __init__(
        self,
        real_account: Account,
        actor_role: str = "CUSTOMER",
        audit_logger: AuditLogger | None = None,
    ) -> None:
        self._real_account = real_account
        self._actor_role = actor_role.upper().strip()
        self._audit_logger = audit_logger or AuditLogger()

    @property
    def actor_role(self) -> str:
        return self._actor_role

    @property
    def account_id(self) -> str:
        return self._real_account.account_id

    @property
    def owner_name(self) -> str:
        return self._real_account.owner_name

    @property
    def balance(self) -> float:
        self._check_read_permission("READ_BALANCE")
        return self._real_account.balance

    @property
    def currency(self) -> str:
        return self._real_account.currency

    @property
    def is_frozen(self) -> bool:
        return self._real_account.is_frozen

    @property
    def account_type(self) -> str:
        return self._real_account.account_type

    def _check_read_permission(self, operation: str) -> None:
        if self._actor_role not in self.READ_ROLES:
            reason = f"Role '{self._actor_role}' is not authorized for {operation}."
            self._audit_logger.record(
                account_id=self._real_account.account_id,
                actor_role=self._actor_role,
                operation=operation,
                allowed=False,
                reason=reason,
            )
            raise AccountAccessDeniedError(reason)

    def _check_write_access(self, operation: str, amount: float) -> None:
        if self._actor_role not in self.WRITE_ROLES:
            reason = (
                f"Access denied: role '{self._actor_role}' lacks permission "
                f"to perform {operation} on {self._real_account.account_id}."
            )
            self._audit_logger.record(
                account_id=self._real_account.account_id,
                actor_role=self._actor_role,
                operation=operation,
                allowed=False,
                reason=reason,
                amount=amount,
            )
            raise AccountAccessDeniedError(reason)

        if self._real_account.is_frozen:
            reason = (
                f"Access denied: account {self._real_account.account_id} "
                f"is FROZEN and cannot execute {operation}."
            )
            self._audit_logger.record(
                account_id=self._real_account.account_id,
                actor_role=self._actor_role,
                operation=operation,
                allowed=False,
                reason=reason,
                amount=amount,
            )
            raise AccountAccessDeniedError(reason)

    def validate_transfer_access(self, operation: str, amount: float) -> None:
        """Pre-flight security check before running fraud pipeline or mutating balances."""
        self._check_write_access(operation, amount)
        self._audit_logger.record(
            account_id=self._real_account.account_id,
            actor_role=self._actor_role,
            operation=f"PRECHECK_{operation}",
            allowed=True,
            reason="Account is active and actor role is authorized.",
            amount=amount,
        )

    def can_withdraw(self, amount: float, target_currency: str | None = None) -> bool:
        return self._real_account.can_withdraw(amount, target_currency)

    def calculate_fee(self, amount: float, target_currency: str | None = None) -> float:
        return self._real_account.calculate_fee(amount, target_currency)

    def withdraw(self, amount: float, target_currency: str | None = None) -> float:
        self._check_write_access("WITHDRAW", amount)
        total_deducted = self._real_account.withdraw(amount, target_currency)
        self._audit_logger.record(
            account_id=self._real_account.account_id,
            actor_role=self._actor_role,
            operation="WITHDRAW",
            allowed=True,
            reason=f"Withdrew ${total_deducted:,.2f} (incl. fees).",
            amount=total_deducted,
        )
        return total_deducted

    def deposit(self, amount: float) -> float:
        self._check_write_access("DEPOSIT", amount)
        new_balance = self._real_account.deposit(amount)
        self._audit_logger.record(
            account_id=self._real_account.account_id,
            actor_role=self._actor_role,
            operation="DEPOSIT",
            allowed=True,
            reason=f"Deposited ${amount:,.2f}. New balance: ${new_balance:,.2f}.",
            amount=amount,
        )
        return new_balance

    def to_dict(self) -> dict[str, Any]:
        return self._real_account.to_dict()
