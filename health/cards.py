"""Cartão de Exames no Início (RF06 e RF10.11)."""

from accounts.models import User
from dashboard.cards import CardContent
from health import services


def health_card(user: User) -> CardContent:
    """Quantos resultados do último exame estão fora da faixa."""
    outside = services.latest_exam_out_of_range(user)
    if outside is None:
        return CardContent(count=0, summary="Nenhum exame")
    plural = "s" if outside != 1 else ""
    return CardContent(
        count=outside, summary=f"{outside} resultado{plural} fora da faixa no último exame"
    )
