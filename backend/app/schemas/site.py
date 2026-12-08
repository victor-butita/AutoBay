from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field


class HourRow(BaseModel):
    day: str
    time: str


class ServiceRow(BaseModel):
    title: str
    summary: str


class ProofRow(BaseModel):
    label: str
    value: str


class SlideRow(BaseModel):
    src: str
    alt: str = ""
    caption: str = ""


class OfferRow(BaseModel):
    id: str
    title: str
    description: str = ""
    discount_label: str = ""
    code: Optional[str] = None
    active: bool = True
    highlight: bool = False
    # ISO date or datetime (YYYY-MM-DD or full ISO). Empty = no schedule.
    starts_at: Optional[str] = None
    ends_at: Optional[str] = None
    # After expiry, keep showing as Closed for N days, then hide from public.
    hide_days_after_end: int = Field(default=2, ge=0, le=30)


class IntentRow(BaseModel):
    title: str
    summary: str
    cta: str
    intent: str = "portal"
    redirect: str = "/portal"


class PublicPaymentInfo(BaseModel):
    """Non-secret payment options shown to customers / POS helpers."""

    currency: str = "KES"
    cash_enabled: bool = True
    bank_enabled: bool = False
    bank_name: Optional[str] = None
    bank_account_name: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_branch: Optional[str] = None
    bank_instructions: Optional[str] = None
    mpesa_enabled: bool = False
    mpesa_short_code: Optional[str] = None
    mpesa_transaction_type: Optional[str] = None
    show_paybill_on_portal: bool = True


class LoaderSettings(BaseModel):
    """Global branded loading overlay (staff + customer)."""

    style: str = Field(default="bay", pattern="^(bay|ring|bars)$")
    message: str = Field(default="Opening the bay…", max_length=120)
    accent: str = Field(default="#d4af37", max_length=20)
    show_brand: bool = True


class PublicSiteConfig(BaseModel):
    brand: str = "AutoBay"
    tagline: str = "Premium garage OS"
    name: str = "AutoBay Service Centre"
    city: str = "Nairobi"
    area: str = "Industrial Area"
    address: str = "12 Enterprise Road, Industrial Area, Nairobi"
    phone_display: str = "+254 700 123 456"
    phone_tel: str = "+254700123456"
    whatsapp_display: str = "+254 711 234 567"
    whatsapp_link: str = "https://wa.me/254711234567"
    email: str = "service@autobay.co.ke"
    logo_url: Optional[str] = None
    hero_headline: str = "Book in. Track the bay. Drive out informed."
    hero_primary_cta: str = "Book a service"
    hero_secondary_cta: str = "Track my vehicle"
    section_start_title: str = "Choose what you need to do"
    section_start_copy: str = (
        "Every path continues after a quick sign-in so your bookings, jobs and payments stay private."
    )
    section_services_title: str = "What we handle in the bay"
    section_contact_note: str = (
        "After-hours drop-off: call the workshop line. Keys go in the secure box at reception."
    )
    hours: List[HourRow] = Field(default_factory=list)
    services: List[ServiceRow] = Field(default_factory=list)
    proof: List[ProofRow] = Field(default_factory=list)
    slides: List[SlideRow] = Field(default_factory=list)
    offers: List[OfferRow] = Field(default_factory=list)
    intents: List[IntentRow] = Field(default_factory=list)
    payment_info: PublicPaymentInfo = Field(default_factory=PublicPaymentInfo)
    loader: LoaderSettings = Field(default_factory=LoaderSettings)


class EmailSettingsOut(BaseModel):
    enabled: bool = False
    host: Optional[str] = None
    port: Optional[int] = None
    username: Optional[str] = None
    from_name: Optional[str] = None
    from_address: Optional[str] = None
    use_tls: bool = True
    password_set: bool = False


class EmailSettingsUpdate(BaseModel):
    enabled: bool = False
    host: Optional[str] = Field(default=None, max_length=255)
    port: Optional[int] = Field(default=None, ge=1, le=65535)
    username: Optional[str] = Field(default=None, max_length=255)
    password: Optional[str] = Field(default=None, max_length=255)
    from_name: Optional[str] = Field(default=None, max_length=150)
    from_address: Optional[EmailStr] = None
    use_tls: bool = True
    clear_password: bool = False


class PaymentSettingsOut(BaseModel):
    currency: str = "KES"
    cash_enabled: bool = True
    bank_enabled: bool = False
    bank_name: Optional[str] = None
    bank_account_name: Optional[str] = None
    bank_account_number: Optional[str] = None
    bank_branch: Optional[str] = None
    bank_instructions: Optional[str] = None
    mpesa_enabled: bool = False
    mpesa_environment: str = "sandbox"
    mpesa_consumer_key: Optional[str] = None
    mpesa_short_code: Optional[str] = None
    mpesa_callback_url: Optional[str] = None
    mpesa_transaction_type: str = "CustomerPayBillOnline"
    mpesa_account_reference_label: str = "Invoice"
    show_paybill_on_portal: bool = True
    consumer_secret_set: bool = False
    passkey_set: bool = False
    live_ready: bool = False


class PaymentSettingsUpdate(BaseModel):
    currency: Optional[str] = Field(default=None, max_length=8)
    cash_enabled: Optional[bool] = None
    bank_enabled: Optional[bool] = None
    bank_name: Optional[str] = Field(default=None, max_length=120)
    bank_account_name: Optional[str] = Field(default=None, max_length=150)
    bank_account_number: Optional[str] = Field(default=None, max_length=64)
    bank_branch: Optional[str] = Field(default=None, max_length=120)
    bank_instructions: Optional[str] = Field(default=None, max_length=1000)
    mpesa_enabled: Optional[bool] = None
    mpesa_environment: Optional[str] = Field(default=None, pattern="^(sandbox|production)$")
    mpesa_consumer_key: Optional[str] = Field(default=None, max_length=255)
    mpesa_consumer_secret: Optional[str] = Field(default=None, max_length=255)
    mpesa_short_code: Optional[str] = Field(default=None, max_length=32)
    mpesa_passkey: Optional[str] = Field(default=None, max_length=255)
    mpesa_callback_url: Optional[str] = Field(default=None, max_length=500)
    mpesa_transaction_type: Optional[str] = Field(default=None, max_length=80)
    mpesa_account_reference_label: Optional[str] = Field(default=None, max_length=40)
    show_paybill_on_portal: Optional[bool] = None
    clear_consumer_secret: bool = False
    clear_passkey: bool = False


class SiteSettingsAdminOut(BaseModel):
    public: PublicSiteConfig
    email: EmailSettingsOut
    payments: PaymentSettingsOut


class SiteSettingsUpdate(BaseModel):
    public: Optional[Dict[str, Any]] = None
    email: Optional[EmailSettingsUpdate] = None
    payments: Optional[PaymentSettingsUpdate] = None


class LogoUploadOut(BaseModel):
    logo_url: str
    public: PublicSiteConfig
