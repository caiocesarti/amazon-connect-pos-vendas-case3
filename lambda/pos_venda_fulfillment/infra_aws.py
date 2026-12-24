"""Camada fina de infraestrutura: clientes AWS reutilizáveis e logging estruturado.

Decisões:
- O recurso DynamoDB é criado **uma única vez por ambiente de execução** (escopo de módulo via
  `lru_cache`), aproveitando o reuso de containers "warm" da AWS Lambda e evitando o custo de
  handshake TLS a cada invocação.
- `boto3` é importado de forma tardia: o modo simulação (Vercel / laboratório local / testes)
  roda sem dependências externas e sem credenciais AWS.
- Logs são emitidos em **JSON de linha única**, descobertos automaticamente pelo CloudWatch Logs
  Insights. Nenhum dado pessoal (transcrição, NF, série, CEP) é registrado — apenas metadados
  operacionais (intenção, jornada, transbordo, latência).
"""

from __future__ import annotations

import json
import logging
import os
from functools import lru_cache
from typing import Any

NOME_TABELA_PADRAO = "PV-AssistenciasGarantia"
REGIAO_PADRAO = "us-west-2"

_logger = logging.getLogger("pv.fulfillment")
if not _logger.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(message)s"))
    _logger.addHandler(_handler)
    _logger.propagate = False
_logger.setLevel(os.environ.get("LOG_LEVEL", "INFO").upper())


def dynamodb_habilitado() -> bool:
    """Retorna True quando a função deve consultar o DynamoDB real (`USE_DYNAMODB=true`)."""
    return os.environ.get("USE_DYNAMODB", "false").strip().lower() == "true"


@lru_cache(maxsize=1)
def obter_tabela_dynamodb() -> Any:
    """Recurso `Table` do DynamoDB reutilizado entre invocações do mesmo container."""
    import boto3  # import tardio: modo simulação não depende do SDK

    nome_tabela = os.environ.get("DYNAMODB_TABLE", NOME_TABELA_PADRAO)
    regiao = os.environ.get("AWS_REGION", REGIAO_PADRAO)
    return boto3.resource("dynamodb", region_name=regiao).Table(nome_tabela)


def resolver_tabela(tabela_dynamodb: Any | None) -> Any | None:
    """Prioriza a tabela injetada (testes); senão usa a tabela real apenas se habilitada."""
    if tabela_dynamodb is not None:
        return tabela_dynamodb
    if dynamodb_habilitado():
        return obter_tabela_dynamodb()
    return None


def log_evento(evento: str, nivel: int = logging.INFO, **campos: Any) -> None:
    """Emite um log estruturado em JSON (uma linha) sem dados pessoais."""
    registro = {"evento": evento, "servico": "PV-PosVendaFulfillment", **campos}
    _logger.log(nivel, json.dumps(registro, ensure_ascii=False, default=str))
