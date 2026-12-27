"""Hermes de mentira (``HERMES_SIMULATED``), sem rede. Só para testes e E2E.

Devolve sempre os mesmos cinco resultados, um deles com valor não numérico, para a
revisão ter o que corrigir. Os dados são inventados.
"""

import json
from collections.abc import Mapping, Sequence
from typing import Any

from ai.providers import errors
from ai.providers.hermes import ChatResult

SIMULATED_REPORT: dict[str, Any] = {
    "collected_on": "2026-03-10",
    "name": "Perfil lipídico e glicose",
    "lab": "Laboratório Simulado",
    "results": [
        {"marker": "Glicose em jejum", "value": "92", "unit": "mg/dL",
         "reference_min": "70", "reference_max": "99", "page": 1},
        {"marker": "Colesterol total", "value": "210,5", "unit": "mg/dL",
         "reference_min": None, "reference_max": "190", "page": 1},
        {"marker": "HDL", "value": "48", "unit": "mg/dL",
         "reference_min": "40", "reference_max": None, "page": 1},
        {"marker": "Plaquetas", "value": "250.000", "unit": "/mm³",
         "reference_min": "150.000", "reference_max": "450.000", "page": 1},
        {"marker": "TSH", "value": "inferior a 0,01", "unit": "mUI/L",
         "reference_min": "0,4", "reference_max": "4,3", "page": 1},
    ],
}  # fmt: skip

_FAILURES: dict[str, type[errors.AIError]] = {
    "error": errors.ProviderFailed,
    "timeout": errors.ProviderTimeout,
    "unavailable": errors.ProviderUnavailable,
    "rejected": errors.ProviderRejected,
}


class SimulatedHermes:
    """A mesma interface do ``HermesClient``; ``calls`` guarda o que foi pedido."""

    def __init__(
        self,
        *,
        mode: str = "ok",
        content: str | None = None,
        toolsets: Sequence[str] = (),
        skills: Sequence[str] = ("hermes-agent",),
    ) -> None:
        """``mode`` escolhe uma falha; ``content`` troca a resposta."""
        self.mode = mode
        self.content = json.dumps(SIMULATED_REPORT) if content is None else content
        self._toolsets = list(toolsets)
        self._skills = list(skills)
        self.calls: list[dict[str, Any]] = []

    def chat(
        self,
        messages: Sequence[Mapping[str, Any]],
        model: str,
        timeout: float,
        *,
        reasoning_effort: str | None = None,
    ) -> ChatResult:
        """Responde sem sair da máquina."""
        self.calls.append(
            {
                "messages": list(messages),
                "model": model,
                "timeout": timeout,
                "reasoning_effort": reasoning_effort,
            }
        )
        if failure := _FAILURES.get(self.mode):
            raise failure
        return ChatResult(self.content, 1200, 300)

    def enabled_toolsets(self) -> list[str]:
        """Nenhum, a menos que o teste peça."""
        return list(self._toolsets)

    def skills(self) -> list[str]:
        """Devolve a skill que todo perfil do Hermes lista."""
        return list(self._skills)
