import uuid
from pathlib import Path
from typing import Any, Dict, Optional

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ValidationAppError
from app.models.site import SiteSettings
from app.models.user import User
from app.schemas.site import (
    EmailSettingsOut,
    EmailSettingsUpdate,
    PaymentSettingsOut,
    PaymentSettingsUpdate,
    PublicPaymentInfo,
    PublicSiteConfig,
    SiteSettingsAdminOut,
)
from app.services.audit import write_audit

DEFAULT_PAYMENT: Dict[str, Any] = {
    "currency": "KES",
    "cash_enabled": True,
    "bank_enabled": False,
    "bank_name": None,
    "bank_account_name": None,
    "bank_account_number": None,
    "bank_branch": None,
    "bank_instructions": None,
    "mpesa_enabled": False,
    "mpesa_environment": "sandbox",
    "mpesa_consumer_key": None,
    "mpesa_consumer_secret": None,
    "mpesa_short_code": None,
    "mpesa_passkey": None,
    "mpesa_callback_url": "http://localhost:8000/api/v1/payments/mpesa/callback",
    "mpesa_transaction_type": "CustomerPayBillOnline",
    "mpesa_account_reference_label": "Invoice",
    "show_paybill_on_portal": True,
}

DEFAULT_PUBLIC: Dict[str, Any] = {
    "brand": "AutoBay",
    "tagline": "Premium garage OS",
    "name": "AutoBay Service Centre",
    "city": "Nairobi",
    "area": "Industrial Area",
    "address": "12 Enterprise Road, Industrial Area, Nairobi",
    "phone_display": "+254 700 123 456",
    "phone_tel": "+254700123456",
    "whatsapp_display": "+254 711 234 567",
    "whatsapp_link": "https://wa.me/254711234567",
    "email": "service@autobay.co.ke",
    "logo_url": None,
    "hero_headline": "Book in. Track the bay. Drive out informed.",
    "hero_primary_cta": "Book a service",
    "hero_secondary_cta": "Track my vehicle",
    "section_start_title": "Choose what you need to do",
    "section_start_copy": (
        "Every path continues after a quick sign-in so your bookings, jobs and payments stay private."
    ),
    "section_services_title": "What we handle in the bay",
    "section_contact_note": (
        "After-hours drop-off: call the workshop line. Keys go in the secure box at reception."
    ),
    "loader": {
        "style": "bay",
        "message": "Opening the bay…",
        "accent": "#d4af37",
        "show_brand": True,
    },
    "hours": [
        {"day": "Mon – Fri", "time": "7:30 AM – 6:00 PM"},
        {"day": "Saturday", "time": "8:00 AM – 3:00 PM"},
        {"day": "Sunday", "time": "Closed · emergency call-out"},
    ],
    "services": [
        {
            "title": "Diagnostics & service",
            "summary": "Computer diagnostics, oil service, filters and scheduled maintenance.",
        },
        {
            "title": "Brakes & suspension",
            "summary": "Pads, discs, shocks and alignment with clear quotations before work starts.",
        },
        {
            "title": "Electrical & batteries",
            "summary": "Starting, charging, sensors and battery health checks.",
        },
        {
            "title": "Body & detailing",
            "summary": "Panel work, paint touch-ups and premium detail packages.",
        },
    ],
    "proof": [
        {"label": "Bay capacity", "value": "8 bays"},
        {"label": "Typical turnaround", "value": "Same day*"},
        {"label": "Warranty", "value": "90-day parts"},
    ],
    "slides": [
        {
            "src": "https://images.unsplash.com/photo-1492144534655-ae79c964c9d7?auto=format&fit=crop&w=1800&q=80",
            "alt": "Vehicle ready for service",
            "caption": "Drop off. Track online. Collect with confidence.",
        },
        {
            "src": "https://images.unsplash.com/photo-1619642751034-765dfdf7c58e?auto=format&fit=crop&w=1800&q=80",
            "alt": "Technician working in a bright garage bay",
            "caption": "Eight bright bays — labour and parts quoted before work starts.",
        },
        {
            "src": "https://images.unsplash.com/photo-1487754180451-c456f719a1fc?auto=format&fit=crop&w=1800&q=80",
            "alt": "Service tools and workshop floor",
            "caption": "Approve quotations and pay M-Pesa from your portal.",
        },
        {
            "src": "https://images.unsplash.com/photo-1558618666-fcd25c85cd64?auto=format&fit=crop&w=1800&q=80",
            "alt": "Car detailing finish",
            "caption": "From diagnostics to detailing — one AutoBay visit.",
        },
    ],
    "offers": [
        {
            "id": "welcome-service",
            "title": "First service welcome",
            "description": "New portal customers get a bay priority slot and a courtesy wash.",
            "discount_label": "10% labour",
            "code": "WELCOME10",
            "active": True,
            "highlight": True,
            "starts_at": None,
            "ends_at": None,
            "hide_days_after_end": 2,
        }
    ],
    "intents": [
        {
            "title": "Book a service",
            "summary": "Pick an open bay slot with your name, email and phone — no account needed.",
            "cta": "See available slots",
            "intent": "book",
            "redirect": "/book",
        },
        {
            "title": "Track my vehicle",
            "summary": "Job progress is sent to the email and phone you gave at booking or reception.",
            "cta": "Contact the bay",
            "intent": "track",
            "redirect": "/#contact",
        },
        {
            "title": "Approve a quotation",
            "summary": "We email quotation links when labour and parts are ready for your decision.",
            "cta": "Ask reception",
            "intent": "quote",
            "redirect": "/#contact",
        },
        {
            "title": "Pay an invoice",
            "summary": "Pay at the cashier desk or follow the M-Pesa / bank details on your invoice SMS.",
            "cta": "Ask cashier",
            "intent": "pay",
            "redirect": "/#contact",
        },
    ],
}

ALLOWED_LOGO_TYPES = {"image/png", "image/jpeg", "image/webp", "image/svg+xml"}
ALLOWED_LOGO_EXT = {".png", ".jpg", ".jpeg", ".webp", ".svg"}


def _ensure_row(db: Session) -> SiteSettings:
    row = db.scalar(select(SiteSettings).order_by(SiteSettings.id.asc()).limit(1))
    if row:
        if not row.public_config:
            row.public_config = dict(DEFAULT_PUBLIC)
            db.flush()
        return row
    row = SiteSettings(public_config=dict(DEFAULT_PUBLIC), email_use_tls=True, email_enabled=False)
    db.add(row)
    db.flush()
    return row


def ensure_site_settings(db: Session) -> None:
    _ensure_row(db)
    db.commit()


def _normalize_public(raw: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    merged = {**DEFAULT_PUBLIC, **(raw or {})}
    default_loader = dict(DEFAULT_PUBLIC.get("loader") or {})
    incoming_loader = (raw or {}).get("loader") if isinstance((raw or {}).get("loader"), dict) else {}
    merged["loader"] = {**default_loader, **(incoming_loader or {})}
    for key in ("services", "intents"):
        items = merged.get(key) or []
        fixed = []
        for item in items:
            row_item = dict(item)
            if "summary" not in row_item and "copy" in row_item:
                row_item["summary"] = row_item.pop("copy")
            fixed.append(row_item)
        merged[key] = fixed
    return merged


def _normalize_payment(raw: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    return {**DEFAULT_PAYMENT, **(raw or {})}


def _payment_out(raw: Optional[Dict[str, Any]]) -> PaymentSettingsOut:
    cfg = _normalize_payment(raw)
    secret = bool(cfg.get("mpesa_consumer_secret"))
    passkey = bool(cfg.get("mpesa_passkey"))
    key = bool(cfg.get("mpesa_consumer_key"))
    short = bool(cfg.get("mpesa_short_code"))
    live_ready = bool(cfg.get("mpesa_enabled")) and key and secret and passkey and short
    return PaymentSettingsOut(
        currency=cfg.get("currency") or "KES",
        cash_enabled=bool(cfg.get("cash_enabled", True)),
        bank_enabled=bool(cfg.get("bank_enabled", False)),
        bank_name=cfg.get("bank_name"),
        bank_account_name=cfg.get("bank_account_name"),
        bank_account_number=cfg.get("bank_account_number"),
        bank_branch=cfg.get("bank_branch"),
        bank_instructions=cfg.get("bank_instructions"),
        mpesa_enabled=bool(cfg.get("mpesa_enabled", False)),
        mpesa_environment=cfg.get("mpesa_environment") or "sandbox",
        mpesa_consumer_key=cfg.get("mpesa_consumer_key"),
        mpesa_short_code=cfg.get("mpesa_short_code"),
        mpesa_callback_url=cfg.get("mpesa_callback_url"),
        mpesa_transaction_type=cfg.get("mpesa_transaction_type") or "CustomerPayBillOnline",
        mpesa_account_reference_label=cfg.get("mpesa_account_reference_label") or "Invoice",
        show_paybill_on_portal=bool(cfg.get("show_paybill_on_portal", True)),
        consumer_secret_set=secret,
        passkey_set=passkey,
        live_ready=live_ready,
    )


def _public_payment_info(raw: Optional[Dict[str, Any]]) -> PublicPaymentInfo:
    cfg = _normalize_payment(raw)
    mpesa_on = bool(cfg.get("mpesa_enabled")) and bool(cfg.get("mpesa_short_code"))
    return PublicPaymentInfo(
        currency=cfg.get("currency") or "KES",
        cash_enabled=bool(cfg.get("cash_enabled", True)),
        bank_enabled=bool(cfg.get("bank_enabled", False)),
        bank_name=cfg.get("bank_name") if cfg.get("bank_enabled") else None,
        bank_account_name=cfg.get("bank_account_name") if cfg.get("bank_enabled") else None,
        bank_account_number=cfg.get("bank_account_number") if cfg.get("bank_enabled") else None,
        bank_branch=cfg.get("bank_branch") if cfg.get("bank_enabled") else None,
        bank_instructions=cfg.get("bank_instructions") if cfg.get("bank_enabled") else None,
        mpesa_enabled=mpesa_on,
        mpesa_short_code=cfg.get("mpesa_short_code") if cfg.get("show_paybill_on_portal") and mpesa_on else None,
        mpesa_transaction_type=cfg.get("mpesa_transaction_type") if mpesa_on else None,
        show_paybill_on_portal=bool(cfg.get("show_paybill_on_portal", True)),
    )


def get_public_config(db: Session) -> PublicSiteConfig:
    row = _ensure_row(db)
    data = _normalize_public(row.public_config)
    data["payment_info"] = _public_payment_info(row.payment_config).model_dump()
    return PublicSiteConfig.model_validate(data)


def get_admin_settings(db: Session) -> SiteSettingsAdminOut:
    row = _ensure_row(db)
    public = get_public_config(db)
    email = EmailSettingsOut(
        enabled=row.email_enabled,
        host=row.email_host,
        port=row.email_port,
        username=row.email_username,
        from_name=row.email_from_name,
        from_address=row.email_from_address,
        use_tls=row.email_use_tls,
        password_set=bool(row.email_password),
    )
    return SiteSettingsAdminOut(
        public=public,
        email=email,
        payments=_payment_out(row.payment_config),
    )


def resolve_mpesa_runtime(db: Session) -> Dict[str, Any]:
    """Merge admin payment config over env defaults for live Daraja calls."""
    settings = get_settings()
    row = _ensure_row(db)
    cfg = _normalize_payment(row.payment_config)
    consumer_key = cfg.get("mpesa_consumer_key") or settings.mpesa_consumer_key
    consumer_secret = cfg.get("mpesa_consumer_secret") or settings.mpesa_consumer_secret
    passkey = cfg.get("mpesa_passkey") or settings.mpesa_passkey
    short_code = cfg.get("mpesa_short_code") or settings.mpesa_business_short_code
    enabled = bool(cfg.get("mpesa_enabled"))
    # If admin explicitly disabled, stay on mock even if env has keys.
    if row.payment_config is not None and cfg.get("mpesa_enabled") is False:
        enabled = False
    elif not enabled and (settings.mpesa_consumer_key and settings.mpesa_passkey):
        # Env-only setup still works when admin has not configured payments yet.
        enabled = True
    return {
        "enabled": enabled,
        "environment": cfg.get("mpesa_environment") or settings.mpesa_environment or "sandbox",
        "consumer_key": consumer_key or "",
        "consumer_secret": consumer_secret or "",
        "short_code": short_code or "",
        "passkey": passkey or "",
        "callback_url": cfg.get("mpesa_callback_url") or settings.mpesa_callback_url,
        "transaction_type": cfg.get("mpesa_transaction_type") or settings.mpesa_transaction_type,
        "configured": bool(consumer_key and consumer_secret and passkey and short_code and enabled),
    }


def update_settings(
    db: Session,
    *,
    public: Optional[Dict[str, Any]] = None,
    email: Optional[EmailSettingsUpdate] = None,
    payments: Optional[PaymentSettingsUpdate] = None,
    actor: User,
) -> SiteSettingsAdminOut:
    row = _ensure_row(db)
    if public is not None:
        current = _normalize_public(row.public_config)
        incoming = dict(public)
        incoming.pop("payment_info", None)
        current.update(incoming)
        validated = PublicSiteConfig.model_validate(_normalize_public(current))
        dumped = validated.model_dump()
        dumped.pop("payment_info", None)
        row.public_config = dumped
    if email is not None:
        row.email_enabled = email.enabled
        row.email_host = email.host
        row.email_port = email.port
        row.email_username = email.username
        row.email_from_name = email.from_name
        row.email_from_address = str(email.from_address) if email.from_address else None
        row.email_use_tls = email.use_tls
        if email.clear_password:
            row.email_password = None
        elif email.password:
            row.email_password = email.password
    if payments is not None:
        current_pay = _normalize_payment(row.payment_config)
        data = payments.model_dump(exclude_unset=True)
        clear_secret = bool(data.pop("clear_consumer_secret", False))
        clear_passkey = bool(data.pop("clear_passkey", False))
        secret = data.pop("mpesa_consumer_secret", None)
        passkey = data.pop("mpesa_passkey", None)
        for key, value in data.items():
            current_pay[key] = value
        if clear_secret:
            current_pay["mpesa_consumer_secret"] = None
        elif secret:
            current_pay["mpesa_consumer_secret"] = secret
        if clear_passkey:
            current_pay["mpesa_passkey"] = None
        elif passkey:
            current_pay["mpesa_passkey"] = passkey
        row.payment_config = current_pay
    write_audit(
        db,
        action="site.settings_updated",
        actor_user_id=actor.id,
        entity_type="site_settings",
        entity_id=str(row.id),
        summary="Site settings updated from admin panel",
    )
    db.flush()
    return get_admin_settings(db)


async def upload_logo(db: Session, upload: UploadFile, *, actor: User) -> PublicSiteConfig:
    settings = get_settings()
    content_type = (upload.content_type or "").lower()
    suffix = Path(upload.filename or "logo.png").suffix.lower() or ".png"
    if content_type not in ALLOWED_LOGO_TYPES and suffix not in ALLOWED_LOGO_EXT:
        raise ValidationAppError("Logo must be PNG, JPG, WEBP or SVG")

    max_bytes = settings.max_upload_mb * 1024 * 1024
    data = await upload.read()
    if len(data) > max_bytes:
        raise ValidationAppError(f"Logo exceeds {settings.max_upload_mb}MB limit")

    branding_dir = Path(settings.upload_dir) / "branding"
    branding_dir.mkdir(parents=True, exist_ok=True)
    filename = f"logo-{uuid.uuid4().hex[:10]}{suffix}"
    dest = branding_dir / filename
    dest.write_bytes(data)

    row = _ensure_row(db)
    public = _normalize_public(row.public_config)
    # Remove previous local logo file if under branding/
    old = public.get("logo_url")
    if isinstance(old, str) and old.startswith("/media/branding/"):
        old_path = Path(settings.upload_dir) / old.replace("/media/", "", 1)
        if old_path.exists() and old_path.is_file():
            try:
                old_path.unlink()
            except OSError:
                pass
    public["logo_url"] = f"/media/branding/{filename}"
    dumped = PublicSiteConfig.model_validate(public).model_dump()
    dumped.pop("payment_info", None)
    row.public_config = dumped
    write_audit(
        db,
        action="site.logo_uploaded",
        actor_user_id=actor.id,
        entity_type="site_settings",
        entity_id=str(row.id),
        summary="Site logo updated",
    )
    db.flush()
    return get_public_config(db)


def seed_site_settings_if_needed(db: Session) -> None:
    _ensure_row(db)
