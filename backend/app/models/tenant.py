from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKey


class Tenant(UUIDPrimaryKey, TimestampMixin, db.Model):
    """An isolation boundary. Every other tenant-scoped row points at one of these."""

    __tablename__ = "tenants"

    name: Mapped[str] = mapped_column(String(120), nullable=False)
    # Used at login to disambiguate an email that exists in several tenants.
    slug: Mapped[str] = mapped_column(String(64), nullable=False, unique=True, index=True)

    users = relationship(
        "User", back_populates="tenant", cascade="all, delete-orphan", passive_deletes=True
    )
    transactions = relationship(
        "Transaction",
        back_populates="tenant",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    def __repr__(self):
        return f"<Tenant {self.slug}>"
