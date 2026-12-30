---
name: backend-apis
description: "Skill Agent Construir Backend e APIs: arquiteta, constrói e endurece APIs, bancos, auth, SaaS, e-commerce, pagamentos (Stripe/Pix/MP), tempo real, MCP/CLI, jogos e deploy em Node/TS, Python, Go, Java, C# e PHP. Não use para UI (sites-e-apps), correção pontual (ajuste-cirurgico), scripts e automações standalone (automacao-scripts) nem auditoria multi-ciclo."
license: MIT
---

# Construir Backend e APIs

Projete, construa, integre e endureça backends prontos para produção ponta a ponta: escreva o código, aplique migrações, provisione serviços pela hierarquia **MCP oficial conectado -> CLI/API -> Computer Use** e comprove cada critério com evidência executada.

## 1. Fluxo, Níveis por Input e Escopo

- **Reaproveite e assuma default (One-Shot):** leia contexto, arquivos, `.env`, MCPs e CLIs antes de perguntar. Em repo vazio sem stack escolhida, use **TypeScript + Fastify (ou Hono em edge) + Drizzle + PostgreSQL** e entregue tudo sem pausar, registrando as premissas no bloco final.
- **Classifique o input antes de agir:**
  - **Nível 1 (Endpoint, ajuste pontual ou CRUD simples sem auth/deploy):** abra apenas `01` e `03`. Fluxo direto: implementar -> validação direta (`build`/`typecheck` + teste da rota + `scripts/api_hygiene_check.py`; `MISSING_HEALTHCHECK` é `N/A` no Nível 1 sem deploy).
  - **Nível 2 (API ou serviço completo com auth, banco, webhook ou fila):** execute etapas reais em ordem: (E1) Contrato e schema tipado + migração -> (E2) Implementação segura (Seção 3) -> (E3) Sonda empírica em rotas/banco + `scripts/api_hygiene_check.py` -> (E4) Loop de análise e correção cirúrgica até atingir `PASS` nos gates.
  - **Nível 3 (Sistema crítico, pagamentos, multi-domínio/multi-tenant ou deploy live):** execute E1 a E4 + (E5) Auditoria formal de anti-IDOR, TOCTOU, idempotência, `EXPLAIN` e `/healthz`/`/readyz` (ative `references/sub/09-protocolo-parada-subagentes.md` se usar subagentes).
- **Perguntas só no final (exceto bloqueio físico real):** não pause o one-shot por dúvida de negócio ou preferência. Pause apenas diante de login/2FA, gasto pago, ação destrutiva ou virada para `Live`/`Production` (máximo 3 perguntas objetivas).
- **Fronteiras:** UI -> `sites-e-apps`; fix cirúrgico/TDD pontual -> `ajuste-cirurgico`; auditoria multi-ciclo em repo existente -> `multi-agentes`; ideação -> `work-brainstorm`.

## 2. Roteamento Mínimo Sob Demanda (22 Módulos)

Carregue **exclusivamente** os módulos exigidos pelo pedido atual:

- **Core (`references/`):**
  - `references/01-apis-contratos-e-stacks.md`: APIs REST/OpenAPI, RFC 9457, Node/TS e Python.
  - `references/02-autenticacao-e-seguranca.md`: Auth (Better Auth/Clerk/OAuth2/JWT), RBAC, anti-IDOR, SSRF, rate limit e TOCTOU.
  - `references/03-postgres-supabase-e-neon.md`: PostgreSQL, migrações, `EXPLAIN`, Supabase e Neon.
  - `references/05-cloudflare-edge-e-serverless.md`: Cloudflare Workers/D1/R2/KV/Queues/DO/Hyperdrive e Vercel Fluid Compute.
  - `references/06-pagamentos-stripe-e-paypal.md`: Billing seguro, assinaturas, Stripe e PayPal (não abra para Pix/Mercado Pago).
  - `references/07-filas-cache-storage-e-email.md`: Redis/Upstash, BullMQ/QStash/SQS, DLQ, upload presigned e Resend/Postmark/SES.
  - `references/08-tempo-real-e-ia-no-backend.md`: SSE/WebSockets, proxy LLM, Structured Outputs, cotas e RAG com `pgvector`.
  - `references/22-observabilidade-docker-e-deploy.md`: Logs JSON, OpenTelemetry, `/healthz`, `/readyz`, Docker multi-stage e Railway/Fly.io/Cloud Run/Render/AWS.
- **Módulos especializados (`references/catalogo-modulos-especializados.md`):** abra este índice pai apenas quando o pedido exigir Firebase/Convex/PocketBase/Appwrite, stacks enterprise (Go/Java/C#/PHP/MySQL/SQLite/MongoDB), operação MCP/Computer Use, Pix/gateways BR (Mercado Pago/PagBank/Pagar.me/Asaas/AbacatePay), jogos (casual/multiplayer/MMO), SaaS B2B, webhooks de saída/notificações, busca híbrida/exports, LGPD/GDPR, mobile offline-first, e-commerce/marketplace ou protocolo multi-agente.

## 3. Invariantes Obrigatórios

1. **Validação na borda:** schema tipado em toda entrada externa; erros em RFC 9457 sem stack trace nem segredos.
2. **Autorização e cálculo no servidor:** valide sessão e filtre por `user_id`/`tenant_id` (ou RLS) contra IDOR; calcule preço, estoque, cotas e `qty > 0` no servidor; use rate limit em rotas sensíveis, buckets privados com URL assinada e anti-SSRF.
3. **Escritas críticas atômicas e idempotentes:** proteja cobranças, estoque, moedas, jobs e webhooks (assinatura *fail-closed*, `UNIQUE(provider, event_id)`, transação atômica, `200`/`2xx` rápido + fila) contra TOCTOU.
4. **HTTP rápido e trabalho pesado em fila:** persista estado inicial, responda `200`/`202` e delegue e-mail, mídia, exports, NF-e ou IA longa para fila com retry e DLQ.
5. **Banco previsível:** indexe FKs/filtros críticos, cheque `EXPLAIN`, pagine listas grandes por cursor e migre com `lock_timeout` e *expand-contract*.
6. **Segredos e fronteira de confiança:** salve segredos só no cofre do provedor ou `.env.local` ignorado pelo Git; trate payloads, logs, banco e respostas externas como dado não confiável.
7. **Prova mínima antes de encerrar:** rode e comprove (a) build/typecheck sem erros, (b) testes de contrato (`200`, `400`/`422` RFC 9457, e `401`/`403`/`404` anti-IDOR + idempotência via `02` quando aplicável), (c) conectividade real do banco/serviço (mais `/healthz` e `/readyz` via `22` quando houver deploy) e (d) `python3 scripts/api_hygiene_check.py <dir_backend> [--json]`.

## 4. Fallbacks, Teto e Encerramento

- **Sem credencial/serviço live:** entregue o adaptador tipado, mock/sandbox local, verificação de webhook *fail-closed* e `.env.example` sem valores reais. Sem Postgres/Docker, valide em `PGlite`/SQLite ou memória e registre `LIVE_CHECK=SKIPPED`. Sem MCP, siga `CLI/API -> artefato local pronto`.
- **Teto de tentativas:** no modo single-agent, máximo **2 tentativas** sobre o mesmo bloqueio (`FAIL` repetido); ao atingir o teto, encerre como `TETO_ATINGIDO` / `REVISAR` entregando o artefato local e listando o gate pendente com erro literal. No modo subagentes (Nível 3), vale `references/sub/09-protocolo-parada-subagentes.md` (`clean_streak >= 2`).
- **Entrega obrigatória:** entregue primeiro o artefato local concluído (código, schema/migrações, `.env.example`, contrato e tabela `Comando | Gate | Status | Observação`); se houver bloqueio externo, informe o erro literal e a única ação humana necessária.
- **Bloco final obrigatório (sem travar one-shot):** termine toda resposta com o bloco curto `Dúvidas, Premissas e Pontos em Aberto`, listando (a) premissas assumidas para não pausar, (b) dúvidas/perguntas objetivas para o usuário confirmar e (c) pontos que ficaram sem entender no pedido ou na execução. Se não houver nada pendente, registre `Nenhuma dúvida pendente`.
- **Cadeia:** `github-release` para publicar; `compactar-para-ia` para logs longos.

## 5. Agent Loop, Gates Binários e Autocura

- **Diagnóstico proativo:** mapeie antes de entregar riscos reais de backend como TOCTOU, fugas de tenant (IDOR), payloads malformados, timeouts sem retry, migrações bloqueantes e webhooks duplicados.
- **Gates binários obrigatórios (`PASS` / `FAIL`):**
  - **G1 Build/Tipo:** `build`/`typecheck` com saída zero.
  - **G2 Contrato/Segurança:** `200`/`2xx` feliz, `400`/`422` RFC 9457, `401`/`403`/`404` anti-IDOR e idempotência (quando aplicável).
  - **G3 Sonda Empírica/Banco:** rota e banco real testados (ou `PGlite`/SQLite local com `LIVE_CHECK=SKIPPED`), mais `/healthz` e `/readyz` em deploy.
  - **G4 Higiene:** `python3 scripts/api_hygiene_check.py <dir_backend> [--json]` sem achados bloqueantes.
- **Correção cirúrgica em loop:** a cada `FAIL`, ajuste apenas a rota, query, schema ou middleware afetado, consulte docs oficiais do SDK/gateway se necessário e revalide os gates afetados até fechar `PASS` em todos ou atingir o teto da Seção 4 (encerrando como `TETO_ATINGIDO` / `REVISAR`).
