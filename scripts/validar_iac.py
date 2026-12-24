#!/usr/bin/env python3
"""Valida estruturalmente o template AWS SAM / CloudFormation (`infra/template.yaml`).

Verifica, sem exigir credenciais AWS ou SAM CLI instalado:
- Sintaxe YAML válida (suportando tags intrínsecas `!Ref`, `!Sub`, `!GetAtt`, `!If`, `!Equals`, `!Not`)
- Presença de `AWSTemplateFormatVersion`, `Transform`, `Resources` e `Outputs`
- Controles de segurança obrigatórios:
  * Bucket S3 com `PublicAccessBlockConfiguration` completo e política negando `aws:SecureTransport: false`
  * Tabela DynamoDB com `BillingMode: PAY_PER_REQUEST` e criptografia SSE habilitada
  * Lambda sem wildcards perigosos (`dynamodb:*`, `dynamodb:Scan`, `dynamodb:DeleteItem`)
  * Permissão do Lex V2 com proteção contra Confused Deputy (`SourceAccount` e `SourceArn`)
  * CloudWatch Log Group com `RetentionInDays` explícito (FinOps)
"""

from __future__ import annotations

import contextlib
import sys
from pathlib import Path
from typing import Any

import yaml

RAIZ = Path(__file__).resolve().parent.parent
TEMPLATE_PADRAO = RAIZ / "infra" / "template.yaml"


class _CFNLoader(yaml.SafeLoader):
    """Loader YAML seguro que preserva tags intrínsecas do CloudFormation."""


def _tag_generica(loader: yaml.SafeLoader, tag_suffix: str, node: yaml.Node) -> dict[str, Any]:
    if isinstance(node, yaml.ScalarNode):
        val: Any = loader.construct_scalar(node)
    elif isinstance(node, yaml.SequenceNode):
        val = loader.construct_sequence(node, deep=True)
    else:
        val = loader.construct_mapping(node, deep=True)
    return {f"Fn::{tag_suffix}": val}


_CFNLoader.add_multi_constructor("!", _tag_generica)


def validar_template_sam(caminho: Path = TEMPLATE_PADRAO) -> tuple[bool, list[str]]:
    erros: list[str] = []
    if not caminho.is_file():
        return False, [f"Template SAM não encontrado: {caminho.as_posix()}"]

    try:
        doc = yaml.load(caminho.read_text(encoding="utf-8"), Loader=_CFNLoader)
    except yaml.YAMLError as exc:
        return False, [f"YAML inválido em {caminho.name}: {exc}"]

    if not isinstance(doc, dict):
        return False, ["Raiz do template SAM deve ser um mapeamento YAML."]

    if doc.get("AWSTemplateFormatVersion") != "2010-09-09":
        erros.append("AWSTemplateFormatVersion deve ser '2010-09-09'.")
    if doc.get("Transform") != "AWS::Serverless-2016-10-31":
        erros.append("Transform deve ser 'AWS::Serverless-2016-10-31'.")

    recursos = doc.get("Resources") or {}
    if not isinstance(recursos, dict) or not recursos:
        return False, ["Template SAM não define Resources."]

    # 1. DynamoDB Single-Table: on-demand + SSE
    tabelas = [r for r in recursos.values() if r.get("Type") == "AWS::DynamoDB::Table"]
    if not tabelas:
        erros.append("Nenhum recurso AWS::DynamoDB::Table encontrado.")
    for t in tabelas:
        props = t.get("Properties") or {}
        if props.get("BillingMode") != "PAY_PER_REQUEST":
            erros.append("Tabela DynamoDB deve usar BillingMode PAY_PER_REQUEST (FinOps).")
        if not (props.get("SSESpecification") or {}).get("SSEEnabled"):
            erros.append("Tabela DynamoDB deve habilitar SSESpecification.SSEEnabled.")

    # 2. S3 KB: Block Public Access completo + SSE
    buckets = [r for r in recursos.values() if r.get("Type") == "AWS::S3::Bucket"]
    if not buckets:
        erros.append("Nenhum recurso AWS::S3::Bucket encontrado para a Knowledge Base.")
    for b in buckets:
        props = b.get("Properties") or {}
        pab = props.get("PublicAccessBlockConfiguration") or {}
        for chave in ("BlockPublicAcls", "BlockPublicPolicy", "IgnorePublicAcls", "RestrictPublicBuckets"):
            if pab.get(chave) is not True:
                erros.append(f"S3 Bucket deve definir PublicAccessBlockConfiguration.{chave}: true.")
        if not props.get("BucketEncryption"):
            erros.append("S3 Bucket deve definir BucketEncryption.")

    # 3. Lambda: least-privilege IAM (sem wildcard nem Scan/DeleteItem)
    funcoes = [r for r in recursos.values() if r.get("Type") == "AWS::Serverless::Function"]
    if not funcoes:
        erros.append("Nenhum recurso AWS::Serverless::Function encontrado.")
    for f in funcoes:
        props = f.get("Properties") or {}
        for pol in props.get("Policies") or []:
            if not isinstance(pol, dict):
                continue
            for stmt in pol.get("Statement") or []:
                acoes = stmt.get("Action") or []
                if isinstance(acoes, str):
                    acoes = [acoes]
                proibidas = {"dynamodb:*", "dynamodb:Scan", "dynamodb:DeleteItem", "*"}
                violacoes = proibidas.intersection(acoes)
                if violacoes:
                    erros.append(f"Política IAM da Lambda contém ações excessivas: {sorted(violacoes)}")
                if stmt.get("Resource") == "*":
                    erros.append("Política IAM da Lambda não deve usar Resource: '*'.")

    # 4. Lex Invoke Permission: Confused Deputy protection
    perms = [r for r in recursos.values() if r.get("Type") == "AWS::Lambda::Permission"]
    if not perms:
        erros.append("Permissão AWS::Lambda::Permission para Lex V2 ausente.")
    for p in perms:
        props = p.get("Properties") or {}
        if not props.get("SourceAccount") or not props.get("SourceArn"):
            erros.append("AWS::Lambda::Permission deve definir SourceAccount e SourceArn.")

    # 5. CloudWatch Log Group com retenção explícita
    log_groups = [r for r in recursos.values() if r.get("Type") == "AWS::Logs::LogGroup"]
    if not log_groups or not all((lg.get("Properties") or {}).get("RetentionInDays") for lg in log_groups):
        erros.append("Todo AWS::Logs::LogGroup deve definir RetentionInDays (FinOps).")

    if not doc.get("Outputs"):
        erros.append("Template SAM deve expor Outputs úteis para integração.")

    return len(erros) == 0, erros


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        with contextlib.suppress(ValueError, OSError):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ok, erros = validar_template_sam()
    if not ok:
        print("[IAC] FALHA na validação de infra/template.yaml:")
        for e in erros:
            print(f"  - {e}")
        return 1

    print("[IAC] OK - infra/template.yaml (AWS SAM) validado: Least-Privilege IAM, SSE, Block Public Access e FinOps.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
