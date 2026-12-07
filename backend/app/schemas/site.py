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


class IntentRow(BaseModel):
    title: str
    summary: str
    cta: str
    intent: str = "portal"
    redirect: str = "/portal"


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


class SiteSettingsAdminOut(BaseModel):
    public: PublicSiteConfig
    email: EmailSettingsOut


class SiteSettingsUpdate(BaseModel):
    public: Optional[Dict[str, Any]] = None
    email: Optional[EmailSettingsUpdate] = None


class LogoUploadOut(BaseModel):
    logo_url: str
    public: PublicSiteConfig
