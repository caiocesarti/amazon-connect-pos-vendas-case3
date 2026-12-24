<p align="center">
  <strong>🇧🇷 Português</strong> &nbsp;|&nbsp; <a href="README.en.md">🇺🇸 English</a>
</p>

<p align="center">
  <img src="docs/assets/banner-header-pos-venda.svg" alt="EletroLar Varejo — Pós-Venda &amp; Suporte de Eletrodomésticos no Amazon Connect" width="100%" />
</p>

<h1 align="center">EletroLar Pós-Venda — Amazon Connect Omnichannel (Case 3)</h1>

<p align="center">
  <a href="https://amazon-connect-pos-vendas-case3.vercel.app/"><img src="https://img.shields.io/badge/Live%20Demo-Modo%20Simula%C3%A7%C3%A3o%20%28Vercel%29-10B981?style=for-the-badge&logo=vercel&logoColor=white" alt="Live Demo" /></a>
  <a href="https://github.com/caiocesarti/amazon-connect-pos-vendas-case3/actions/workflows/ci.yml"><img src="https://github.com/caiocesarti/amazon-connect-pos-vendas-case3/actions/workflows/ci.yml/badge.svg?style=for-the-badge" alt="CI/CD Status" /></a>
  <img src="https://img.shields.io/badge/AWS-Teardown%20FinOps%20%28%240%2Fm%C3%AAs%29-F59E0B?style=for-the-badge&logo=amazonaws&logoColor=white" alt="FinOps Zero Cost" />
  <img src="https://img.shields.io/badge/IaC-AWS%20SAM-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white" alt="AWS SAM" />
  <img src="https://img.shields.io/badge/Python-3.12%20%7C%20arm64-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.12" />
  <img src="https://img.shields.io/badge/Coverage-97%25%20%2851%20tests%29-22C55E?style=for-the-badge" alt="Test Coverage" />
  <img src="https://img.shields.io/badge/License-MIT-blue?style=for-the-badge" alt="License" />
</p>

<p align="center">
  <strong>🌐 Demo Interativa Online (Modo Simulação rodando a Lambda real):</strong>
  <a href="https://amazon-connect-pos-vendas-case3.vercel.app/">https://amazon-connect-pos-vendas-case3.vercel.app/</a>
</p>

> **💡 Status do Ambiente AWS (FinOps) & Modo Simulação para Recrutadores:**  
> Este projeto de portfólio (**Case 3 — Varejo: Pós-Venda e Suporte de Eletrodomésticos**) foi **construído, homologado de ponta a ponta na AWS** (`Amazon Connect`, `Amazon Lex V2 pt_BR`, `AWS Lambda`, `DynamoDB Single-Table`, `Amazon Q in Connect` e `CloudWatch`) e posteriormente **desprovisionado (*teardown*) para manter custo recorrente \$0**.
>
> Para que recrutadores e avaliadores técnicos possam testar a engenharia **sem precisar de conta AWS**, o portal publicado na Vercel opera em **Modo Simulação real**: uma Vercel Python Function ([`api/chat.py`](api/chat.py)) gera eventos no contrato oficial do **Amazon Lex V2** ([`simulador/`](simulador/)) e invoca o **mesmo `lambda_handler` de produção** ([`lambda/pos_venda_fulfillment/handler.py`](lambda/pos_venda_fulfillment/handler.py)), exibindo no chat um **Painel do Agente N1** com os atributos `pv_*` em tempo real e o payload JSON Lex V2. Todas as **13 comprovações sanitizadas da execução real na AWS** seguem documentadas em [`docs/evidencias/`](docs/evidencias/) e [`docs/03-testes-e-evidencias.md`](docs/03-testes-e-evidencias.md).

> **⚠️ Escopo de Portfólio:** utiliza empresa e massa de dados 100% fictícias (*EletroLar Varejo S.A.* em [`data/pos_venda_varejo.json`](data/pos_venda_varejo.json)), sem integração com ERP/SEFAZ real. Os requisitos para evolução a produção corporativa estão mapeados em [`docs/04-decisoes-arquitetura-finops.md`](docs/04-decisoes-arquitetura-finops.md#3-gaps-conhecidos-para-produção-real-visão-staff-engineer).

---

## Como Avaliar Este Repositório em 2 Minutos

1. **Testar no navegador (zero setup):** Acesse **[amazon-connect-pos-vendas-case3.vercel.app](https://amazon-connect-pos-vendas-case3.vercel.app/)**, abra o chat e experimente:
   - Fluxo multi-turn (*"minha geladeira não gela"* → série `EL-GEL-2024-1102` → `NF-100202`, garantia expirada → transbordo automático);
   - Atalhos rápidos (`Defeito na lavadora`, `Autorizada CEP 01310-200`, `Solicitar troca`, `Guardrail: fumaça`, `CEP sem cobertura`);
   - Expanda **Painel do Agente N1 (atributos `pv_*`)** e **Payload Lex V2** dentro do drawer para ver o contrato de contexto que chega ao **Agent Workspace (CCP v2)**.
2. **Auditar a Arquitetura & IaC:** Inspecione o template AWS SAM ([`infra/template.yaml`](infra/template.yaml)), os Contact Flows sanitizados ([`connect-flows/`](connect-flows/)), os **ADRs e revisão Well-Architected** ([`docs/04-decisoes-arquitetura-finops.md`](docs/04-decisoes-arquitetura-finops.md)) e as **evidências reais da AWS** ([`docs/03-testes-e-evidencias.md`](docs/03-testes-e-evidencias.md)).
3. **Validar localmente (30s):** Execute `make audit && make lint && make test` (51 testes, **97% de cobertura**, scanner Zero-Leak, validação de IaC/Flows/Dataset, Ruff, Mypy e teste de execução isolada do `.zip` da Lambda).

---

## 1. Arquitetura AWS da Solução & Paridade no Modo Simulação

![Arquitetura AWS EletroLar Pós-Venda](docs/assets/arquitetura-aws-connect.png)

### O que rodou na AWS vs. o que roda hoje no Modo Simulação

| Camada | Ambiente AWS Homologado (Evidências em `docs/evidencias/`) | Modo Simulação Ativo (Vercel & Local — Custo \$0) |
| :--- | :--- | :--- |
| **Canal & Interface** | Portal Vercel + Communications Widget oficial (`Chat` + `Voz WebRTC`) | Mesmo portal Vercel (`landing/`) + drawer com **Painel do Agente N1** e inspetor JSON Lex V2 |
| **Orquestração & NLU** | Amazon Connect Flows (`2019-10-30`) + Amazon Lex V2 (`pt_BR`, voz neural `Camila`) | Motor determinístico [`simulador/`](simulador/) gerando eventos no contrato oficial do Lex V2 e emulando `PV-Transbordo-N1` |
| **Fulfillment Serverless** | AWS Lambda Python 3.12 `arm64` (`PV-PosVendaFulfillment`) | **Mesmo código de produção** (`lambda/pos_venda_fulfillment/handler.py`) executado via Vercel Function [`api/chat.py`](api/chat.py) |
| **Persistência / Consulta** | Amazon DynamoDB Single-Table (`PV-AssistenciasGarantia`, `PAY_PER_REQUEST`) | Dataset embarcado `data/pos_venda_varejo.json` (`USE_DYNAMODB=false`, mesmo fallback resiliente da Lambda) |
| **Base de Conhecimento & Logs** | Amazon Q in Connect (`Wisdom` + Bucket S3) + CloudWatch Log Analytics | Artigos em [`knowledge-base/`](knowledge-base/), logs estruturados JSON sem PII e evidências reais em [`docs/evidencias/`](docs/evidencias/) |

---

## 2. Fluxo Conversacional & Sequência Omnichannel

```mermaid
sequenceDiagram
    autonumber
    actor Cliente as Cliente Varejo<br/>(Chat Online / Voz)
    participant Flow as Amazon Connect<br/>(PV-Entrada-Principal)
    participant Q as Amazon Q in Connect<br/>(Wisdom + Bucket S3 KB)
    participant Lex as Amazon Lex V2<br/>(pt_BR · Camila Neural)
    participant Lambda as AWS Lambda Python 3.12<br/>(PV-PosVendaFulfillment)
    participant DDB as Amazon DynamoDB<br/>(PV-AssistenciasGarantia)
    participant CCP as Agent Workspace / CCP v2<br/>(PV-Fila-Suporte-PosVenda-N1)

    Cliente->>Flow: Inicia atendimento (Communications Widget ou Voz 0800)
    Flow->>Flow: Habilita Logs, define Voz Camila Neural e Idioma pt-BR
    Flow->>Q: Inicializa sessão Amazon Q in Connect (com porta Error em contingência)
    Flow->>Lex: Invoca PV-EletroLar-Bot enviando atributos iniciais pv_*
    Lex->>Lambda: DialogCodeHook / FulfillmentCodeHook (intenção + slots)
    Lambda->>Lambda: Executa Guardrails (Risco Elétrico, Anti-Reparo Caseiro, Anti-Injection)
    alt Slot obrigatório pendente (Modelo, Série, NF, CEP ou Motivo)
        Lambda-->>Lex: ElicitSlot (solicita dado faltante com empatia)
        Lex-->>Cliente: Pergunta o dado pendente
        Cliente->>Lex: Informa dado solicitado
        Lex->>Lambda: Reenvia turno completo
    end
    Lambda->>DDB: Consulta NF / Garantia ou Assistência por Faixa de CEP / Cidade
    DDB-->>Lambda: Retorna status da garantia, elegibilidade CDC ou posto autorizado
    Lambda-->>Flow: Retorna protocolo PV-YYYYMMDD-XXXX e atributos pv_*
    alt Resolvido no Autoatendimento (pv_transbordo = FALSE)
        Flow-->>Cliente: Entrega protocolo, endereço/horário da autorizada e confirmação
    else Exige Intervenção Humana (pv_transbordo = TRUE)
        Flow->>CCP: Transfere via PV-Transbordo-N1 preservando histórico + atributos pv_*
        Q-->>CCP: Sugere manuais de troubleshooting e política CDC ao agente N1
    end
```

### Árvore de Decisão das 3 Jornadas + Guardrails e Transbordo

```mermaid
flowchart TD
    Inicio["Contato Recebido\nChat Online ou Voz pt-BR"] --> Guardrail{"Guardrail de Segurança\nFumaça, Choque, Fogo ou Gás?"}
    Guardrail -->|Sim - Emergência| Alerta["Orienta desligar tomada ou gás\npv_motivo_transbordo = ALERTA_SEGURANCA_ELETRICA"]
    Alerta --> FilaN1["PV-Fila-Suporte-PosVenda-N1\nAgent Workspace com Contexto pv_*"]

    Guardrail -->|Não| Lex{"Intenção Identificada\nAmazon Lex V2"}

    Lex -->|1 - AcionarGarantiaDefeito| ValidaNF{"Valida NF e Série\nno DynamoDB"}
    ValidaNF -->|Garantia ATIVA e Posto Local| GarantiaOK["Aciona Garantia Automaticamente\nProtocolo PV-YYYYMMDD-XXXX e Autorizada"]
    ValidaNF -->|Garantia EXPIRADA ou Sem Posto| FilaN1

    Lex -->|2 - LocalizarAssistenciaTecnica| BuscaCEP{"Busca Faixa de CEP\nou Cidade no DynamoDB"}
    BuscaCEP -->|Posto Encontrado| AstOK["Retorna Endereço, Telefone\ne Horário de Atendimento"]
    BuscaCEP -->|CEP Sem Cobertura Local| FilaN1

    Lex -->|3 - SolicitarTrocaDevolucao| ValidaCDC{"Compra em até 7 dias\nCDC Art. 49 ou Avaria?"}
    ValidaCDC -->|Elegível| TrocaOK["Cria Caso de Troca ou Devolução\nEnvia Protocolo no Chat Online"]
    ValidaCDC -->|Fora do Prazo| FilaN1

    Lex -->|4 - FalarComAtendente ou Fallback 2x| FilaN1
```

---

## 3. Destaques de Engenharia Cloud (Padrão Senior AWS)

- **IaC Declarativo & Least-Privilege ([`infra/template.yaml`](infra/template.yaml)):** Template AWS SAM provisionando DynamoDB Single-Table (`PAY_PER_REQUEST`, SSE, PITR parametrizável), S3 privado para Knowledge Base (Block Public Access + política `aws:SecureTransport: false` + lifecycle 30 dias), Lambda Python 3.12 em **AWS Graviton2 (`arm64`)** com X-Ray ativo, IAM restrito a `GetItem`/`Query`/`PutItem` no ARN exato da tabela (sem `Scan` nem `DeleteItem`), proteção contra *Confused Deputy* (`SourceAccount` + `SourceArn`) e alarmes CloudWatch de Erros e Latência p95.
- **Observabilidade & Resiliência ([`infra_aws.py`](lambda/pos_venda_fulfillment/infra_aws.py), [`handler.py`](lambda/pos_venda_fulfillment/handler.py)):** Cliente DynamoDB reutilizado em escopo de container *warm* (`lru_cache`), logs estruturados em JSON de linha única **livres de PII** correlacionados por `aws_request_id`, *fail-safe* na fronteira da Lambda (exceções inesperadas degradam para transbordo N1) e fallback gracioso para o dataset embarcado.
- **DevSecOps Zero-Leak & CI Rigoroso ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)):** Scanner próprio ([`verificar_segredos.py`](scripts/verificar_segredos.py), inclusive `--staged` no [`.pre-commit-config.yaml`](.pre-commit-config.yaml)), validação estrutural de Contact Flows (com integridade referencial de `NextAction`), Dataset e template SAM, `ruff`, `mypy`, `node --check`, gate de cobertura `>= 90%` (**97% atual**) e teste automatizado que extrai o `.zip` da Lambda em pasta isolada simulando `/var/task`.
- **Decisões Arquiteturais & FinOps ([`docs/04-decisoes-arquitetura-finops.md`](docs/04-decisoes-arquitetura-finops.md)):** 4 ADRs, revisão dos 6 pilares do **AWS Well-Architected Framework** e checklist honesto de *production readiness*.

---

## 4. Entregáveis Implementados (Matriz 1:1 com o Case 3)

| # | Requisito / Entregável do Estudo de Caso (Case 3) | Implementação Técnica no Repositório | Evidência Real (AWS) |
|---|---|---|---|
| **1** | **Cenário 1 — Defeito no produto:** Coleta **modelo**, **número de série** e **nota fiscal** e aciona o fluxo de garantia automaticamente. | Intenção `AcionarGarantiaDefeito` em [`lex/bot-export.json`](lex/bot-export.json), validação de NF/Série e OS em [`garantia_troca.py`](lambda/pos_venda_fulfillment/garantia_troca.py) e roteamento em [`handler.py`](lambda/pos_venda_fulfillment/handler.py). | [`01a`](docs/evidencias/01a-cenario1-defeito-pergunta-bot.png), [`01b`](docs/evidencias/01b-cenario1-garantia-acionada-protocolo.png), [`01c`](docs/evidencias/01c-cenario1-autorizada-vinculada.png) *(Protocolo `PV-20261119-1937`)* |
| **2** | **Cenário 2 — Localização de assistência técnica:** Consulta **DynamoDB** por **CEP ou cidade** e retorna endereço, telefone e horário. | Intenção `LocalizarAssistenciaTecnica`, busca por faixa de CEP/cidade em [`assistencia.py`](lambda/pos_venda_fulfillment/assistencia.py) e seed em [`seed_dynamodb.py`](scripts/seed_dynamodb.py). | [`02`](docs/evidencias/02-cenario2-assistencia-cep-cidade.png) *(BahiaTec EletroLar — Salvador/BA)* |
| **3** | **Cenário 3 — Troca / devolução:** Coleta dados, valida elegibilidade CDC (7 dias), cria caso e envia protocolo no chat. | Intenção `SolicitarTrocaDevolucao`, validação CDC + persistência de caso e protocolo `PV-YYYYMMDD-XXXX` em [`garantia_troca.py`](lambda/pos_venda_fulfillment/garantia_troca.py). | [`03`](docs/evidencias/03-cenario3-troca-devolucao-protocolo.png), [`03b`](docs/evidencias/03b-cenario3-troca-protocolo.png), [`03c`](docs/evidencias/03c-cenario3-contact-details-atributos.png) *(Protocolo `PV-20261119-9843`)* |
| **4** | **Cenário 4 — Transbordo com contexto preservado:** Agente recebe histórico completo e atributos `pv_*` no **Agent Workspace**. | Contact Flows [`PV-Entrada-Principal.json`](connect-flows/PV-Entrada-Principal.json) e [`PV-Transbordo-N1.json`](connect-flows/PV-Transbordo-N1.json) propagando `pv_*` para `PV-Fila-Suporte-PosVenda-N1`. | [`04a`](docs/evidencias/04a-cenario4-transbordo-chat-cliente.png), [`04b`](docs/evidencias/04b-cenario4-transbordo-chat-conectado.png), [`04c`](docs/evidencias/04c-cenario4-agent-workspace-ccp.png), [`04d`](docs/evidencias/04d-cenario4-contact-details-atributos-transbordo.png) |
| **5** | **Testes E2E, Logs & Pilares Complementares:** Amazon Q in Connect, Guardrails, IaC SAM, FinOps & Zero-Leak. | 51 testes em [`tests/`](tests/) (97% cobertura), KB [`knowledge-base/`](knowledge-base/), [`guardrails.py`](lambda/pos_venda_fulfillment/guardrails.py) e [`infra/template.yaml`](infra/template.yaml). | [`05`](docs/evidencias/05-amazon-q-knowledge-base.png) *(Amazon Q)* · [`06`](docs/evidencias/06-cloudwatch-logs-lambda.png) *(CloudWatch)* |

---

## 5. Estrutura do Repositório

```text
amazon-connect-pos-venda-case3/
├── .github/
│   ├── workflows/ci.yml                     # CI: Zero-Leak, Dataset, Flows, SAM IaC, Ruff, Mypy, JS, Pytest >= 90%
│   └── dependabot.yml                       # Atualizações semanais de segurança (GitHub Actions e pip)
├── .pre-commit-config.yaml                  # Hooks locais: Zero-Leak (--staged), validadores e Ruff
├── Makefile / pyproject.toml / pytest.ini   # Ergonomia de desenvolvimento, lint e tipagem
├── .env.example                             # Variáveis parametrizadas (SIMULATION_MODE=true por padrão)
├── SECURITY.md                              # Política DevSecOps Zero-Leak
├── vercel.json / package.json               # Deploy Vercel (headers CSP/HSTS + Function /api/chat + FinOps build)
├── api/
│   └── chat.py                              # Vercel Python Function do Modo Simulação (invoca a Lambda real)
├── simulador/                               # Emulador do Lex V2 + Contact Flow para pós-teardown (custo $0)
│   ├── nlu.py                               # Classificação determinística de intenções e extração de slots
│   ├── motor.py                             # Ciclo multi-turn (DialogCodeHook/FulfillmentCodeHook) + transbordo N1
│   └── adaptador_http.py                    # Validação HTTP (200/400/413) compartilhada entre Vercel e local
├── infra/
│   ├── template.yaml                        # AWS SAM: DynamoDB Single-Table, S3 KB, Lambda arm64, IAM, Alarmes
│   └── samconfig.toml                       # Configuração parametrizada do SAM CLI (sem Account IDs)
├── lambda/
│   └── pos_venda_fulfillment/               # Backend Serverless de produção (Python 3.12)
│       ├── handler.py                       # Entrypoint Lex V2 + logs estruturados JSON sem PII + fail-safe
│       ├── infra_aws.py                     # Cache de recurso DynamoDB (warm container) e logger estruturado
│       ├── assistencia.py                   # Busca por faixa de CEP/cidade (DynamoDB + fallback JSON embarcado)
│       ├── garantia_troca.py                # Garantia automática, troca CDC 7 dias e protocolo PV-YYYYMMDD-XXXX
│       ├── guardrails.py                    # Risco elétrico/gás, anti-reparo caseiro e anti-prompt injection
│       └── respostas.py                     # Templates empáticos para Chat Online e Voz Neural (Camila)
├── connect-flows/                           # Contact Flows (schema 2019-10-30, sanitizados)
├── lex/                                     # Export sanitizado do bot PV-EletroLar-Bot e slot types
├── data/pos_venda_varejo.json               # Dataset fictício (12 Assistências + 10 NFs com casos de borda)
├── knowledge-base/                          # Artigos técnicos e política CDC para o Amazon Q in Connect
├── landing/                                 # Portal Web Bento Box UI acessível + Painel do Agente N1 no chat
├── scripts/                                 # Zero-Leak, validadores (dataset/flows/iac), SAM/Lex/DynamoDB, lab local
├── tests/                                   # 51 testes (unitários, E2E, simulador, DynamoDB fallback, pacote ZIP)
└── docs/                                    # Arquitetura, passo a passo AWS, caderno E2E, ADRs/Well-Architected e 13 prints
```

---

## 6. Como Executar Localmente (Modo Simulação — Sem Conta AWS)

### Pré-requisitos
- Python 3.12+ (Node.js 22+ opcional para verificação de sintaxe JS)

```bash
# 1. Clonar, criar ambiente virtual e instalar dependências de desenvolvimento
git clone https://github.com/caiocesarti/amazon-connect-pos-vendas-case3.git
cd amazon-connect-pos-vendas-case3
python -m venv .venv
# Windows: .venv\Scripts\activate | Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt

# 2. Rodar toda a suíte de auditoria, qualidade e testes (mesmos passos do CI)
python scripts/verificar_segredos.py
python scripts/validar_dataset.py
python scripts/validar_flows.py
python scripts/validar_iac.py
python -m ruff check .
python -m mypy lambda/pos_venda_fulfillment simulador api --ignore-missing-imports
python -m pytest --cov=lambda/pos_venda_fulfillment --cov=simulador --cov-report=term-missing

# 3. Subir o Portal Web + Simulador conectado à Lambda real
python scripts/servir_local.py --porta 8080
```

Acesse **[http://localhost:8080](http://localhost:8080)** e teste tanto o chat interativo (`POST /api/chat`) quanto chamadas diretas no formato bruto do Amazon Lex V2 (`POST /api/lex`).

### Opcional — Como Recriar o Ambiente Real na AWS

Caso queira subir novamente a stack em uma conta AWS própria:
1. Provisione DynamoDB, S3 KB, Lambda `arm64`, IAM e alarmes via **AWS SAM**:
   ```bash
   sam build --template-file infra/template.yaml
   sam deploy --config-file infra/samconfig.toml --guided
   ```
2. Popule a tabela e crie o bot Lex V2 automaticamente:
   ```bash
   python scripts/seed_dynamodb.py --table PV-AssistenciasGarantia --region us-west-2
   python scripts/provisionar_lex_v2.py --region us-west-2
   ```
3. Siga os passos do Amazon Connect, Amazon Q in Connect e widget em **[docs/02-passo-a-passo.md](docs/02-passo-a-passo.md)** (ao encerrar, execute `sam delete` e exclua a instância do Connect para manter custo \$0).

---

## 7. Evidências do Laboratório Homologado na AWS

> Caderno completo de testes, transcrições reais e auditoria de atributos em **[docs/03-testes-e-evidencias.md](docs/03-testes-e-evidencias.md)**:

| Cenário 1 — Defeito & Garantia Automática (`NF-100201`) | Cenário 2 — Assistência por Cidade (`Salvador/BA`) |
| :---: | :---: |
| ![Cenário 1](docs/evidencias/01b-cenario1-garantia-acionada-protocolo.png) | ![Cenário 2](docs/evidencias/02-cenario2-assistencia-cep-cidade.png) |

| Cenário 3 — Troca CDC 7 Dias (`NF-100203`) | Cenário 4 — Transbordo no Agent Workspace (`CCP v2`) |
| :---: | :---: |
| ![Cenário 3](docs/evidencias/03b-cenario3-troca-protocolo.png) | ![Cenário 4 CCP](docs/evidencias/04c-cenario4-agent-workspace-ccp.png) |

| Cenário 4 — Preservação de Contexto (`User Defined Attributes`) | CloudWatch Log Analytics — Execuções Serverless |
| :---: | :---: |
| ![Atributos pv_*](docs/evidencias/04d-cenario4-contact-details-atributos-transbordo.png) | ![CloudWatch Logs](docs/evidencias/06-cloudwatch-logs-lambda.png) |

---

## 8. Documentação Técnica

- **[docs/01-arquitetura.md](docs/01-arquitetura.md)** — Modelagem Single-Table DynamoDB (`PV-AssistenciasGarantia`), contrato de atributos `pv_*` e guardrails.
- **[docs/02-passo-a-passo.md](docs/02-passo-a-passo.md)** — Guia bottom-up de implantação na AWS e Vercel.
- **[docs/03-testes-e-evidencias.md](docs/03-testes-e-evidencias.md)** — Matriz E2E (`CT-01` a `CT-08`), transcrições reais e queries do CloudWatch Logs Insights.
- **[docs/04-decisoes-arquitetura-finops.md](docs/04-decisoes-arquitetura-finops.md)** — Architecture Decision Records (ADRs), revisão Well-Architected (6 pilares) e gaps para produção.
- **[SECURITY.md](SECURITY.md)** — Política DevSecOps Zero-Leak e pre-commit hooks.

---

## 9. Licença

Distribuído sob a licença [MIT](LICENSE).
