from sqlalchemy import Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TenantMixin, UUIDMixin


class NumberSequence(Base, UUIDMixin, TenantMixin):
    """Atomic counter used to generate human readable document numbers per tenant."""

    __tablename__ = "number_sequences"
    __table_args__ = (UniqueConstraint("tenant_id", "kind", "year", name="uq_number_sequences"),)

    kind: Mapped[str] = mapped_column(String(40), nullable=False)
    year: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    value: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
