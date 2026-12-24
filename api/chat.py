"""Vercel Python Function: `POST /api/chat` (modo simulaÃ§Ã£o pÃ³s-teardown da AWS).

Executa o mesmo `lambda_handler` da AWS Lambda de produÃ§Ã£o, alimentado por eventos Lex V2
gerados por `simulador/`. NÃ£o usa credenciais AWS nem acessa recursos de nuvem: o dataset
fictÃ­cio `data/pos_venda_varejo.json` substitui o DynamoDB (`USE_DYNAMODB` fixado em `false`).
"""

from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
for caminho in (RAIZ / "lambda" / "pos_venda_fulfillment", RAIZ):
    if str(caminho) not in sys.path:
        sys.path.insert(0, str(caminho))

os.environ["USE_DYNAMODB"] = "false"  # isolamento total da AWS no modo simulaÃ§Ã£o

from simulador.adaptador_http import TAMANHO_MAXIMO_CORPO, processar_requisicao_http  # noqa: E402


class handler(BaseHTTPRequestHandler):  # noqa: N801 - nome exigido pelo runtime Python da Vercel
    def _responder(self, status: int, corpo: dict[str, object]) -> None:
        dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_POST(self) -> None:  # noqa: N802
        try:
            tamanho = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            tamanho = 0
        if tamanho > TAMANHO_MAXIMO_CORPO:
            self._responder(413, {"erro": "Payload excede o limite permitido."})
            return
        corpo = self.rfile.read(tamanho) if tamanho > 0 else b"{}"
        status, resposta = processar_requisicao_http(corpo)
        self._responder(status, resposta)

    def do_GET(self) -> None:  # noqa: N802
        self._responder(200, {"status": "ok", "modo": "simulacao", "aws": "desprovisionada"})
