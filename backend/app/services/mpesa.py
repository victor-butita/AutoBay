"""Safaricom Daraja STK Push provider with a safe local mock."""

from __future__ import annotations

import base64
import json
import logging
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings

logger = logging.getLogger("autobay.mpesa")


@dataclass
class StkPushResult:
    checkout_request_id: str
    merchant_request_id: str
    response_code: str
    response_description: str
    customer_message: str
    raw: Dict[str, Any]


class MpesaProvider(ABC):
    @abstractmethod
    def stk_push(
        self,
        *,
        amount: int,
        phone: str,
        account_reference: str,
        transaction_desc: str,
    ) -> StkPushResult:
        raise NotImplementedError


class MockMpesaProvider(MpesaProvider):
    """Development provider — STK initiate succeeds; payment is not verified until callback/simulate."""

    def stk_push(
        self,
        *,
        amount: int,
        phone: str,
        account_reference: str,
        transaction_desc: str,
    ) -> StkPushResult:
        checkout = f"ws_CO_{uuid.uuid4().hex[:16]}"
        merchant = f"mr_{uuid.uuid4().hex[:12]}"
        raw = {
            "MerchantRequestID": merchant,
            "CheckoutRequestID": checkout,
            "ResponseCode": "0",
            "ResponseDescription": "Success. Request accepted for processing",
            "CustomerMessage": "Success. Request accepted for processing",
            "mock": True,
            "amount": amount,
            "phone": phone,
            "account_reference": account_reference,
            "transaction_desc": transaction_desc,
        }
        logger.info("Mock STK Push initiated checkout=%s phone=%s amount=%s", checkout, phone, amount)
        return StkPushResult(
            checkout_request_id=checkout,
            merchant_request_id=merchant,
            response_code="0",
            response_description=raw["ResponseDescription"],
            customer_message=raw["CustomerMessage"],
            raw=raw,
        )


class DarajaMpesaProvider(MpesaProvider):
    def __init__(self, runtime: Dict[str, Any]) -> None:
        self.consumer_key = runtime["consumer_key"]
        self.consumer_secret = runtime["consumer_secret"]
        self.short_code = runtime["short_code"]
        self.passkey = runtime["passkey"]
        self.callback_url = runtime["callback_url"]
        self.transaction_type = runtime["transaction_type"]
        base = (
            "https://sandbox.safaricom.co.ke"
            if runtime.get("environment") == "sandbox"
            else "https://api.safaricom.co.ke"
        )
        self.base_url = base

    def _access_token(self) -> str:
        auth = base64.b64encode(f"{self.consumer_key}:{self.consumer_secret}".encode()).decode()
        with httpx.Client(timeout=30) as client:
            response = client.get(
                f"{self.base_url}/oauth/v1/generate?grant_type=client_credentials",
                headers={"Authorization": f"Basic {auth}"},
            )
            response.raise_for_status()
            return response.json()["access_token"]

    def stk_push(
        self,
        *,
        amount: int,
        phone: str,
        account_reference: str,
        transaction_desc: str,
    ) -> StkPushResult:
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        password = base64.b64encode(f"{self.short_code}{self.passkey}{timestamp}".encode()).decode()
        payload = {
            "BusinessShortCode": self.short_code,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": self.transaction_type,
            "Amount": amount,
            "PartyA": phone,
            "PartyB": self.short_code,
            "PhoneNumber": phone,
            "CallBackURL": self.callback_url,
            "AccountReference": account_reference[:12],
            "TransactionDesc": transaction_desc[:20],
        }
        token = self._access_token()
        with httpx.Client(timeout=30) as client:
            response = client.post(
                f"{self.base_url}/mpesa/stkpush/v1/processrequest",
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                content=json.dumps(payload),
            )
            data = response.json()
            if response.status_code >= 400 or str(data.get("ResponseCode", "1")) != "0":
                raise RuntimeError(data.get("errorMessage") or data.get("ResponseDescription") or "STK push failed")
            return StkPushResult(
                checkout_request_id=data["CheckoutRequestID"],
                merchant_request_id=data["MerchantRequestID"],
                response_code=str(data.get("ResponseCode")),
                response_description=data.get("ResponseDescription", ""),
                customer_message=data.get("CustomerMessage", ""),
                raw=data,
            )


def get_mpesa_provider(db: Optional[Session] = None) -> MpesaProvider:
    if db is not None:
        from app.services.site_service import resolve_mpesa_runtime

        runtime = resolve_mpesa_runtime(db)
        if runtime.get("configured"):
            return DarajaMpesaProvider(runtime)
        return MockMpesaProvider()

    settings = get_settings()
    if settings.mpesa_consumer_key and settings.mpesa_consumer_secret and settings.mpesa_passkey:
        return DarajaMpesaProvider(
            {
                "environment": settings.mpesa_environment,
                "consumer_key": settings.mpesa_consumer_key,
                "consumer_secret": settings.mpesa_consumer_secret,
                "short_code": settings.mpesa_business_short_code,
                "passkey": settings.mpesa_passkey,
                "callback_url": settings.mpesa_callback_url,
                "transaction_type": settings.mpesa_transaction_type,
            }
        )
    return MockMpesaProvider()


def normalize_msisdn(phone: str) -> str:
    digits = "".join(ch for ch in phone if ch.isdigit())
    if digits.startswith("0") and len(digits) == 10:
        return f"254{digits[1:]}"
    if digits.startswith("254") and len(digits) == 12:
        return digits
    if digits.startswith("7") and len(digits) == 9:
        return f"254{digits}"
    raise ValueError("Phone must be a valid Kenyan MSISDN")
