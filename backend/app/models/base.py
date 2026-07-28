import uuid
from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, declarative_mixin, mapped_column

from app.extensions import db


@declarative_mixin
class UUIDPrimaryKey:
    """UUID surrogate key.

    Sequential integers leak row counts and invite enumeration across tenant
    boundaries -- an attacker who sees /transactions/41 can guess 42. UUIDs cost
    a few bytes and remove the whole class of problem.
    """

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )


@declarative_mixin
class TimestampMixin:
    """When the row was written, as distinct from when the event happened.

    Defaults are server-side so rows inserted outside the ORM (migrations, seed
    scripts, psql) are stamped too.
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )


Model = db.Model
