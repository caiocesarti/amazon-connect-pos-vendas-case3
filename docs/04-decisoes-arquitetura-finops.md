# 04 — Decisões Arquiteturais (ADRs), Well-Architected & Governança FinOps

Este documento registra os *trade-offs* técnicos assumidos neste laboratório, o alinhamento com os 6 pilares do **AWS Well-Architected Framework**, a estratégia de **teardown pós-homologação com Modo Simulação fiel**, e o que seria necessário para evoluir o protótipo a uma operação produtiva corporativa.

---

## 1. Architecture Decision Records (ADRs)

### ADR-01 — DynamoDB Single-Table (`PAY_PER_REQUEST`) vs. Múltiplas Tabelas / RDS
- **Contexto:** O fulfillment precisa consultar três entidades distintas em baixa latência durante turnos de chat e voz: **Assistências Técnicas por faixa de CEP/cidade**, **Notas Fiscais/Garantias** e **Casos/Protocolos gerados**.
- **Decisão:** Adotar **Single-Table Design** (`PV-AssistenciasGarantia`) em modo `PAY_PER_REQUEST` com `pk`/`sk` compostos (`ASSISTENCIA` / `CEP#...`, `NF#...` / `PRODUTO#...`, `CASO#...` / `NF#...`).
- **Trade-offs:**
  - *Pró:* Custo zero em ociosidade (FinOps), provisionamento mínimo, latência de dígito único em `GetItem`/`Query` e IAM restrito a uma única tabela (`GetItem`, `Query`, `PutItem` — sem `Scan` nem `DeleteItem`).
  - *Contra:* Consultas analíticas ad-hoc ou filtros por cidade/CEP exigem modelagem cuidadosa ou um GSI adicional em escala (com 12 unidades o `Query` na partição `ASSISTENCIA` retorna < 20 KB; em uma rede com milhares de postos, adicionaria-se um GSI por `uf#cidade` ou prefixo de 3 dígitos do CEP).

### ADR-02 — Modo Simulação pós-teardown rodando a mesma Lambda de produção
- **Contexto:** Manter uma instância do Amazon Connect, Lex V2, Amazon Q in Connect e widget público ativos após o encerramento do laboratório traz risco de custo contínuo ou abuso automatizado na conta pessoal da AWS. Por outro lado, um repositório com chat "mockado" com respostas fixas no JavaScript não comprova a engenharia do backend.
- **Decisão:** Executar o **teardown completo dos recursos AWS** preservando as 13 evidências reais sanitizadas em [`docs/evidencias/`](evidencias/), e manter o portal na Vercel conectado a uma **Vercel Python Function (`api/chat.py`)** que gera eventos no contrato oficial do Amazon Lex V2 (`simulador/`) e invoca o **mesmo `lambda_handler` de produção** (`lambda/pos_venda_fulfillment/handler.py`) com `USE_DYNAMODB=false` (dataset embarcado) + **Painel do Agente N1** mostrando em tempo real os atributos `pv_*` e o payload Lex V2.
- **Trade-offs:**
  - *Pró:* **Custo recorrente \$0**, experiência interativa imediata para recrutadores (inclusive multi-turn `ElicitSlot`, casos de borda e guardrails), e inspeção transparente do contrato `pv_*` e dos envelopes Lex V2.
  - *Contra:* O NLU do simulador (`simulador/nlu.py`) é baseado em regras determinísticas em vez do modelo estatístico do Amazon Lex V2, e o canal de voz WebRTC (Amazon Polly Camila) fica documentado via Contact Flows e evidências em vez de ativo ao vivo.

### ADR-03 — Guardrails determinísticos na borda da Lambda
- **Contexto:** Relatos de emergência doméstica (*fumaça, cheiro de queimado, choque elétrico, vazamento de gás*), pedidos de reparo caseiro perigoso (ex.: abrir capacitor de micro-ondas) e tentativas de *prompt injection* não podem depender apenas de um LLM ou do fluxo padrão de coleta de slots.
- **Decisão:** Avaliar `guardrails.py` **antes** de qualquer elicitação de slot ou consulta externa, no início do `lambda_handler`. Em risco elétrico, interrompe imediatamente, orienta o desligamento seguro, gera protocolo prioritário e sinaliza `pv_transbordo = "TRUE"` (`ALERTA_SEGURANCA_ELETRICA`).
- **Trade-offs:**
  - *Pró:* Latência sub-milissegundo, previsibilidade auditável (100% de cobertura de testes em `guardrails.py`) e proteção de segurança física do cliente.
  - *Contra:* Expressões idiomáticas muito incomuns podem exigir expansão periódica do conjunto de padrões ou combinação futura com Amazon Bedrock Guardrails.

### ADR-04 — Governança Zero-Leak e FinOps no Pipeline
- **Contexto:** Portfólios públicos de Amazon Connect frequentemente vazam Account IDs em Contact Flows exportados ou expõem o `snippetId` do Communications Widget.
- **Decisão:** Adotar placeholders padronizados (`000000000000`, `<INSTANCE_ALIAS>`, `<WIDGET_SNIPPET_ID>`), scanner automatizado (`scripts/verificar_segredos.py`, inclusive `--staged` para pre-commit), injeção do widget apenas em build com guarda `SIMULATION_MODE=true` + bloqueio de `navigator.webdriver` + limite de mensagens em `localStorage`.

---

## 2. Revisão AWS Well-Architected Framework (6 Pilares)

| Pilar | Controles Implementados no Repositório | Evidência no Código / IaC |
| :--- | :--- | :--- |
| **Operational Excellence** | IaC declarativo (`infra/template.yaml`), logs estruturados em JSON sem PII correlacionados por `aws_request_id`, alarmes CloudWatch (Erros e Latência p95), pipeline CI automatizado com validação de IaC, Flows, Dataset, Ruff, Mypy e Pytest. | [`infra/template.yaml`](../infra/template.yaml), [`infra_aws.py`](../lambda/pos_venda_fulfillment/infra_aws.py), [`.github/workflows/ci.yml`](../.github/workflows/ci.yml) |
| **Security** | IAM *least-privilege* na Lambda (`GetItem`, `Query`, `PutItem` restritos ao ARN da tabela), proteção *Confused Deputy* (`SourceAccount` + `SourceArn`) na `AWS::Lambda::Permission`, S3 com *Block Public Access* + TLS obrigatório (`aws:SecureTransport: false`), headers CSP/HSTS/Permissions-Policy na Vercel, Zero-Leak scanner no CI e guardrails anti-injection. | [`infra/template.yaml`](../infra/template.yaml), [`vercel.json`](../vercel.json), [`SECURITY.md`](../SECURITY.md), [`guardrails.py`](../lambda/pos_venda_fulfillment/guardrails.py) |
| **Reliability** | *Fail-safe* no `lambda_handler` (exceções inesperadas degradam para transbordo N1 com `ERRO_INTERNO_FULFILLMENT`), fallback resiliente para o dataset embarcado caso o DynamoDB falhe, protocolos determinísticos idempotentes (SHA-256), porta `Error` em contingência no bloco `CreateWisdomSession` do Contact Flow. | [`handler.py`](../lambda/pos_venda_fulfillment/handler.py), [`garantia_troca.py`](../lambda/pos_venda_fulfillment/garantia_troca.py), [`PV-Entrada-Principal.json`](../connect-flows/PV-Entrada-Principal.json) |
| **Performance Efficiency** | Cliente/recurso DynamoDB inicializado uma única vez por ambiente de execução (`lru_cache`) para reuso em containers *warm*, arquitetura `arm64` (Graviton2) na Lambda, Single-Table sem joins, alarme de latência p95 alinhado ao orçamento de voz do Lex V2. | [`infra_aws.py`](../lambda/pos_venda_fulfillment/infra_aws.py), [`infra/template.yaml`](../infra/template.yaml) |
| **Cost Optimization (FinOps)** | DynamoDB `PAY_PER_REQUEST`, retenção explícita de 14 dias no CloudWatch Logs, lifecycle de 30 dias para versões antigas no S3, PITR parametrizável, proteção anti-bot no widget e **teardown completo da conta AWS** com Modo Simulação de custo \$0 na Vercel. | [`infra/template.yaml`](../infra/template.yaml), [`injetar_widget.js`](../scripts/injetar_widget.js), [`api/chat.py`](../api/chat.py) |
| **Sustainability** | Computação 100% serverless (sem instâncias ociosas 24/7), runtime Python 3.12 em AWS Graviton2 (`arm64` — menor consumo energético por invocação) e desprovisionamento imediato pós-laboratório. | [`infra/template.yaml`](../infra/template.yaml) |

---

## 3. Gaps Conhecidos para Produção Real (Visão Staff Engineer)

Este projeto é intencionalmente escopado como laboratório de portfólio. Antes de colocar uma central equivalente em produção para um grande varejista, o roadmap de hardening incluiria:

1. **Identidade & Autenticação:** Verificação do cliente (OTP via SMS/WhatsApp ou JWT autenticado no Communications Widget) antes de expor dados sensíveis de Nota Fiscal ou agendar coleta reversa.
2. **Persistência & Integração ERP/SEFAZ:** Substituir escrita síncrona direta de casos por publicação assíncrona em **Amazon EventBridge / SQS com DLQ**, desacoplando o tempo de resposta conversacional de ERPs legados e garantindo entrega *at-least-once*.
3. **Escalabilidade da Busca Geográfica:** Criar GSI por prefixo de CEP (`cep_prefixo_3`) ou `uf#cidade` no DynamoDB (ou Amazon Location Service) quando a rede passar de dezenas para milhares de assistências técnicas.
4. **Criptografia e Compliance LGPD:** Chaves gerenciadas no **AWS KMS (CMK)** com rotação anual, TTL automático para registros temporários de caso e mascaramento explícito de dados pessoais nas transcrições do Amazon Connect (Contact Lens Redaction).
5. **Rate Limiting na Borda:** AWS WAF no endpoint de inicialização do widget (e rate-limiting distribuído na Vercel caso `/api/chat` receba tráfego elevado).
6. **Provisionamento 100% IaC do Connect:** Orquestrar filas, horários de operação, prompts e Contact Flows via Terraform (`aws_connect_*`) ou CloudFormation em múltiplos ambientes (`dev`/`staging`/`prod`) com pipeline de promoção controlada.
