"""Testes de integração DynamoDB (via Stubber/mocks), observabilidade JSON, fail-safe e pacote ZIP."""

from __future__ import annotations

import json
import logging
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import assistencia
import garantia_troca
import handler
import infra_aws
import pytest
from botocore.exceptions import ClientError

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import empacotar_lambda  # noqa: E402
import injetar_widget  # noqa: E402
import validar_flows  # noqa: E402
import validar_iac  # noqa: E402
import verificar_segredos  # noqa: E402


def _evento_simples(intent: str, slots: dict[str, str] | None = None, transcript: str = "") -> dict[str, Any]:
    return {
        "invocationSource": "FulfillmentCodeHook",
        "inputTranscript": transcript,
        "sessionState": {
            "sessionAttributes": {"pv_canal": "CHAT"},
            "intent": {
                "name": intent,
                "slots": {
                    k: {"shape": "Scalar", "value": {"originalValue": v, "interpretedValue": v}}
                    for k, v in (slots or {}).items()
                },
                "state": "InProgress",
            },
        },
    }


def test_dynamodb_fallback_gracioso_com_log_estruturado(caplog: pytest.LogCaptureFixture) -> None:
    tabela_quebrada = MagicMock()
    erro_aws = ClientError(
        {"Error": {"Code": "ProvisionedThroughputExceededException", "Message": "throttled"}},
        "Query",
    )
    tabela_quebrada.query.side_effect = erro_aws
    tabela_quebrada.get_item.side_effect = erro_aws
    tabela_quebrada.put_item.side_effect = erro_aws

    logger = logging.getLogger("pv.fulfillment")
    prop_anterior = logger.propagate
    logger.propagate = True
    try:
        with caplog.at_level(logging.WARNING, logger="pv.fulfillment"):
            res_ast = assistencia.buscar_assistencia_mais_proxima("01310-200", tabela_dynamodb=tabela_quebrada)
            res_gar = garantia_troca.processar_acionamento_garantia(
                "Lavadora 12kg", "EL-LAV-2026-8841", "NF-100201", "Não liga", tabela_dynamodb=tabela_quebrada
            )
    finally:
        logger.propagate = prop_anterior

    assert res_ast["encontrada"] is True
    assert res_gar["acionada"] is True
    eventos = [json.loads(r.message)["evento"] for r in caplog.records]
    assert "dynamodb_fallback_json" in eventos
    assert "dynamodb_put_caso_falhou" in eventos


def test_dynamodb_put_item_registra_caso_no_single_table() -> None:
    tabela = MagicMock()
    tabela.query.return_value = {
        "Items": [
            {
                "nota_fiscal": "NF-100203",
                "numero_serie": "EL-MIC-2026-3390",
                "modelo_produto": "Micro-ondas EletroLar Chef 32L",
                "categoria_produto": "MICROONDAS",
                "elegivel_troca_direta": True,
                "dias_desde_compra": 3,
                "status_garantia": "ATIVA",
            }
        ]
    }
    res = garantia_troca.processar_troca_devolucao(
        "NF-100203", "Micro-ondas", "Arrependimento", tabela_dynamodb=tabela, data_iso="2026-11-18"
    )
    assert res["elegibilidade"] == "ELEGIVEL"
    tabela.put_item.assert_called_once()
    item_salvo = tabela.put_item.call_args.kwargs["Item"]
    assert item_salvo["pk"].startswith("CASO#PV-20261118-")
    assert item_salvo["sk"] == "NF#NF-100203"


def test_consulta_nf_multiplos_itens_prioriza_serie_exata(monkeypatch: pytest.MonkeyPatch) -> None:
    dataset_multi = {
        "notas_fiscais": [
            {"nota_fiscal": "NF-200001", "numero_serie": "EL-LAV-2026-0001", "modelo_produto": "Lavadora A"},
            {"nota_fiscal": "NF-200001", "numero_serie": "EL-GEL-2026-0002", "modelo_produto": "Geladeira B"},
        ]
    }
    monkeypatch.setattr(garantia_troca, "carregar_dataset_local", lambda: dataset_multi)
    item = garantia_troca.consultar_nota_fiscal("NF-200001", "EL-GEL-2026-0002")
    assert item is not None
    assert item["modelo_produto"] == "Geladeira B"


def test_handler_log_estruturado_sem_pii_e_fail_safe(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    logger = logging.getLogger("pv.fulfillment")
    prop_anterior = logger.propagate
    logger.propagate = True
    try:
        with caplog.at_level(logging.INFO, logger="pv.fulfillment"):
            ctx = MagicMock(aws_request_id="req-abc-123")
            ev = _evento_simples(
                "AcionarGarantiaDefeito",
                {
                    "ModeloProduto": "Lavadora 12kg",
                    "NumeroSerie": "EL-LAV-2026-8841",
                    "NumeroNotaFiscal": "NF-100201",
                    "DescricaoDefeito": "Parou de funcionar",
                },
                transcript="NF-100201 EL-LAV-2026-8841",
            )
            handler.lambda_handler(ev, ctx)

            # Simula falha inesperada interna -> fail-safe deve transferir para N1
            monkeypatch.setattr(handler, "_processar_evento", lambda _e: (_ for _ in ()).throw(RuntimeError("boom")))
            resp_erro = handler.lambda_handler(ev, ctx)
    finally:
        logger.propagate = prop_anterior

    logs = [json.loads(r.message) for r in caplog.records]
    ok_log = next(entry for entry in logs if entry["evento"] == "turno_processado")
    assert ok_log["request_id"] == "req-abc-123"
    assert ok_log["jornada"] == "DEFEITO_GARANTIA"
    assert "NF-100201" not in json.dumps(ok_log)
    assert "EL-LAV-2026-8841" not in json.dumps(ok_log)

    assert resp_erro["sessionState"]["intent"]["state"] == "Failed"
    assert resp_erro["sessionState"]["sessionAttributes"]["pv_transbordo"] == "TRUE"
    assert resp_erro["sessionState"]["sessionAttributes"]["pv_motivo_transbordo"] == "ERRO_INTERNO_FULFILLMENT"


def test_pacote_zip_lambda_executa_isolado_sem_repositorio(tmp_path: Path) -> None:
    """Extrai o zip gerado por `empacotar_lambda.py` em pasta isolada (como `/var/task`) e executa o handler."""
    alvo_zip = tmp_path / "pos_venda_fulfillment.zip"
    empacotar_lambda.empacotar(destino=alvo_zip)

    var_task = tmp_path / "var_task"
    with zipfile.ZipFile(alvo_zip, "r") as zf:
        zf.extractall(var_task)

    assert (var_task / "infra_aws.py").is_file()
    assert (var_task / "data" / "pos_venda_varejo.json").is_file()

    script_smoke = (
        "import json, sys; sys.path.insert(0, sys.argv[1]); "
        "import handler; "
        "ev = {'invocationSource': 'FulfillmentCodeHook', 'inputTranscript': 'CEP 01310-200', "
        "'sessionState': {'sessionAttributes': {'pv_canal': 'CHAT'}, "
        "'intent': {'name': 'LocalizarAssistenciaTecnica', 'slots': {}, 'state': 'InProgress'}}}; "
        "r = handler.lambda_handler(ev); "
        "print(json.dumps(r['sessionState']['sessionAttributes'], ensure_ascii=True))"
    )
    proc = subprocess.run(
        [sys.executable, "-I", "-c", script_smoke, str(var_task)],
        cwd=str(var_task),
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=True,
    )
    attrs = json.loads(proc.stdout.strip().splitlines()[-1])
    assert attrs["pv_assistencia_nome"].startswith("TecnoLar Paulista")
    assert attrs["pv_transbordo"] == "FALSE"


def test_validar_iac_sam_e_regras_governanca(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    ok, erros = validar_iac.validar_template_sam()
    assert ok is True, f"Erros no SAM template: {erros}"

    # Zero-Leak deve bloquear URL real de instância Connect e aceitar placeholder
    assert verificar_segredos.analisar_texto(
        "https://<INSTANCE_ALIAS>.my.connect.aws/connectwidget/static/x.js", "a.html"
    ) == []
    url_sintetica = "https://" + "instancia-exemplo-real" + ".my.connect.aws/connectwidget/static/x.js"
    achados_url = verificar_segredos.analisar_texto(url_sintetica, "a.html")
    assert any(a.regra == "CONNECT_INSTANCE_URL" for a in achados_url)

    # Guard SIMULATION_MODE=true impede injeção mesmo se snippet existir
    monkeypatch.setenv("SIMULATION_MODE", "true")
    assert injetar_widget.injetar() == 0

    # validar_flows detecta NextAction quebrado
    flow_quebrado = {
        "Version": "2019-10-30",
        "StartAction": "a1",
        "Actions": [
            {
                "Identifier": "a1",
                "Type": "UpdateFlowLoggingBehavior",
                "Transitions": {"NextAction": "id-inexistente"},
            },
            {"Identifier": "a2", "Type": "DisconnectParticipant", "Transitions": {}},
        ],
    }
    (tmp_path / "PV-Entrada-Principal.json").write_text(json.dumps(flow_quebrado), encoding="utf-8")
    (tmp_path / "PV-Transbordo-N1.json").write_text(json.dumps(flow_quebrado), encoding="utf-8")
    (tmp_path / "PV-Erro-Generico.json").write_text(json.dumps(flow_quebrado), encoding="utf-8")
    ok_f, erros_f = validar_flows.validar_flows(pasta=tmp_path)
    assert ok_f is False
    assert any("NextAction inexistente" in e for e in erros_f)


def test_infra_aws_flag_desabilitada_por_padrao(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("USE_DYNAMODB", raising=False)
    assert infra_aws.dynamodb_habilitado() is False
    assert infra_aws.resolver_tabela(None) is None
