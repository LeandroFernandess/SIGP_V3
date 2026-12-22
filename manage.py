#!/usr/bin/env python
"""Utilitário de linha de comando do Django."""

import os
import sys


def main() -> None:
    """Executa o comando administrativo pedido."""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Django não encontrado. Ative o ambiente virtual (.venv) antes de continuar."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
