from dataclasses import dataclass
from typing import Type
from django.db import models

from apps.accounts.models import User
from apps.catalog.models import Brand, Category, Supplier


@dataclass(frozen=True)
class RegistryEntry:
    key: str
    label_fa: str
    model: Type[models.Model]
    list_fields: tuple[str, ...]
    writable_fields: tuple[str, ...]
    allowed_roles: tuple[str, ...]


ADMIN_REGISTRY: dict[str, RegistryEntry] = {
    "categories": RegistryEntry(
        key="categories",
        label_fa="دسته‌بندی‌ها",
        model=Category,
        list_fields=("id", "name", "slug", "display_order"),
        writable_fields=("name", "slug", "display_order"),
        allowed_roles=(User.Role.SUPERUSER, User.Role.STORE_MANAGER, User.Role.CONTENT_MANAGER),
    ),
    "brands": RegistryEntry(
        key="brands",
        label_fa="برندها",
        model=Brand,
        list_fields=("id", "name", "slug"),
        writable_fields=("name", "slug"),
        allowed_roles=(User.Role.SUPERUSER, User.Role.STORE_MANAGER, User.Role.CONTENT_MANAGER),
    ),
    "suppliers": RegistryEntry(
        key="suppliers",
        label_fa="تأمین‌کنندگان",
        model=Supplier,
        list_fields=("id", "name", "code", "source_type", "is_active", "reliability_score"),
        writable_fields=("name", "code", "source_type", "is_active"),
        allowed_roles=(User.Role.SUPERUSER, User.Role.STORE_MANAGER),
    ),
}
