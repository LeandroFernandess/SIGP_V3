"""Catálogo de modelos sem o admin, que é da Sprint 11F.

``add``, ``list``, ``set-default`` e ``remove``.
"""

from argparse import ArgumentParser
from typing import Any

from django.core.exceptions import ValidationError
from django.core.management import BaseCommand, CommandError
from django.db import transaction

from ai.models import AIModelOption


class Command(BaseCommand):
    """Edita o catálogo de modelos de IA."""

    help = "Cadastra, lista, define o padrão e remove modelos de IA."

    def add_arguments(self, parser: ArgumentParser) -> None:
        actions = parser.add_subparsers(dest="action", required=True)
        add = actions.add_parser("add", help="cadastra um modelo do OpenCode")
        add.add_argument("key", help="id do modelo no OpenCode")
        add.add_argument("--label", default="", help="nome para a tela (padrão: o id)")
        add.add_argument("--plan", choices=AIModelOption.Plan.values, default="go")
        add.add_argument("--alias", default="", help="apelido no Hermes (padrão: o id)")
        add.add_argument("--pdf", action="store_true", help="serve para laudos em PDF")
        add.add_argument("--image", action="store_true", help="lê imagens")
        add.add_argument(
            "--zero-retention",
            action="store_true",
            help="o provedor não retém os dados (obrigatório para ler laudos)",
        )
        add.add_argument(
            "--for-users",
            action="store_true",
            help="libera para todos os usuários (um só ativo, do plano Go; D-43)",
        )
        add.add_argument("--retention-note", default="")
        add.add_argument("--default", action="store_true", help="passa a ser o padrão")
        actions.add_parser("list", help="mostra o catálogo")
        for name in ("set-default", "remove"):
            actions.add_parser(name).add_argument("key")

    def handle(self, *args: Any, **options: Any) -> None:
        action = options["action"]
        if action == "add":
            self._add(options)
        elif action == "list":
            self._list()
        elif action == "set-default":
            self._set_default(self._find(options["key"]))
        else:
            self._find(options["key"]).delete()
            self.stdout.write(f"Removido: {options['key']}")

    def _find(self, key: str) -> AIModelOption:
        option = AIModelOption.objects.filter(key=key).first()
        if option is None:
            raise CommandError(f"Modelo não cadastrado: {key}")
        return option

    @transaction.atomic
    def _add(self, options: dict[str, Any]) -> None:
        option = AIModelOption(
            key=options["key"],
            label=options["label"] or options["key"],
            plan=options["plan"],
            hermes_alias=options["alias"],
            accepts_pdf=options["pdf"],
            accepts_image=options["image"],
            zero_retention=options["zero_retention"],
            retention_note=options["retention_note"],
            available_to_users=options["for_users"],
        )
        try:
            option.full_clean()
        except ValidationError as error:
            raise CommandError(" ".join(error.messages)) from error
        option.save()
        if options["default"]:
            self._set_default(option)
        self.stdout.write(f"Cadastrado: {option.key}")

    @transaction.atomic
    def _set_default(self, option: AIModelOption) -> None:
        if option.available_to_users and not option.active:
            other = (
                AIModelOption.objects.filter(available_to_users=True, active=True)
                .exclude(pk=option.pk)
                .first()
            )
            if other is not None:
                raise CommandError(
                    f"Já existe um modelo liberado para todos ativo: {other.key}. "
                    "Desative-o antes de reativar este."
                )
        AIModelOption.objects.filter(is_default=True).update(is_default=False)
        option.is_default = True
        option.active = True
        option.save(update_fields=["is_default", "active", "updated_at"])
        self.stdout.write(f"Padrão: {option.key}")

    def _list(self) -> None:
        options = list(AIModelOption.objects.all())
        if not options:
            self.stdout.write("Nenhum modelo cadastrado.")
        for option in options:
            flags = [
                name
                for name, on in (
                    ("padrão", option.is_default),
                    ("inativo", not option.active),
                    ("pdf", option.accepts_pdf),
                    ("imagem", option.accepts_image),
                    ("retenção zero", option.zero_retention),
                    ("para todos", option.available_to_users),
                )
                if on
            ]
            self.stdout.write(
                f"{option.key}  [{option.plan}]  apelido={option.alias}  "
                f"{', '.join(flags) or '-'}  — {option.label}"
            )
