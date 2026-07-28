import uuid

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.base import TimestampMixin, UUIDPrimaryKey

CATEGORIES = (
    "groceries",
    "transport",
    "housing",
    "utilities",
    "dining",
    "health",
    "entertainment",
    "income",
    "other",
)


class Transaction(UUIDPrimaryKey, TimestampMixin, db.Model):
    __tablename__ = "transactions"
    __table_args__ = (
        # Every query filters on tenant_id, so it leads the index; occurred_at
        # descending matches the default list ordering, making this covering
        # for the common page-one read.
        Index("ix_transactions_tenant_occurred", "tenant_id", "occurred_at"),
        Index("ix_transactions_user_id", "user_id"),
        CheckConstraint("amount <> 0", name="ck_transactions_amount_nonzero"),
    )

    tenant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("tenants.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    # Numeric, never Float: binary floating point cannot represent 0.10 exactly
    # and the error compounds under SUM().
    amount: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    description: Mapped[str] = mapped_column(String(500), nullable=True)
    # When the money moved (user data), as opposed to created_at (system data).
    occurred_at: Mapped["DateTime"] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    tenant = relationship("Tenant", back_populates="transactions")
    user = relationship("User", back_populates="transactions")

    def __repr__(self):
        return f"<Transaction {self.amount} {self.category}>"
