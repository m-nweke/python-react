import enum
import uuid

from sqlalchemy import Enum, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKey


class Role(enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    MEMBER = "member"

    @property
    def rank(self):
        return _RANKS[self]

    def at_least(self, other):
        """Role comparison for @require_role in phase 7: owner satisfies admin."""
        return self.rank >= other.rank


_RANKS = {Role.MEMBER: 0, Role.ADMIN: 1, Role.OWNER: 2}


class User(UUIDPrimaryKey, TimestampMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = (
        # Email is unique WITHIN a tenant, not globally: the same person may
        # belong to two tenants. A global unique index here is the most common
        # multi-tenant schema mistake and is very hard to undo later.
        UniqueConstraint("tenant_id", "email", name="uq_users_tenant_email"),
        Index("ix_users_tenant_id", "tenant_id"),
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str | None] = mapped_column(String(120), nullable=True)
    role: Mapped[Role] = mapped_column(
        Enum(Role, name="user_role", values_callable=lambda e: [m.value for m in e]),
        nullable=False,
        default=Role.MEMBER,
    )

    tenant = relationship("Tenant", back_populates="users")
    transactions = relationship("Transaction", back_populates="user")

    def __repr__(self):
        return f"<User {self.email} ({self.role.value})>"
