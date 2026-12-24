#!/usr/bin/env python3
"""Servidor local de desenvolvimento e laboratório (Portal Web + Simulador Lex V2 + Lambda real).

Endpoints:
    GET  /                 -> Portal web estático (landing/)
    POST /api/chat         -> Mesmo contrato da Vercel Function (texto livre + estado da conversa)
    POST /api/lex          -> Payload Lex V2 bruto enviado direto ao lambda_handler

Uso:
    python scripts/servir_local.py --porta 8080
"""

from __future__ import annotations

import argparse
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parent.parent
PASTA_LANDING = RAIZ / "landing"
for _caminho in (RAIZ / "lambda" / "pos_venda_fulfillment", RAIZ):
    sys.path.insert(0, str(_caminho))

from handler import lambda_handler  # noqa: E402

from simulador.adaptador_http import TAMANHO_MAXIMO_CORPO, processar_requisicao_http  # noqa: E402


class LabRequestHandler(SimpleHTTPRequestHandler):
    def _responder_json(self, status: int, corpo: dict[str, Any]) -> None:
        dados = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def do_POST(self) -> None:  # noqa: N802
        tamanho = int(self.headers.get("Content-Length", "0") or 0)
        if tamanho > TAMANHO_MAXIMO_CORPO:
            self._responder_json(413, {"erro": "Payload excede o limite permitido."})
            return
        corpo = self.rfile.read(tamanho) if tamanho > 0 else b"{}"

        if self.path == "/api/chat":
            status, resposta = processar_requisicao_http(corpo)
            self._responder_json(status, resposta)
            return

        if self.path == "/api/lex":
            try:
                payload: dict[str, Any] = json.loads(corpo.decode("utf-8"))
                self._responder_json(200, lambda_handler(payload, None))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._responder_json(400, {"erro": "JSON inválido."})
            return

        self.send_error(404, "Endpoint nao encontrado")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Servidor local do Portal Pós-Venda EletroLar.")
    parser.add_argument("--porta", type=int, default=8080, help="Porta HTTP (default: 8080).")
    args = parser.parse_args(argv)

    handler_cls = partial(LabRequestHandler, directory=str(PASTA_LANDING))
    servidor = ThreadingHTTPServer(("127.0.0.1", args.porta), handler_cls)
    print(f"[LAB LOCAL] Portal EletroLar disponível em http://localhost:{args.porta}")
    print("[LAB LOCAL] Simulador: POST /api/chat | Lex V2 bruto: POST /api/lex")
    print("[LAB LOCAL] Pressione Ctrl+C para encerrar.")
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\n[LAB LOCAL] Servidor encerrado.")
    finally:
        servidor.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
