"""``createsuperuser`` do SIGP: pede e-mail, nome e senha; o código vem da sequence."""

import getpass
import os
from argparse import ArgumentParser
from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.management import BaseCommand, CommandError
from django.core.validators import validate_email
from django.db import DEFAULT_DB_ALIAS

from accounts.models import User


class Command(BaseCommand):
    """Substitui o comando do Django, que exigiria digitar o código (RF02.7)."""

    help = "Cria o superusuário. O primeiro de um banco novo recebe o SIGP01 (D-07)."
    requires_migrations_checks = True

    def add_arguments(self, parser: ArgumentParser) -> None:
        """Mesmas opções do comando do Django, sem ``--code``."""
        parser.add_argument("--email", help="ou DJANGO_SUPERUSER_EMAIL")
        parser.add_argument("--full-name", help="ou DJANGO_SUPERUSER_FULL_NAME")
        parser.add_argument(
            "--noinput",
            "--no-input",
            action="store_false",
            dest="interactive",
            help="não perguntar nada; a senha vem de DJANGO_SUPERUSER_PASSWORD",
        )
        parser.add_argument("--database", default=DEFAULT_DB_ALIAS)

    def handle(self, *args: Any, **options: Any) -> None:
        """Coleta os dados e cria o superusuário pelo manager."""
        email = options["email"] or os.environ.get("DJANGO_SUPERUSER_EMAIL", "")
        full_name = options["full_name"] or os.environ.get("DJANGO_SUPERUSER_FULL_NAME", "")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")

        if options["interactive"]:
            try:
                email = email or self._ask_email()
                full_name = full_name or self._ask_full_name()
                password = self._ask_password(email, full_name)
            except (KeyboardInterrupt, EOFError) as error:
                raise CommandError("Operação cancelada.") from error
        elif not (email and full_name):
            raise CommandError("Com --noinput, informe --email e --full-name.")
        elif password == "":
            # Variável definida e vazia é quase sempre um segredo que não chegou.
            raise CommandError(
                "DJANGO_SUPERUSER_PASSWORD está vazia. Informe uma senha ou remova a "
                "variável para criar a conta sem senha."
            )

        try:
            user = User.objects.db_manager(options["database"]).create_superuser(
                email=email, password=password, full_name=full_name
            )
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        self.stdout.write(self.style.SUCCESS(f"Superusuário criado com o código {user.code}."))

    def _ask_email(self) -> str:
        while True:
            email = input("E-mail: ").strip()
            try:
                validate_email(email)
            except ValidationError as error:
                self.stderr.write(" ".join(error.messages))
            else:
                return email

    def _ask_full_name(self) -> str:
        while True:
            if full_name := input("Nome completo: ").strip():
                return full_name
            self.stderr.write("O nome é obrigatório.")

    def _ask_password(self, email: str, full_name: str) -> str:
        while True:
            password = getpass.getpass("Senha: ")
            if password != getpass.getpass("Confirme a senha: "):
                self.stderr.write("As senhas não conferem.")
                continue
            try:
                validate_password(password, User(email=email, full_name=full_name))
            except ValidationError as error:
                self.stderr.write(" ".join(error.messages))
                continue
            return password
