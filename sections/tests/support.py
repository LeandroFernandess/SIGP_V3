"""Uma seção de mentira: tabela de teste, arquivos num diretório temporário e o handler.

As apps de domínio só chegam depois da Sprint 4; o contrato de purga é testado com isto.
"""

import shutil
import tempfile
from typing import Any

from django.apps import apps
from django.core.files.base import ContentFile
from django.db import connection, models
from django.test import TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from base.models import OwnedModel
from base.tests.utils import make_user
from sections.purge import Impact, PurgeResult, StoredFile, override_section_data
from sections.registry import SECTIONS


class FakeSectionData:
    """Registros e arquivos de uma seção, como uma app de domínio faria."""

    def __init__(self, key: str, model: Any) -> None:
        self.key = key
        self.model = model
        #: Levanta depois de apagar, para provar o rollback.
        self.fail_after_delete = False

    def _rows(self, user: User) -> Any:
        return self.model.objects.for_user(user).filter(section=self.key)

    def impact(self, user: User) -> Impact:
        rows = self._rows(user)
        files = [row.file for row in rows if row.file]
        return Impact(
            records=rows.count(),
            files=len(files),
            size_bytes=sum(file.size for file in files),
            details=(f"{rows.count()} itens de {self.key}",) if rows else (),
        )

    def purge(self, user: User) -> PurgeResult:
        rows = self._rows(user)
        files = tuple(StoredFile(row.file.storage, row.file.name) for row in rows if row.file)
        deleted, _ = rows.delete()
        if self.fail_after_delete:
            raise RuntimeError("falha no meio da purga")
        return PurgeResult(rows=deleted, files=files)


class SectionDataTestCase(TransactionTestCase):
    """Commits de verdade, para o ``on_commit`` e o rollback valerem como em produção."""

    record_model: Any

    @classmethod
    def setUpClass(cls) -> None:
        class SectionRecord(OwnedModel):
            section = models.CharField(max_length=32)
            title = models.CharField(max_length=50)
            file = models.FileField(upload_to="teste-secoes", blank=True)

            class Meta(OwnedModel.Meta):
                app_label = "sections"

        cls.record_model = SectionRecord
        with connection.schema_editor() as editor:
            editor.create_model(SectionRecord)
        super().setUpClass()

    @classmethod
    def tearDownClass(cls) -> None:
        super().tearDownClass()
        with connection.schema_editor() as editor:
            editor.delete_model(cls.record_model)
        del apps.all_models["sections"]["sectionrecord"]
        apps.clear_cache()

    def setUp(self) -> None:
        media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media, ignore_errors=True)
        self.enterContext(override_settings(MEDIA_ROOT=media))
        # Só os handlers do teste: os de apps de verdade ficam fora do caminho.
        self.handlers: dict[str, FakeSectionData] = {}
        for section in SECTIONS:
            self.enterContext(override_section_data(section.key, None))
        self.alice = self.make_onboarded("alice@example.com")
        self.bob = self.make_onboarded("bob@example.com")
        self.api = APIClient()
        self.api.force_authenticate(self.alice)

    def make_onboarded(self, email: str) -> User:
        return make_user(email, onboarding_completed_at=timezone.now())

    def handle(self, key: str) -> FakeSectionData:
        """Registra o handler de teste da seção até o fim do teste."""
        handler = FakeSectionData(key, self.record_model)
        self.enterContext(override_section_data(key, handler))
        self.handlers[key] = handler
        return handler

    def add(
        self, user: User, key: str, count: int = 1, *, content: bytes | None = None
    ) -> list[Any]:
        rows = []
        for index in range(count):
            row = self.record_model(owner=user, section=key, title=f"segredo {index}")
            if content is not None:
                row.file.save(f"{key}-{user.pk}-{index}.txt", ContentFile(content), save=False)
            row.save()
            rows.append(row)
        return rows

    def count(self, user: User, key: str) -> int:
        return self.record_model.objects.for_user(user).filter(section=key).count()
