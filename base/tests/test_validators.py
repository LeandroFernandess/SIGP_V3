"""Endereços aceitos nos campos de link: só http e https (RF12, RF14 e CA-12.1)."""

from django.core.exceptions import ValidationError
from django.test import SimpleTestCase

from base.validators import http_url_validator

REFUSED = (
    "javascript:alert(1)",
    "JAVASCRIPT:alert(1)",
    "javascript://example.com/%0aalert(1)",
    "data:text/html,<script>alert(1)</script>",
    "ftp://example.com/arquivo",
    "file:///etc/passwd",
    "mailto:ana@example.com",
    "example.com",
    "//example.com",
    "http://",
    "https://com espaço.com",
)


class HttpUrlValidatorTests(SimpleTestCase):
    def test_accepts_http_and_https(self) -> None:
        for url in (
            "http://example.com",
            "https://example.com/a?b=1#c",
            "HTTPS://Example.com",
            "http://localhost:8000/painel",
            "https://pt.wikipedia.org/wiki/Ação",
        ):
            with self.subTest(url=url):
                http_url_validator(url)

    def test_refuses_every_other_scheme_and_what_has_none(self) -> None:
        for url in REFUSED:
            with self.subTest(url=url), self.assertRaises(ValidationError) as raised:
                http_url_validator(url)
            self.assertEqual(
                raised.exception.messages,
                ["Informe um endereço completo, começando com http:// ou https://."],
            )
