"""Querysets compartilhados."""

from typing import TYPE_CHECKING, Any, Self

from django.db import models

if TYPE_CHECKING:
    from django.contrib.auth.base_user import AbstractBaseUser
    from django.contrib.auth.models import AnonymousUser


class OwnedQuerySet[ModelT: models.Model](models.QuerySet[ModelT, Any]):
    """Queryset de models com FK ``owner``."""

    def for_user(self, user: AbstractBaseUser | AnonymousUser) -> Self:
        """Filtra pelo dono. Sem login, não devolve nada."""
        if not user.is_authenticated:
            return self.none()
        return self.filter(owner=user)
