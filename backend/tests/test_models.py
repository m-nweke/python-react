from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import Role, Tenant, Transaction, User


def make_tenant(db, slug):
    tenant = Tenant(name=slug.title(), slug=slug)
    db.session.add(tenant)
    db.session.commit()
    return tenant


def make_user(db, tenant, email, role=Role.MEMBER):
    user = User(
        tenant_id=tenant.id, email=email, password_hash="not-a-real-hash", role=role
    )
    db.session.add(user)
    db.session.commit()
    return user


class TestTenantScopedEmail:
    """Email is unique within a tenant, never globally."""

    def test_same_email_allowed_in_two_tenants(self, db):
        acme = make_tenant(db, "acme")
        globex = make_tenant(db, "globex")

        make_user(db, acme, "sam@example.com")
        make_user(db, globex, "sam@example.com")

        assert User.query.filter_by(email="sam@example.com").count() == 2

    def test_same_email_rejected_within_one_tenant(self, db):
        acme = make_tenant(db, "acme")
        make_user(db, acme, "sam@example.com")

        with pytest.raises(IntegrityError):
            make_user(db, acme, "sam@example.com")

    def test_tenant_slug_is_globally_unique(self, db):
        make_tenant(db, "acme")

        with pytest.raises(IntegrityError):
            make_tenant(db, "acme")


class TestTransaction:
    def test_amount_keeps_exact_decimal_precision(self, db):
        """Numeric, not Float: 0.10 + 0.20 must be exactly 0.30."""
        tenant = make_tenant(db, "acme")
        user = make_user(db, tenant, "sam@example.com")
        for amount in ("0.10", "0.20"):
            db.session.add(
                Transaction(
                    tenant_id=tenant.id,
                    user_id=user.id,
                    amount=Decimal(amount),
                    category="groceries",
                    occurred_at=datetime.now(timezone.utc),
                )
            )
        db.session.commit()

        total = sum(t.amount for t in Transaction.query.all())
        assert total == Decimal("0.30")

    def test_zero_amount_is_rejected(self, db):
        tenant = make_tenant(db, "acme")

        db.session.add(
            Transaction(
                tenant_id=tenant.id,
                amount=Decimal("0.00"),
                category="other",
                occurred_at=datetime.now(timezone.utc),
            )
        )
        with pytest.raises(IntegrityError):
            db.session.commit()

    def test_deleting_tenant_cascades_to_its_rows(self, db):
        tenant = make_tenant(db, "acme")
        user = make_user(db, tenant, "sam@example.com")
        db.session.add(
            Transaction(
                tenant_id=tenant.id,
                user_id=user.id,
                amount=Decimal("12.50"),
                category="dining",
                occurred_at=datetime.now(timezone.utc),
            )
        )
        db.session.commit()

        db.session.delete(tenant)
        db.session.commit()

        assert User.query.count() == 0
        assert Transaction.query.count() == 0

    def test_deleting_user_preserves_the_transaction(self, db):
        """Financial history outlives the account that recorded it."""
        tenant = make_tenant(db, "acme")
        user = make_user(db, tenant, "sam@example.com")
        db.session.add(
            Transaction(
                tenant_id=tenant.id,
                user_id=user.id,
                amount=Decimal("12.50"),
                category="dining",
                occurred_at=datetime.now(timezone.utc),
            )
        )
        db.session.commit()

        db.session.delete(user)
        db.session.commit()

        transaction = Transaction.query.one()
        assert transaction.user_id is None

    def test_occurred_at_is_independent_of_created_at(self, db):
        tenant = make_tenant(db, "acme")
        backdated = datetime.now(timezone.utc) - timedelta(days=30)
        db.session.add(
            Transaction(
                tenant_id=tenant.id,
                amount=Decimal("5.00"),
                category="transport",
                occurred_at=backdated,
            )
        )
        db.session.commit()

        transaction = Transaction.query.one()
        assert transaction.occurred_at.date() == backdated.date()
        assert transaction.created_at > transaction.occurred_at


class TestRole:
    def test_owner_outranks_admin_outranks_member(self):
        assert Role.OWNER.at_least(Role.ADMIN)
        assert Role.ADMIN.at_least(Role.MEMBER)
        assert Role.MEMBER.at_least(Role.MEMBER)

    def test_member_does_not_satisfy_admin(self):
        assert not Role.MEMBER.at_least(Role.ADMIN)
        assert not Role.ADMIN.at_least(Role.OWNER)

    def test_role_persists_as_its_string_value(self, db):
        tenant = make_tenant(db, "acme")
        make_user(db, tenant, "boss@example.com", role=Role.OWNER)

        stored = db.session.execute(
            db.text("SELECT role FROM users WHERE email = 'boss@example.com'")
        ).scalar()
        assert stored == "owner"
