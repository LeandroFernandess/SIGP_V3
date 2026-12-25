"""O que a desativação de Documentos apaga (D-09): os registros e os arquivos."""

from django.db.models import Count, Sum

from accounts.models import User
from documents.models import Document
from sections.purge import Impact, PurgeResult, StoredFile
from sections.services import human_size


class DocumentData:
    """Contrato de ``sections.purge``: registros e arquivos."""

    def impact(self, user: User) -> Impact:
        """Quantos documentos o usuário tem e quanto ocupam. Sem nomes nem conteúdo."""
        totals = Document.objects.for_user(user).aggregate(
            count=Count("id"), size=Sum("size_bytes")
        )
        count, size = totals["count"], totals["size"] or 0
        if not count:
            return Impact()
        plural = "s" if count != 1 else ""
        return Impact(
            records=count,
            files=count,
            size_bytes=size,
            details=(
                f"{count} documento{plural}",
                f"{count} arquivo{plural}, {human_size(size)}",
            ),
        )

    def purge(self, user: User) -> PurgeResult:
        """Apaga os documentos; o serviço de seções apaga os arquivos depois do commit."""
        documents = Document.objects.for_user(user)
        files = tuple(
            StoredFile(document.file.storage, document.file.name)
            for document in documents.only("file")
        )
        rows, _ = documents.delete()
        return PurgeResult(rows=rows, files=files)
