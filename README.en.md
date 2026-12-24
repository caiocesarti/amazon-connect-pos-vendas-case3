<p align="center">
  <a href="README.md">🇧🇷 Português</a> &nbsp;|&nbsp; <strong>🇺🇸 English</strong>
</p>

<p align="center">
  <img src="docs/assets/banner-header-pos-venda.svg" alt="EletroLar Varejo — Post-Sales &amp; Home Appliance Support on Amazon Connect" width="100%" />
</p>

<h1 align="center">EletroLar Post-Sales — Omnichannel Amazon Connect (Case 3)</h1>

<p align="center">
  <a href="https://amazon-connect-pos-vendas-case3.vercel.app/"><img src="https://img.shields.io/badge/Live%20Demo-Simulation%20Mode%20%28Vercel%29-10B981?style=for-the-badge&logo=vercel&logoColor=white" alt="Live Demo" /></a>
  <a href="https://github.com/caiocesarti/amazon-connect-pos-vendas-case3/actions/workflows/ci.yml"><img src="https://github.com/caiocesarti/amazon-connect-pos-vendas-case3/actions/workflows/ci.yml/badge.svg?style=for-the-badge" alt="CI/CD Status" /></a>
  <img src="https://img.shields.io/badge/AWS-FinOps%20Teardown%20%28%240%2Fmo%29-F59E0B?style=for-the-badge&logo=amazonaws&logoColor=white" alt="FinOps Zero Cost" />
  <img src="https://img.shields.io/badge/IaC-AWS%20SAM-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white" alt="AWS SAM" />
  <img src="https://img.shields.io/badge/Python-3.12%20%7C%20arm64-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/Coverage-97%25%20%2851%20tests%29-22C55E?style=for-the-badge" alt="Test Coverage" />
  <img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License" />
</p>

<p align="center">
  <strong>🌐 Live Interactive Demo (Simulation Mode running the real AWS Lambda):</strong>
  <a href="https://amazon-connect-pos-vendas-case3.vercel.app/">https://amazon-connect-pos-vendas-case3.vercel.app/</a>
</p>

> **💡 AWS Environment Status (FinOps) & Simulation Mode for Reviewers:**  
> This cloud engineering portfolio project (**Case 3 — Retail: Home Appliance Post-Sales & Support**) was **built, validated end-to-end on AWS** (`Amazon Connect`, `Amazon Lex V2 pt_BR`, `AWS Lambda`, `DynamoDB Single-Table`, `Amazon Q in Connect`, and `CloudWatch`), and then **intentionally torn down to maintain \$0 ongoing cloud cost**.
>
> So recruiters and hiring engineers can test the system without an AWS account, the Vercel portal runs in **real Simulation Mode**: a Vercel Python Function ([`api/chat.py`](api/chat.py)) builds official **Amazon Lex V2** event envelopes ([`simulador/`](simulador/)) and invokes the **exact same production `lambda_handler`** ([`lambda/pos_venda_fulfillment/handler.py`](lambda/pos_venda_fulfillment/handler.py)). Inside the chat drawer, an **N1 Agent Panel** displays the live `pv_*` contact attributes and raw Lex V2 JSON payloads. All **13 sanitized screenshots from the live AWS run** are preserved in [`docs/evidencias/`](docs/evidencias/) and [`docs/03-testes-e-evidencias.md`](docs/03-testes-e-evidencias.md).

> **⚠️ Portfolio Scope:** uses a 100% fictional retailer and synthetic dataset (*EletroLar Varejo S.A.* in [`data/pos_venda_varejo.json`](data/pos_venda_varejo.json)), with no live ERP/tax integration. An honest gap assessment for enterprise production hardening is documented in [`docs/04-decisoes-arquitetura-finops.md`](docs/04-decisoes-arquitetura-finops.md).

---

## 2-Minute Reviewer Walkthrough

1. **Try it live in your browser (zero setup):** Open **[amazon-connect-pos-vendas-case3.vercel.app](https://amazon-connect-pos-vendas-case3.vercel.app/)**, launch the chat drawer, and try:
   - Multi-turn slot elicitation (*"minha geladeira não gela"* → serial `EL-GEL-2024-1102` → `NF-100202`, expired warranty → automatic human handoff);
   - Quick replies (`Defeito na lavadora`, `Autorizada CEP 01310-200`, `Solicitar troca`, `Guardrail: fumaça`, `CEP sem cobertura`);
   - Expand **Painel do Agente N1 (atributos `pv_*`)** and **Payload Lex V2** to inspect the exact context contract delivered to **Agent Workspace (CCP v2)**.
2. **Review Architecture & IaC:** Check the AWS SAM template ([`infra/template.yaml`](infra/template.yaml)), sanitized Contact Flows ([`connect-flows/`](connect-flows/)), **ADRs & Well-Architected review** ([`docs/04-decisoes-arquitetura-finops.md`](docs/04-decisoes-arquitetura-finops.md)), and **real AWS screenshots** ([`docs/03-testes-e-evidencias.md`](docs/03-testes-e-evidencias.md)).
3. **Verify locally (30s):** Run `make audit && make lint && make test` (51 tests, **97% coverage**, Zero-Leak secret scanner, SAM IaC/Flows/Dataset validators, Ruff, Mypy, and isolated `.zip` Lambda execution test).

---

## 1. AWS Solution Architecture & Simulation Parity

![AWS Architecture EletroLar Post-Sales](docs/assets/arquitetura-aws-connect.png)

### Live AWS Run vs. Active Simulation Mode

| Layer | Validated AWS Lab (Evidence in `docs/evidencias/`) | Active Simulation Mode (Vercel & Local — \$0/mo) |
| :--- | :--- | :--- |
| **Channel & UI** | Vercel Portal + Official Communications Widget (`Web Chat` + `WebRTC Voice`) | Same Vercel Portal (`landing/`) + chat drawer with **N1 Agent Panel** & Lex V2 JSON inspector |
| **Orchestration & NLU** | Amazon Connect Flows (`2019-10-30`) + Amazon Lex V2 (`pt_BR`, `Camila` neural) | Deterministic [`simulador/`](simulador/) emitting official Lex V2 events and simulating `PV-Transbordo-N1` |
| **Serverless Fulfillment** | AWS Lambda Python 3.12 `arm64` (`PV-PosVendaFulfillment`) | **Exact same production code** (`lambda/pos_venda_fulfillment/handler.py`) served by Vercel Function [`api/chat.py`](api/chat.py) |
| **Data Layer** | Amazon DynamoDB Single-Table (`PV-AssistenciasGarantia`, `PAY_PER_REQUEST`) | Embedded dataset `data/pos_venda_varejo.json` (`USE_DYNAMODB=false`, same resilient fallback path) |
| **Knowledge Base & Logs** | Amazon Q in Connect (`Wisdom` + S3 Bucket) + CloudWatch Log Analytics | Runbooks in [`knowledge-base/`](knowledge-base/), PII-free structured JSON logs & real screenshots in [`docs/evidencias/`](docs/evidencias/) |

---

## 2. Conversational Flow & Omnichannel Sequence

```mermaid
sequenceDiagram
    autonumber
    actor Customer as Retail Customer<br/>(Web Chat / Voice)
    participant Flow as Amazon Connect<br/>(PV-Entrada-Principal)
    participant Q as Amazon Q in Connect<br/>(Wisdom + S3 KB Bucket)
    participant Lex as Amazon Lex V2<br/>(pt_BR · Camila Neural)
    participant Lambda as AWS Lambda Python 3.12<br/>(PV-PosVendaFulfillment)
    participant DDB as Amazon DynamoDB<br/>(PV-AssistenciasGarantia)
    participant CCP as Agent Workspace / CCP v2<br/>(PV-Fila-Suporte-PosVenda-N1)

    Customer->>Flow: Initiates contact (Communications Widget or Voice)
    Flow->>Flow: Enables Flow Logs, sets Camila Neural voice and pt-BR locale
    Flow->>Q: Starts Amazon Q in Connect session (resilient Error fallback)
    Flow->>Lex: Invokes PV-EletroLar-Bot passing initial pv_* attributes
    Lex->>Lambda: DialogCodeHook / FulfillmentCodeHook (intent + slots)
    Lambda->>Lambda: Runs Guardrails (Electrical Hazard, Anti-DIY Repair, Anti-Injection)
    alt Required slot missing (Model, Serial, Invoice, ZIP, or Reason)
        Lambda-->>Lex: ElicitSlot (prompts for missing field)
        Lex-->>Customer: Asks for missing detail
        Customer->>Lex: Provides requested detail
        Lex->>Lambda: Re-invokes with complete turn
    end
    Lambda->>DDB: Queries Invoice/Warranty or Authorized Service by ZIP range / City
    DDB-->>Lambda: Returns warranty status, consumer-law eligibility, or nearest center
    Lambda-->>Flow: Returns deterministic protocol PV-YYYYMMDD-XXXX and pv_* attributes
    alt Resolved in Self-Service (pv_transbordo = FALSE)
        Flow-->>Customer: Delivers protocol, authorized center details, and confirmation
    else Requires Human Agent (pv_transbordo = TRUE)
        Flow->>CCP: Transfers via PV-Transbordo-N1 preserving full transcript + pv_* context
        Q-->>CCP: Surfaces troubleshooting runbooks and return policy to N1 agent
    end
```

### Decision Tree — 3 Core Journeys + Guardrails & Human Handoff

```mermaid
flowchart TD
    Start["Contact Received\nWeb Chat or pt-BR Voice"] --> Guardrail{"Safety Guardrail\nSmoke, Shock, Fire or Gas?"}
    Guardrail -->|Yes - Emergency| Alert["Instructs to unplug or shut off gas\npv_motivo_transbordo = ALERTA_SEGURANCA_ELETRICA"]
    Alert --> QueueN1["PV-Fila-Suporte-PosVenda-N1\nAgent Workspace with pv_* Context"]

    Guardrail -->|No| Lex{"Intent Matched\nAmazon Lex V2"}

    Lex -->|1 - AcionarGarantiaDefeito| CheckInv{"Validates Invoice and Serial\nin DynamoDB"}
    CheckInv -->|ACTIVE Warranty and Local Center| WarrantyOK["Auto-Triggers Warranty\nProtocol PV-YYYYMMDD-XXXX and Service Center"]
    CheckInv -->|EXPIRED Warranty or No Local Center| QueueN1

    Lex -->|2 - LocalizarAssistenciaTecnica| SearchZip{"Queries ZIP Range\nor City in DynamoDB"}
    SearchZip -->|Center Found| CenterOK["Returns Address, Phone\nand Business Hours"]
    SearchZip -->|ZIP Without Coverage| QueueN1

    Lex -->|3 - SolicitarTrocaDevolucao| CheckReturn{"Purchase within 7 days\nBrazilian CDC Art. 49 or Damage?"}
    CheckReturn -->|Eligible| ReturnOK["Opens Return or Exchange Case\nSends Protocol in Web Chat"]
    CheckReturn -->|Past Return Window| QueueN1

    Lex -->|4 - FalarComAtendente or 2x Fallback| QueueN1
```

---

## 3. Senior AWS Cloud Engineering Highlights

- **Declarative IaC & Least-Privilege IAM ([`infra/template.yaml`](infra/template.yaml)):** AWS SAM template provisioning Single-Table DynamoDB (`PAY_PER_REQUEST`, SSE, configurable PITR), private S3 Knowledge Base bucket (Block Public Access + `aws:SecureTransport: false` deny policy + 30-day noncurrent version lifecycle), Python 3.12 **AWS Graviton2 (`arm64`)** Lambda with active X-Ray tracing, scoped IAM (`GetItem`/`Query`/`PutItem` on the exact table ARN — no `Scan`, no `DeleteItem`), Confused Deputy protection (`SourceAccount` + `SourceArn`), explicit 14-day CloudWatch log retention, and CloudWatch Error + p95 Latency alarms.
- **Observability & Reliability ([`infra_aws.py`](lambda/pos_venda_fulfillment/infra_aws.py), [`handler.py`](lambda/pos_venda_fulfillment/handler.py)):** Module-scoped DynamoDB resource caching (`lru_cache`) for warm Lambda containers, single-line structured JSON logs **without PII** correlated via `aws_request_id`, fail-safe error boundary (unexpected exceptions degrade gracefully to N1 human handoff), and embedded JSON fallback on DynamoDB errors.
- **DevSecOps Zero-Leak & Hardened CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)):** Custom Zero-Leak scanner ([`verificar_segredos.py`](scripts/verificar_segredos.py) with `--staged` pre-commit hook), structural validators for Contact Flows (including `NextAction` referential integrity), Dataset, and AWS SAM IaC, `ruff`, `mypy`, `node --check`, `>= 90%` coverage gate (**97% actual**), plus an isolated Lambda `.zip` artifact smoke test simulating `/var/task`.
- **Architecture Decisions & FinOps ([`docs/04-decisoes-arquitetura-finops.md`](docs/04-decisoes-arquitetura-finops.md)):** 4 ADRs, 6-pillar **AWS Well-Architected Framework** review, and an honest enterprise production gap checklist.

---

## 4. Deliverables Matrix (1:1 Case Study Mapping)

| # | Case Study Requirement (Case 3) | Technical Implementation | Real AWS Evidence |
|---|---|---|---|
| **1** | **Scenario 1 — Product Defect:** Collects **model**, **serial number**, and **invoice**, and triggers warranty automatically. | `AcionarGarantiaDefeito` intent in [`lex/bot-export.json`](lex/bot-export.json), validation & service order in [`garantia_troca.py`](lambda/pos_venda_fulfillment/garantia_troca.py), routed by [`handler.py`](lambda/pos_venda_fulfillment/handler.py). | [`01a`](docs/evidencias/01a-cenario1-defeito-pergunta-bot.png), [`01b`](docs/evidencias/01b-cenario1-garantia-acionada-protocolo.png), [`01c`](docs/evidencias/01c-cenario1-autorizada-vinculada.png) *(Protocol `PV-20261119-1937`)* |
| **2** | **Scenario 2 — Authorized Service Locator:** Queries **DynamoDB** by **ZIP code (CEP) or city** and returns address, phone, and hours. | `LocalizarAssistenciaTecnica` intent, ZIP-range/city lookup in [`assistencia.py`](lambda/pos_venda_fulfillment/assistencia.py), seeded via [`seed_dynamodb.py`](scripts/seed_dynamodb.py). | [`02`](docs/evidencias/02-cenario2-assistencia-cep-cidade.png) *(BahiaTec EletroLar — Salvador/BA)* |
| **3** | **Scenario 3 — Exchange / Return:** Collects details, validates 7-day statutory return window, opens case, and sends protocol in chat. | `SolicitarTrocaDevolucao` intent, CDC eligibility check + case persistence and `PV-YYYYMMDD-XXXX` IDs in [`garantia_troca.py`](lambda/pos_venda_fulfillment/garantia_troca.py). | [`03`](docs/evidencias/03-cenario3-troca-devolucao-protocolo.png), [`03b`](docs/evidencias/03b-cenario3-troca-protocolo.png), [`03c`](docs/evidencias/03c-cenario3-contact-details-atributos.png) *(Protocol `PV-20261119-9843`)* |
| **4** | **Scenario 4 — Context-Preserving Human Handoff:** Transfers full transcript and `pv_*` attributes to **Agent Workspace**. | Contact Flows [`PV-Entrada-Principal.json`](connect-flows/PV-Entrada-Principal.json) and [`PV-Transbordo-N1.json`](connect-flows/PV-Transbordo-N1.json) propagating `pv_*` to `PV-Fila-Suporte-PosVenda-N1`. | [`04a`](docs/evidencias/04a-cenario4-transbordo-chat-cliente.png), [`04b`](docs/evidencias/04b-cenario4-transbordo-chat-conectado.png), [`04c`](docs/evidencias/04c-cenario4-agent-workspace-ccp.png), [`04d`](docs/evidencias/04d-cenario4-contact-details-atributos-transbordo.png) |
| **5** | **E2E Verification, Logs & Portfolio Pillars:** Amazon Q in Connect, Guardrails, AWS SAM IaC, FinOps & Zero-Leak. | 51 automated tests in [`tests/`](tests/) (97% coverage), [`knowledge-base/`](knowledge-base/), [`guardrails.py`](lambda/pos_venda_fulfillment/guardrails.py), and [`infra/template.yaml`](infra/template.yaml). | [`05`](docs/evidencias/05-amazon-q-knowledge-base.png) *(Amazon Q)* · [`06`](docs/evidencias/06-cloudwatch-logs-lambda.png) *(CloudWatch)* |

---

## 5. Repository Structure

```text
amazon-connect-pos-venda-case3/
├── .github/
│   ├── workflows/ci.yml                     # CI: Zero-Leak, Dataset, Flows, SAM IaC, Ruff, Mypy, JS, Pytest >= 90%
│   └── dependabot.yml                       # Automated weekly security updates (GitHub Actions & pip)
├── .pre-commit-config.yaml                  # Local hooks: Zero-Leak (--staged), validators & Ruff
├── Makefile / pyproject.toml / pytest.ini   # Developer ergonomics, lint & static typing config
├── .env.example                             # Parameterized env vars (SIMULATION_MODE=true default)
├── SECURITY.md                              # DevSecOps Zero-Leak policy
├── vercel.json / package.json               # Vercel deployment (CSP/HSTS + /api/chat Function + FinOps guard)
├── api/
│   └── chat.py                              # Vercel Python Function for Simulation Mode (runs real Lambda)
├── simulador/                               # Post-teardown Lex V2 + Contact Flow emulator ($0 cost)
│   ├── nlu.py                               # Deterministic intent classification & slot extraction
│   ├── motor.py                             # Multi-turn dialog engine + N1 transfer emulation
│   └── adaptador_http.py                    # Shared HTTP adapter (200/400/413) for Vercel and local server
├── infra/
│   ├── template.yaml                        # AWS SAM: Single-Table DynamoDB, S3 KB, arm64 Lambda, IAM, Alarms
│   └── samconfig.toml                       # Parameterized SAM CLI config (zero Account IDs)
├── lambda/
│   └── pos_venda_fulfillment/               # Production Serverless Backend (Python 3.12)
│       ├── handler.py                       # Lex V2 entrypoint + PII-free JSON logs + fail-safe boundary
│       ├── infra_aws.py                     # Cached DynamoDB Table resource (warm container) & JSON logger
│       ├── assistencia.py                   # ZIP-range / city lookup (DynamoDB + embedded JSON fallback)
│       ├── garantia_troca.py                # Warranty activation, 7-day return & PV-YYYYMMDD-XXXX IDs
│       ├── guardrails.py                    # Electrical/gas hazard, anti-DIY repair & prompt-injection guards
│       └── respostas.py                     # Channel-aware response templates (Web Chat & Polly Camila Voice)
├── connect-flows/                           # Amazon Connect Flows (2019-10-30 schema, sanitized)
├── lex/                                     # Sanitized PV-EletroLar-Bot export & custom slot types
├── data/pos_venda_varejo.json               # Synthetic dataset (12 Service Centers + 10 Invoices w/ edge cases)
├── knowledge-base/                          # Technical runbooks & return policy for Amazon Q in Connect
├── landing/                                 # Accessible Bento Box UI Portal + N1 Agent Panel in chat drawer
├── scripts/                                 # Zero-Leak, validators (dataset/flows/iac), Lex/DynamoDB/local lab
├── tests/                                   # 51 tests (unit, E2E, simulator, DynamoDB fallback, isolated ZIP)
└── docs/                                    # Architecture, AWS runbook, E2E evidence, ADRs & 13 screenshots
```

---

## 6. Running Locally (Simulation Mode — No AWS Account Needed)

### Prerequisites
- Python 3.12+ (Node.js 22+ optional for JS syntax check)

```bash
# 1. Clone, create virtual environment, and install dev dependencies
git clone https://github.com/caiocesarti/amazon-connect-pos-vendas-case3.git
cd amazon-connect-pos-vendas-case3
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt

# 2. Run the complete audit, lint, and test suite (mirrors CI)
python scripts/verificar_segredos.py
python scripts/validar_dataset.py
python scripts/validar_flows.py
python scripts/validar_iac.py
python -m ruff check .
python -m mypy lambda/pos_venda_fulfillment simulador api --ignore-missing-imports
python -m pytest --cov=lambda/pos_venda_fulfillment --cov=simulador --cov-report=term-missing

# 3. Start the Local Web Portal + Simulator wired to the real Lambda handler
python scripts/servir_local.py --porta 8080
```

Open **[http://localhost:8080](http://localhost:8080)** to test both the interactive chat (`POST /api/chat`) and direct raw Lex V2 payloads (`POST /api/lex`).

### Optional — Re-deploying the Real Stack to AWS

To spin up the real AWS resources in your own account:
1. Deploy DynamoDB, S3 KB, `arm64` Lambda, IAM, and CloudWatch alarms with **AWS SAM**:
   ```bash
   sam build --template-file infra/template.yaml
   sam deploy --config-file infra/samconfig.toml --guided
   ```
2. Seed DynamoDB and provision the Lex V2 bot automatically:
   ```bash
   python scripts/seed_dynamodb.py --table PV-AssistenciasGarantia --region us-west-2
   python scripts/provisionar_lex_v2.py --region us-west-2
   ```
3. Follow **[docs/02-passo-a-passo.md](docs/02-passo-a-passo.md)** for Amazon Connect, Amazon Q in Connect, and widget wiring (run `sam delete` and remove the Connect instance afterwards to keep ongoing cost at \$0).

---

## 7. Validated AWS Lab Evidence (E2E + CloudWatch)

> Full test matrix, real chat transcripts, and contact attribute audits are documented in **[docs/03-testes-e-evidencias.md](docs/03-testes-e-evidencias.md)** *(PT-BR)*:

| Scenario 1 — Defect & Auto-Warranty (`NF-100201`) | Scenario 2 — Authorized Center Lookup (`Salvador/BA`) |
| :---: | :---: |
| ![Scenario 1](docs/evidencias/01b-cenario1-garantia-acionada-protocolo.png) | ![Scenario 2](docs/evidencias/02-cenario2-assistencia-cep-cidade.png) |

| Scenario 3 — 7-Day Return (`NF-100203`) | Scenario 4 — Agent Workspace Handoff (`CCP v2`) |
| :---: | :---: |
| ![Scenario 3](docs/evidencias/03b-cenario3-troca-protocolo.png) | ![Scenario 4 CCP](docs/evidencias/04c-cenario4-agent-workspace-ccp.png) |

| Scenario 4 — Preserved Context (`User Defined Attributes`) | CloudWatch Log Analytics — Serverless Execution |
| :---: | :---: |
| ![pv_* Attributes](docs/evidencias/04d-cenario4-contact-details-atributos-transbordo.png) | ![CloudWatch Logs](docs/evidencias/06-cloudwatch-logs-lambda.png) |

---

## 8. Technical Documentation *(PT-BR)*

- **[docs/01-arquitetura.md](docs/01-arquitetura.md)** — Single-Table DynamoDB schema (`PV-AssistenciasGarantia`), `pv_*` attribute contract, and safety guardrails.
- **[docs/02-passo-a-passo.md](docs/02-passo-a-passo.md)** — Bottom-up AWS Console & Vercel deployment runbook.
- **[docs/03-testes-e-evidencias.md](docs/03-testes-e-evidencias.md)** — E2E test matrix (`CT-01` to `CT-08`), real transcripts, and CloudWatch Logs Insights queries.
- **[docs/04-decisoes-arquitetura-finops.md](docs/04-decisoes-arquitetura-finops.md)** — Architecture Decision Records (ADRs), 6-pillar Well-Architected review, and production gap checklist.
- **[SECURITY.md](SECURITY.md)** — DevSecOps Zero-Leak policy and pre-commit hooks.

---

## 9. License

Distributed under the [MIT](LICENSE) license.
