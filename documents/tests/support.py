"""Base dos testes de Documentos: pessoa com a seção ativa, cliente e mídia descartável."""

from typing import Any

from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from base.tests import samples
from base.tests.utils import make_user, stored_files, use_temporary_media
from documents import services
from documents.models import Document
from sections import services as sections

URL = "/api/v1/documents/"
PDF = samples.valid_samples()["pdf"]


def detail(document: Document) -> str:
    """``/api/v1/documents/<id>/``."""
    return f"{URL}{document.pk}/"


def download(document: Document) -> str:
    """``/api/v1/documents/<id>/download/``."""
    return f"{detail(document)}download/"


def make_person(email: str) -> User:
    user = make_user(email, onboarding_completed_at=timezone.now())
    sections.set_enabled_sections(user, ["documents"])
    return user


class DocumentApiTestCase(TestCase):
    def setUp(self) -> None:
        self.media = use_temporary_media(self)
        self.user = make_person("ana@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def create(
        self,
        name: str = "Documento",
        *,
        owner: User | None = None,
        filename: str = "arquivo.pdf",
        content: bytes = PDF,
        **fields: Any,
    ) -> Document:
        """Um documento de verdade, pelo mesmo service da API."""
        data = {"name": name, "file": samples.upload(filename, content), **fields}
        return services.create_document(owner or self.user, data)

    def send(self, filename: str = "contrato.pdf", content: bytes = PDF, **fields: Any) -> Any:
        """``POST`` multipart, como o formulário."""
        fields.setdefault("name", "Contrato")
        data = {**fields, "file": samples.upload(filename, content, content_type="text/html")}
        return self.api.post(URL, data, format="multipart")

    def files(self) -> list[str]:
        """O que há no disco, em caminhos relativos à mídia."""
        return stored_files(self.media)

    def bytes_of(self, document: Document) -> bytes:
        with document.file.storage.open(document.file.name, "rb") as handle:
            return handle.read()
