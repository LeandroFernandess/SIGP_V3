"""Validadores compartilhados pelas apps de domínio."""

from django.core.validators import URLValidator

#: Endereços que a tela transforma em link: só ``http`` e ``https``. Sem isto, um
#: ``javascript:`` gravado seria executado no clique (CA-12.1).
http_url_validator = URLValidator(
    schemes=["http", "https"],
    message="Informe um endereço completo, começando com http:// ou https://.",
)
