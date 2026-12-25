"""Regras dos lembretes (RF15): vencimento, situação e escrita travada."""

import calendar
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from django.db import models
from django.shortcuts import get_object_or_404
from django.utils import timezone

from accounts.models import User
from reminders.models import Reminder
from sections.services import section_write

SECTION_KEY = "reminders"

#: Vence em até 7 dias: "próximo" (RF15, CA-15.3).
UPCOMING_DAYS = 7

#: Rótulo do lembrete único, no lugar do intervalo.
ONE_TIME_LABEL = "única vez"

_UNIT_NOUNS: dict[str, tuple[str, str]] = {
    Reminder.IntervalUnit.DAYS: ("dia", "dias"),
    Reminder.IntervalUnit.WEEKS: ("semana", "semanas"),
    Reminder.IntervalUnit.MONTHS: ("mês", "meses"),
    Reminder.IntervalUnit.YEARS: ("ano", "anos"),
}


class ReminderStatus(models.TextChoices):
    """Situação de um lembrete, calculada a partir de hoje (RF15)."""

    OVERDUE = "overdue", "Vencido"
    UPCOMING = "upcoming", "Próximo"
    ON_TIME = "on_time", "Em dia"
    DONE = "done", "Feito"


@dataclass(frozen=True)
class ReminderSummary:
    """O vencimento e a situação de um lembrete, calculados."""

    next_due_on: date
    status: str
    status_label: str


@dataclass(frozen=True)
class ReminderCounts:
    """Quantos lembretes estão vencidos e quantos estão próximos."""

    overdue: int
    upcoming: int


def today() -> date:
    """O dia de hoje em ``America/Sao_Paulo``, o fuso do projeto (RF15)."""
    return timezone.localdate()


def add_months(start: date, months: int) -> date:
    """Soma meses respeitando o fim do mês: 31/01 + 1 mês = 28/02 (ou 29 em bissexto)."""
    month_index = start.month - 1 + months
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def compute_next_due(last_done_on: date, interval_value: int, interval_unit: str) -> date:
    """O próximo vencimento: última vez + intervalo (RF15, CA-15.1)."""
    if interval_unit == Reminder.IntervalUnit.DAYS:
        return last_done_on + timedelta(days=interval_value)
    if interval_unit == Reminder.IntervalUnit.WEEKS:
        return last_done_on + timedelta(weeks=interval_value)
    if interval_unit == Reminder.IntervalUnit.MONTHS:
        return add_months(last_done_on, interval_value)
    if interval_unit == Reminder.IntervalUnit.YEARS:
        return add_months(last_done_on, 12 * interval_value)
    raise ValueError(f"Unidade de intervalo desconhecida: {interval_unit!r}.")


def compute_status(next_due_on: date, reference: date | None = None) -> str:
    """Vencido antes de hoje; próximo até 7 dias; em dia depois (RF15)."""
    current = reference or today()
    if next_due_on < current:
        return ReminderStatus.OVERDUE
    if (next_due_on - current).days <= UPCOMING_DAYS:
        return ReminderStatus.UPCOMING
    return ReminderStatus.ON_TIME


def summarize(reminder: Reminder, reference: date | None = None) -> ReminderSummary:
    """Calcula o vencimento e a situação de um lembrete.

    O lembrete único vence no próprio dia e, depois de feito, fica com a situação
    ``done`` (RF15, CA-15.4).
    """
    if not reminder.repeat:
        next_due_on = reminder.last_done_on
    else:
        interval_value, interval_unit = reminder.interval_value, reminder.interval_unit
        if interval_value is None or interval_unit is None:
            raise ValueError("Lembrete que repete precisa de intervalo e unidade.")
        next_due_on = compute_next_due(reminder.last_done_on, interval_value, interval_unit)
    if reminder.done_on is not None:
        status: str = ReminderStatus.DONE
    else:
        status = compute_status(next_due_on, reference)
    return ReminderSummary(
        next_due_on=next_due_on, status=status, status_label=str(ReminderStatus(status).label)
    )


def interval_label(interval_value: int | None, interval_unit: str | None) -> str:
    """``2, months`` → ``a cada 2 meses``; sem intervalo, ``única vez``."""
    if interval_value is None or interval_unit is None:
        return ONE_TIME_LABEL
    singular, plural = _UNIT_NOUNS[interval_unit]
    return f"a cada {interval_value} {singular if interval_value == 1 else plural}"


def counts(user: User, reference: date | None = None) -> ReminderCounts:
    """Quantos vencidos e quantos próximos, numa consulta só (RF06)."""
    current = reference or today()
    overdue = upcoming = 0
    for reminder in Reminder.objects.for_user(user).only(
        "repeat", "last_done_on", "interval_value", "interval_unit", "done_on"
    ):
        status = summarize(reminder, current).status
        if status == ReminderStatus.OVERDUE:
            overdue += 1
        elif status == ReminderStatus.UPCOMING:
            upcoming += 1
    return ReminderCounts(overdue=overdue, upcoming=upcoming)


def create_reminder(user: User, data: Mapping[str, Any]) -> Reminder:
    """Cria um lembrete do usuário."""
    with section_write(user, SECTION_KEY):
        return Reminder.objects.create(**data, owner=user)


def update_reminder(user: User, pk: int, data: Mapping[str, Any]) -> Reminder:
    """Grava os campos informados, sobre o lembrete relido dentro da trava.

    Voltar a repetir apaga a marca de feito; mudar a data de um único já feito o reabre
    (RF15).
    """
    with section_write(user, SECTION_KEY):
        reminder = _own(user, pk)
        previous_due = reminder.last_done_on
        for field, value in data.items():
            setattr(reminder, field, value)
        if reminder.repeat or reminder.last_done_on != previous_due:
            reminder.done_on = None
        reminder.save()
        return reminder


def delete_reminder(user: User, pk: int) -> None:
    """Exclui o lembrete."""
    with section_write(user, SECTION_KEY):
        _own(user, pk).delete()


def mark_done(user: User, pk: int) -> Reminder:
    """Feito hoje (CA-15.2 e CA-15.4).

    Nos que repetem, a última vez vira hoje em São Paulo; no lembrete único, ele fica
    feito na data em que foi concluído (repetir não muda nada).
    """
    with section_write(user, SECTION_KEY):
        reminder = _own(user, pk)
        if reminder.repeat:
            reminder.last_done_on = today()
            reminder.save(update_fields=["last_done_on", "updated_at"])
        elif reminder.done_on is None:
            reminder.done_on = today()
            reminder.save(update_fields=["done_on", "updated_at"])
        return reminder


def _own(user: User, pk: int) -> Reminder:
    """Busca o lembrete do usuário; o de outra pessoa é como se não existisse (404)."""
    return get_object_or_404(Reminder.objects.for_user(user), pk=pk)
