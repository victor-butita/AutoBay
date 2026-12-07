from typing import Any, Dict, Optional

from sqlalchemy import Boolean, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class SiteSettings(Base, TimestampMixin):
    """Singleton garage site configuration controlled from the admin panel."""

    __tablename__ = "site_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Public + marketing payload (branding, copy, offers, hours, slides, etc.)
    public_config: Mapped[Dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    # SMTP / outbound email (secrets never returned in full on GET)
    email_host: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email_port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    email_username: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email_password: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    email_from_name: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    email_from_address: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    email_use_tls: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    email_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # Daraja + cash/bank payment configuration (secrets masked on read)
    payment_config: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
