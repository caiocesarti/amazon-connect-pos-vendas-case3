"""Adaptador HTTP do simulador, compartilhado pela Vercel Function e pelo servidor local."""

from __future__ import annotations

import json
from typing import Any

from simulador.motor import EntradaInvalida, processar_turno

TAMANHO_MAXIMO_CORPO = 16 * 1024  # 16 KB: texto (600 chars) + estado sanitizado


def processar_requisicao_http(corpo: bytes) -> tuple[int, dict[str, Any]]:
    """Valida o corpo JSON e executa um turno, retornando `(status_http, corpo_json)`."""
    if len(corpo) > TAMANHO_MAXIMO_CORPO:
        return 413, {"erro": "Payload excede o limite permitido."}
    try:
        payload = json.loads(corpo.decode("utf-8") or "{}")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 400, {"erro": "JSON inválido."}
    if not isinstance(payload, dict):
        return 400, {"erro": "Corpo deve ser um objeto JSON."}
    try:
        return 200, processar_turno(payload.get("texto"), payload.get("estado"))
    except EntradaInvalida as exc:
        return 400, {"erro": str(exc)}
    except Exception:  # noqa: BLE001 - não vazar stack trace para o cliente
        return 500, {"erro": "Falha interna no simulador."}
