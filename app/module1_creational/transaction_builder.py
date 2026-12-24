"""Builder pattern for complex Transaction objects (Module 1 — Member 1).

Separates the step-by-step construction and validation of rich financial
transaction payloads (accounts, amount, currency, timestamp, IP, geolocation,
and device risk signals) from their domain representation.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


@dataclass
class Transaction:
    """Rich financial transaction aggregate built via TransactionBuilder."""

    transaction_id: str
    sender_account_id: str
    receiver_account_id: str
    amount: float
    currency: str
    timestamp: datetime
    ip_address: str
    geolocation: str
    is_new_device: bool
    is_night_time: bool
    device_fingerprint: str = "DEV-TRUSTED-001"
    description: str = ""
    fee: float = 0.0
    status: str = "PENDING"
    block_reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "transaction_id": self.transaction_id,
            "sender_account_id": self.sender_account_id,
            "receiver_account_id": self.receiver_account_id,
            "amount": self.amount,
            "currency": self.currency,
            "timestamp": self.timestamp.isoformat(),
            "ip_address": self.ip_address,
            "geolocation": self.geolocation,
            "is_new_device": self.is_new_device,
            "is_night_time": self.is_night_time,
            "device_fingerprint": self.device_fingerprint,
            "description": self.description,
            "fee": self.fee,
            "status": self.status,
            "block_reason": self.block_reason,
        }


class TransactionBuilder:
    """Fluent Builder for constructing validated Transaction instances."""

    def __init__(self) -> None:
        self._transaction_id: str | None = None
        self._sender_account_id: str | None = None
        self._receiver_account_id: str | None = None
        self._amount: float | None = None
        self._currency: str = "USD"
        self._timestamp: datetime | None = None
        self._ip_address: str = "192.168.1.10"
        self._geolocation: str = "Almaty, KZ"
        self._is_new_device: bool = False
        self._is_night_time: bool = False
        self._device_fingerprint: str = "DEV-TRUSTED-001"
        self._description: str = ""
        self._fee: float = 0.0

    def with_id(self, transaction_id: str) -> TransactionBuilder:
        self._transaction_id = transaction_id.strip()
        return self

    def with_accounts(self, sender_id: str, receiver_id: str) -> TransactionBuilder:
        self._sender_account_id = sender_id.strip()
        self._receiver_account_id = receiver_id.strip()
        return self

    def with_amount(self, amount: float, currency: str = "USD") -> TransactionBuilder:
        self._amount = round(float(amount), 2)
        self._currency = currency.upper().strip()
        return self

    def with_fee(self, fee: float) -> TransactionBuilder:
        self._fee = round(float(fee), 2)
        return self

    def with_timestamp(self, timestamp: datetime) -> TransactionBuilder:
        self._timestamp = timestamp
        return self

    def with_network_context(
        self,
        ip_address: str,
        geolocation: str,
    ) -> TransactionBuilder:
        self._ip_address = ip_address.strip()
        self._geolocation = geolocation.strip()
        return self

    def with_device_context(
        self,
        is_new_device: bool,
        is_night_time: bool,
        device_fingerprint: str | None = None,
    ) -> TransactionBuilder:
        self._is_new_device = bool(is_new_device)
        self._is_night_time = bool(is_night_time)
        if device_fingerprint:
            self._device_fingerprint = device_fingerprint.strip()
        else:
            self._device_fingerprint = (
                f"DEV-UNRECOGNIZED-{uuid.uuid4().hex[:4].upper()}"
                if self._is_new_device
                else "DEV-TRUSTED-001"
            )
        return self

    def with_description(self, description: str) -> TransactionBuilder:
        self._description = description.strip()
        return self

    def build(self) -> Transaction:
        """Validate all required invariants and return the constructed Transaction."""
        if not self._sender_account_id or not self._receiver_account_id:
            raise ValueError("Both sender and receiver account IDs must be provided.")
        if self._sender_account_id == self._receiver_account_id:
            raise ValueError("Sender and receiver accounts must be different.")
        if self._amount is None or self._amount <= 0:
            raise ValueError("Transaction amount must be strictly greater than zero.")
        if self._fee < 0:
            raise ValueError("Transaction fee cannot be negative.")

        tx_id = self._transaction_id or f"TXN-{uuid.uuid4().hex[:8].upper()}"
        timestamp = self._timestamp or datetime.now(timezone.utc)

        return Transaction(
            transaction_id=tx_id,
            sender_account_id=self._sender_account_id,
            receiver_account_id=self._receiver_account_id,
            amount=self._amount,
            currency=self._currency,
            timestamp=timestamp,
            ip_address=self._ip_address,
            geolocation=self._geolocation,
            is_new_device=self._is_new_device,
            is_night_time=self._is_night_time,
            device_fingerprint=self._device_fingerprint,
            description=self._description,
            fee=self._fee,
            status="PENDING",
        )
