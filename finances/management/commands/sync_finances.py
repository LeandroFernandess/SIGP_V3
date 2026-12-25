"""Sincroniza o dono das Finanças; para o cron diário do host (RF24.4)."""

from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from finances import sync
from finances.exceptions import FinancesNotConfigured, SyncFailed, SyncInProgress
from finances.providers.errors import ProviderError
from sections.services import SectionInactive


class Command(BaseCommand):
    """``manage.py sync_finances``: sem carência de botão e sem valores na saída."""

    help = "Atualiza o espelho das Finanças do dono (FINANCES_OWNER_CODE)."

    def handle(self, *args: Any, **options: Any) -> None:
        """Sai com código diferente de zero em qualquer falha, sem apagar o espelho."""
        code = settings.FINANCES_OWNER_CODE
        owner = User.objects.filter(code__iexact=code, is_superuser=True).first()
        if owner is None:
            raise CommandError(f"O dono das Finanças ({code}) não existe ou não é superusuário.")
        try:
            state = sync.sync_finances(owner)
        except FinancesNotConfigured:
            raise CommandError("Faltam as credenciais do Pluggy Passport.") from None
        except SyncInProgress:
            raise CommandError("Já há uma sincronização em andamento.") from None
        except SectionInactive:
            raise CommandError("A seção Finanças está desativada para o dono.") from None
        except ProviderError as error:
            raise CommandError(f"{error.code}: {error.message}") from None
        except SyncFailed as error:
            raise CommandError(f"internal_error: {error}") from None
        self.stdout.write(
            f"Finanças sincronizadas: status={state.status} accounts={state.accounts_count} "
            f"bills={state.bills_count} transactions={state.transactions_count} "
            f"investments={state.investments_count} loans={state.loans_count}"
        )
