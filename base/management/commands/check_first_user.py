"""Confere que o SIGP01 existe e é superusuário (D-07, CA-02.7)."""

from typing import Any

from django.contrib.auth import get_user_model
from django.core.management import BaseCommand, CommandError

FIRST_CODE = "SIGP01"


class Command(BaseCommand):
    """``check_first_user``: o deploy só é concluído se passar."""

    help = "Falha se o SIGP01 não existir ou não for superusuário."

    def handle(self, *args: Any, **options: Any) -> None:
        """Busca o primeiro usuário e valida o papel."""
        user = get_user_model()._default_manager.filter(code=FIRST_CODE).first()
        if user is None:
            raise CommandError(
                f"{FIRST_CODE} não existe. Rode 'python manage.py createsuperuser' "
                "antes de qualquer outro cadastro."
            )
        if not user.is_superuser:
            raise CommandError(f"{FIRST_CODE} existe, mas não é superusuário.")
        self.stdout.write(self.style.SUCCESS(f"{FIRST_CODE} existe e é superusuário."))
