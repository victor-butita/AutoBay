"""Notification providers — console email for Phase 3, SMS/WhatsApp later."""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

from app.core.config import get_settings

logger = logging.getLogger("autobay.notifications")


@dataclass
class EmailMessage:
    to: str
    subject: str
    body: str
    reply_to: Optional[str] = None


class EmailProvider(ABC):
    @abstractmethod
    def send(self, message: EmailMessage) -> None:
        raise NotImplementedError


class ConsoleEmailProvider(EmailProvider):
    def send(self, message: EmailMessage) -> None:
        logger.info(
            "EMAIL to=%s subject=%s\n%s",
            message.to,
            message.subject,
            message.body,
        )
        print(
            f"\n=== AutoBay email ===\nTo: {message.to}\nSubject: {message.subject}\n\n{message.body}\n====================\n"
        )


_provider: Optional[EmailProvider] = None


def get_email_provider() -> EmailProvider:
    global _provider
    if _provider is None:
        _provider = ConsoleEmailProvider()
    return _provider


def send_quotation_email(
    *,
    to_email: str,
    customer_name: str,
    quotation_number: str,
    job_card_number: str,
    total: str,
    currency: str,
) -> None:
    settings = get_settings()
    portal_link = f"{settings.app_url.rstrip('/')}/portal/quotations/{quotation_number}"
    body = (
        f"Hello {customer_name},\n\n"
        f"Your quotation {quotation_number} for job {job_card_number} is ready for review.\n"
        f"Estimated total: {currency} {total}\n\n"
        f"Review and approve here:\n{portal_link}\n\n"
        f"— AutoBay\n"
    )
    get_email_provider().send(
        EmailMessage(
            to=to_email,
            subject=f"Quotation {quotation_number} ready for approval",
            body=body,
        )
    )


def send_purchase_order_email(
    *,
    to_email: str,
    supplier_name: str,
    po_number: str,
    currency: str,
    total: str,
    expected_at: Optional[str],
    notes: Optional[str],
    lines: list[str],
) -> None:
    settings = get_settings()
    expected_line = f"Expected by: {expected_at}\n" if expected_at else ""
    notes_line = f"Notes: {notes}\n" if notes else ""
    body = (
        f"Hello {supplier_name},\n\n"
        f"Please find purchase order {po_number} from AutoBay.\n"
        f"Total: {currency} {total}\n"
        f"{expected_line}"
        f"{notes_line}\n"
        f"Line items:\n"
        + "\n".join(f"  - {line}" for line in lines)
        + f"\n\nReply to confirm availability and delivery.\n"
        f"Workshop: {settings.app_url.rstrip('/')}\n\n"
        f"— AutoBay Procurement\n"
    )
    get_email_provider().send(
        EmailMessage(
            to=to_email,
            subject=f"Purchase order {po_number}",
            body=body,
        )
    )


def send_appointment_confirmation_email(
    *,
    to_email: str,
    customer_name: str,
    scheduled_start: str,
    slot_label: str,
    phone: str,
) -> None:
    settings = get_settings()
    body = (
        f"Hello {customer_name},\n\n"
        f"Your AutoBay bay slot is booked.\n"
        f"When: {scheduled_start}\n"
        f"Slot: {slot_label}\n\n"
        f"We will send job progress updates to this email and SMS to {phone}. "
        f"No customer account is required.\n\n"
        f"Garage: {settings.app_url.rstrip('/')}\n\n"
        f"— AutoBay\n"
    )
    get_email_provider().send(
        EmailMessage(
            to=to_email,
            subject="AutoBay appointment confirmed",
            body=body,
        )
    )
