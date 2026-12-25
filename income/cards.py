"""Cartão da Renda mensal no Início (RF06)."""

from decimal import Decimal

from accounts.models import User
from dashboard.cards import CardContent
from income import services


def format_brl(value: Decimal) -> str:
    """``Decimal("4250.50")`` → ``R$ 4.250,50`` (pt-BR)."""
    text = f"{value:,.2f}"
    return f"R$ {text.translate(str.maketrans('.,', ',.'))}"


def income_card(user: User) -> CardContent:
    """O salário mensal; sem valor, a linha diz que falta cadastrar."""
    salary = services.get_salary(user)
    if salary is None:
        return CardContent(count=None, summary="Sem salário cadastrado")
    return CardContent(count=None, summary=f"salário mensal {format_brl(salary.amount)}")
