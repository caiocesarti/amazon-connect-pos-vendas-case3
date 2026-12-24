"""Motor de turnos do modo simulação: NLU simulado -> evento Lex V2 -> Lambda real -> Contact Flow.

Contrato HTTP (usado por `api/simulador.py` na Vercel e por `scripts/servir_local.py`):

    POST {"texto": "...", "estado": {...}}  ->  {"mensagens": [...], "estado": {...},
                                                 "atributos": {...}, "transbordo": bool,
                                                 "fila": str | None, "debug": {...}}

O estado da conversa trafega no cliente (stateless no servidor), é **sanitizado** a cada turno
e nunca é persistido. Nenhuma credencial ou recurso AWS é necessário.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from guardrails import TAMANHO_MAXIMO_ENTRADA
from handler import lambda_handler

from simulador.nlu import (
    INTENCOES_SUPORTADAS,
    SLOTS_CONHECIDOS,
    SLOTS_OBRIGATORIOS,
    classificar_intencao,
    extrair_slots,
)

FILA_N1 = "PV-Fila-Suporte-PosVenda-N1"
MAX_ATRIBUTOS = 40
MAX_VALOR_ATRIBUTO = 400
MAX_VALOR_SLOT = 200

# Texto do bloco "Send message" do Contact Flow PV-Transbordo-N1 (connect-flows/PV-Transbordo-N1.json)
MSG_TRANSBORDO_FLOW = (
    "Aguarde um instante enquanto conectamos você a um especialista da EletroLar. Todas as "
    "informações e o histórico desta conversa já foram encaminhados ao atendente."
)


class EntradaInvalida(ValueError):
    """Requisição rejeitada por validação (mapeada para HTTP 400)."""


@dataclass
class ContextoLambdaSimulado:
    """Subconjunto do objeto `context` da AWS Lambda utilizado pelo handler."""

    aws_request_id: str = field(default_factory=lambda: f"sim-{uuid.uuid4()}")
    function_name: str = "PV-PosVendaFulfillment"


def _sanitizar_estado(estado: Any) -> dict[str, Any]:
    """Aceita apenas chaves/valores esperados do estado mantido pelo navegador."""
    if not isinstance(estado, dict):
        estado = {}

    intent = estado.get("intent")
    intent = intent if isinstance(intent, str) and intent in INTENCOES_SUPORTADAS else None

    slots_brutos = estado.get("slots") if isinstance(estado.get("slots"), dict) else {}
    slots = {
        k: str(v)[:MAX_VALOR_SLOT]
        for k, v in slots_brutos.items()
        if k in SLOTS_CONHECIDOS and isinstance(v, str | int) and str(v).strip()
    }

    pendente = estado.get("slot_pendente")
    pendente = pendente if isinstance(pendente, str) and pendente in SLOTS_CONHECIDOS else None

    attrs_brutos = estado.get("atributos") if isinstance(estado.get("atributos"), dict) else {}
    atributos: dict[str, str] = {}
    for k, v in attrs_brutos.items():
        if len(atributos) >= MAX_ATRIBUTOS:
            break
        if isinstance(k, str) and k.startswith("pv_") and len(k) <= 40 and isinstance(v, str | int):
            atributos[k] = str(v)[:MAX_VALOR_ATRIBUTO]

    return {
        "intent": intent if pendente else None,
        "slots": slots if pendente else {},
        "slot_pendente": pendente if intent else None,
        "atributos": atributos,
    }


def _slot_lex(valor: str) -> dict[str, Any]:
    return {
        "shape": "Scalar",
        "value": {"originalValue": valor, "interpretedValue": valor, "resolvedValues": [valor]},
    }


def _valor_slot(slot: Any) -> str | None:
    if isinstance(slot, dict) and isinstance(slot.get("value"), dict):
        valor = slot["value"].get("interpretedValue") or slot["value"].get("originalValue")
        return str(valor) if valor else None
    return None


def montar_evento_lex(
    texto: str, intent: str, slots: dict[str, str], atributos: dict[str, str]
) -> dict[str, Any]:
    """Monta o evento no formato que o Amazon Lex V2 envia ao code hook da Lambda."""
    obrigatorios = SLOTS_OBRIGATORIOS.get(intent, ())
    completo = all(slots.get(s) for s in obrigatorios)
    return {
        "messageVersion": "1.0",
        "invocationSource": "FulfillmentCodeHook" if completo else "DialogCodeHook",
        "inputMode": "Text",
        "responseContentType": "text/plain; charset=utf-8",
        "sessionId": "simulador",
        "inputTranscript": texto,
        "bot": {"name": "PV-EletroLar-Bot", "localeId": "pt_BR", "aliasName": "simulador"},
        "sessionState": {
            "sessionAttributes": {**atributos, "pv_canal": "CHAT", "pv_origem": "simulador"},
            "intent": {
                "name": intent,
                "slots": {nome: _slot_lex(valor) for nome, valor in slots.items()},
                "state": "InProgress",
                "confirmationState": "None",
            },
        },
    }


def processar_turno(texto: Any, estado: Any = None) -> dict[str, Any]:
    """Executa um turno completo da conversa no modo simulação."""
    if not isinstance(texto, str) or not texto.strip():
        raise EntradaInvalida("Campo 'texto' é obrigatório.")
    texto = texto.strip()[:TAMANHO_MAXIMO_ENTRADA]
    est = _sanitizar_estado(estado)

    intent_detectada = classificar_intencao(texto)
    if est["slot_pendente"] and intent_detectada != "FalarComAtendente":
        # Turno de resposta a um ElicitSlot: o texto preenche o slot solicitado pelo bot.
        intent = est["intent"]
        slots = {**est["slots"], **extrair_slots(intent, texto), est["slot_pendente"]: texto}
    else:
        intent = intent_detectada
        slots = extrair_slots(intent, texto)

    evento = montar_evento_lex(texto, intent, slots, est["atributos"])
    inicio = time.perf_counter()
    resposta = lambda_handler(evento, ContextoLambdaSimulado())
    latencia_ms = round((time.perf_counter() - inicio) * 1000, 2)

    sessao = resposta["sessionState"]
    acao = sessao["dialogAction"]
    atributos = dict(sessao.get("sessionAttributes", {}))
    mensagens = [{"autor": "bot", "texto": m["content"]} for m in resposta.get("messages", [])]

    transbordo = acao["type"] == "Close" and atributos.get("pv_transbordo") == "TRUE"
    if transbordo:
        # Emula o Contact Flow PV-Entrada-Principal -> PV-Transbordo-N1 (Transfer to queue)
        atributos["pv_fila_destino"] = FILA_N1
        mensagens.append({"autor": "sistema", "texto": MSG_TRANSBORDO_FLOW})

    if acao["type"] == "ElicitSlot":
        slots_resp = sessao.get("intent", {}).get("slots", {}) or {}
        novo_estado = {
            "intent": intent,
            "slots": {k: v for k, v in ((k, _valor_slot(s)) for k, s in slots_resp.items()) if v},
            "slot_pendente": acao.get("slotToElicit"),
            "atributos": atributos,
        }
    else:
        novo_estado = {"intent": None, "slots": {}, "slot_pendente": None, "atributos": atributos}

    return {
        "mensagens": mensagens,
        "estado": novo_estado,
        "atributos": atributos,
        "transbordo": transbordo,
        "fila": FILA_N1 if transbordo else None,
        "debug": {
            "modo": "simulacao",
            "intent_nlu": intent,
            "latencia_lambda_ms": latencia_ms,
            "lex_event": evento,
            "lex_response": resposta,
        },
    }
