# Política de Segurança DevSecOps & Zero-Leak (SECURITY.md)

Este repositório adota uma política estrita **Zero-Leak** e **Least-Privilege** para garantir que nenhum dado sensível, identificador de conta real da AWS, URL real de instância Amazon Connect ou credencial de integração seja exposto no histórico público do Git.

## 1. Placeholders Obrigatórios

Em qualquer arquivo versionado (`.env.example`, Contact Flows em `connect-flows/`, exportações do Lex em `lex/`, IaC em `infra/`, scripts e documentação), utilize **exclusivamente** os placeholders padronizados:

| Tipo de Dado | Placeholder Oficial |
| :--- | :--- |
| AWS Account ID (12 dígitos) | `000000000000` ou `<ACCOUNT_ID>` |
| Região AWS | `us-west-2` ou `<REGION>` |
| Alias da Instância Amazon Connect | `<INSTANCE_ALIAS>` |
| ID do Widget / Script | `<WIDGET_ID>` / `<WIDGET_SCRIPT_ID>` |
| Snippet ID do Widget | `<WIDGET_SNIPPET_ID>` |

## 2. Isolamento do Snippet do Amazon Connect & Modo Simulação

- O snippet real do Communications Widget **jamais** deve ser inserido em `landing/index.html` ou `landing/widget-snippet.example.html`.
- Com os recursos AWS desprovisionados (pós-teardown FinOps), o portal opera em **Modo Simulação** (`SIMULATION_MODE=true` + `USE_DYNAMODB=false`), executando o `lambda_handler` de produção sem credenciais AWS via Vercel Function (`api/chat.py`).
- Para testes com instância AWS ativa, salve o snippet apenas em `landing/widget-snippet.local.html` (bloqueado no `.gitignore`) ou configure `CONNECT_WIDGET_SNIPPET` na Vercel com `SIMULATION_MODE=false`; os injetores `scripts/injetar_widget.js` / `.py` aplicam proteção FinOps contra crawlers (`navigator.webdriver`) e limite de mensagens em `localStorage`.

## 3. Controles de Segurança no IaC (`infra/template.yaml`)

- **IAM Least-Privilege:** a Lambda possui apenas `dynamodb:GetItem`, `dynamodb:Query` e `dynamodb:PutItem` restritos ao ARN exato da tabela `PV-AssistenciasGarantia` (sem `Scan`, `DeleteItem` ou `*`).
- **Confused Deputy Protection:** `AWS::Lambda::Permission` restringe `Principal: lexv2.amazonaws.com` com `SourceAccount` e `SourceArn`.
- **S3 Knowledge Base:** `PublicAccessBlockConfiguration` total, criptografia SSE-S3 e bucket policy negando qualquer requisição sem TLS (`aws:SecureTransport: false`).
- **Privacidade nos Logs:** logs estruturados JSON em `lambda/pos_venda_fulfillment/infra_aws.py` registram apenas metadados operacionais (sem transcrições, NF, série ou CEP).

## 4. Auditoria Automatizada & Pre-Commit

Antes de qualquer commit ou push, execute:

```bash
python scripts/verificar_segredos.py
python scripts/validar_iac.py
```

Para bloqueio automático local no `git commit`, ative o [`.pre-commit-config.yaml`](.pre-commit-config.yaml):

```bash
pre-commit install
```

O scanner (`verificar_segredos.py`, com suporte a `--staged`) retorna código `0` apenas quando 100% dos arquivos auditados estão livres de Account IDs reais, ARNs reais, URLs `*.my.connect.aws` reais, chaves `AKIA`/`ASIA`, tokens Vercel/GitHub e snippets reais do widget.
