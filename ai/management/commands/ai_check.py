"""``ai_check <código>``: destino, ferramentas e skills do Hermes de uma pessoa (CA-16.17).

Só consulta ``/v1/toolsets`` e ``/v1/skills``; o modelo não é chamado. Sai com erro se
houver ferramenta habilitada ou se o Hermes não responder.
"""

from argparse import ArgumentParser
from typing import Any

from django.conf import settings
from django.core.management import BaseCommand, CommandError

from accounts.models import User
from ai import services
from ai.providers import client_for, destination_for
from ai.providers.errors import AIError


class Command(BaseCommand):
    """Confere o Hermes de um usuário."""

    help = "Mostra o destino de IA de um usuário e confere que ele não tem ferramentas."

    def add_arguments(self, parser: ArgumentParser) -> None:
        parser.add_argument("code", help="código SIGP do usuário")

    def handle(self, *args: Any, **options: Any) -> None:
        user = User.objects.filter(code__iexact=options["code"]).first()
        if user is None:
            raise CommandError("Usuário não encontrado.")
        try:
            if settings.HERMES_SIMULATED:
                self.stdout.write("Destino: Hermes simulado")
            # O endereço leva o nome do perfil; a chave não é mostrada.
            self.stdout.write(f"Endereço: {destination_for(user).base_url}")
            check = services.check_profile(user, client_for(user))
        except AIError as error:
            raise CommandError(f"{error.message} ({error.code})") from error
        self.stdout.write(f"Ferramentas habilitadas: {', '.join(check.toolsets) or 'nenhuma'}")
        self.stdout.write(f"Skills: {', '.join(check.skills) or 'nenhuma'}")
        if check.forbidden:
            raise CommandError("; ".join(check.problems))
        for problem in check.problems:
            self.stdout.write(self.style.WARNING(problem))
        if not check.problems:
            self.stdout.write(self.style.SUCCESS("Nenhum problema encontrado."))
