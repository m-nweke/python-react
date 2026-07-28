"""Model package.

Imported for its side effects: Flask-Migrate's autogenerate only sees tables
whose classes have been registered on the metadata.
"""

from app.models.tenant import Tenant
from app.models.transaction import CATEGORIES, Transaction
from app.models.user import Role, User

__all__ = ["Tenant", "Transaction", "User", "Role", "CATEGORIES"]
