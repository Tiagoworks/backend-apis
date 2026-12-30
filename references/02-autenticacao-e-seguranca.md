# Autenticação Moderna, Segurança e Resiliência

## 1. Provedores e Arquitetura de Autenticação

- **Better Auth (self-hosted open-source):** escolha preferencial quando você precisa de controle total sobre dados de identidade, custos previsíveis e conformidade. Persiste usuários, contas, sessões e organizações diretamente no seu PostgreSQL (via Drizzle, Prisma ou Kysely). Configure `secondaryStorage` em **Redis** para leitura rápida de sessão e controle de rate limit sem sobrecarregar o banco principal.
- **Clerk (auth gerenciada):** ideal quando o time quer UI pronta (login, MFA, gestão de organizações) e menor manutenção operacional. Emita JWT com template customizado contendo `sub` e `org_id`; valide a assinatura via JWKS no backend (injetando `sub` e `org_id` via `SET LOCAL` na transação do PostgreSQL) ou na camada PostgREST/Supabase/Neon Authorize antes de expor claims nas políticas de **RLS**, pois o PostgreSQL não valida assinaturas JWT nativamente.
- **OAuth2 com PKCE:** obrigatório em SPAs, apps mobile e clientes públicos usando `code_challenge_method=S256`. Valide `state` (anti-CSRF) e `nonce` (em OpenID Connect) no callback, e armazene `code_verifier` em cookie `HttpOnly` de vida curta.
- **Magic Link:** gere token aleatório criptográfico de 256 bits, salve apenas o hash SHA-256 no banco, aplique expiração curta (10 a 15 minutos) e invalide imediatamente após o primeiro uso. Para impedir que scanners de e-mail (prefetch `GET` como Safe Links) consumam o link antes do usuário, faça o `GET` apenas renderizar uma tela de confirmação e consuma/invalide o token somente via ação explícita em `POST`. Proteja o endpoint de envio contra enumeração de contas retornando resposta genérica.
- **Passkeys (WebAuthn/FIDO2):** adote como método principal ou segundo fator resistente a phishing. Gere `challenge` único por tentativa com TTL curto no servidor, valide `origin`, `rpId` e contador de assinatura para detectar clonagem.

## 2. Sessões, Tokens, Senhas e Reset Seguro

- **Cookies de sessão em web apps:** prefira cookie com `HttpOnly; Secure; SameSite=Lax; Path=/` (e prefixo `__Host-` em produção HTTPS). Nunca armazene tokens de sessão, refresh tokens ou flags de plano (`localStorage.setItem("premium", "true")`) no navegador, pois qualquer XSS ou F12 compromete a sessão ou desbloqueia acesso pago.
- **JWT de curta duração em APIs/mobile:** emita access token com TTL de 5 a 15 minutos assinado com `EdDSA` ou `RS256` (chave pública publicada via JWKS). Valide sempre `iss`, `aud`, `exp`, `nbf` e fixe explicitamente a lista de algoritmos aceitos (bloqueando `alg: none`).
- **Rotação de refresh token com detecção de reuso:** persista apenas o hash do refresh token vinculado a `family_id`, `user_id` e status (`active`, `rotated`, `revoked`).
  1. Ao renovar, emita novo par e marque o refresh token anterior como `rotated`.
  2. Se um token já marcado como `rotated` for reapresentado, considere a sessão comprometida e revogue imediatamente toda a `family_id`.
- **Hashing de senhas com Argon2id:** use sempre **Argon2id** (ex.: `memoryCost >= 64 MiB`, `timeCost >= 3`, `parallelism = 1` calibrado para ~200 ms no servidor) com salt aleatório único por senha. Proíba MD5, SHA-256 puro e `bcrypt` sem controle do limite de 72 bytes.
- **Redefinição de senha (anti-Host Header Poisoning):**
  1. Monte o link de reset exclusivamente com **`SITE_URL` fixo do `.env`** (nunca use `req.headers.host` ou `X-Forwarded-Host`, que permitem redirecionar o token para o domínio de um atacante).
  2. Use token criptograficamente aleatório longo (256 bits), **uso único** e TTL curto (15 min), armazenando apenas o hash.
  3. Ao trocar a senha, invalide todas as sessões ativas e **notifique o dono da conta por e-mail** (sem incluir a senha).

## 3. Autorização e Prevenção de Vulnerabilidades

- **Anti-IDOR / BOLA:** toda operação sobre recurso privado deve filtrar pelo `user_id` e `tenant_id` extraídos da sessão verificada no servidor, nunca por identificadores recebidos no body, query ou header customizado. Mantenha semântica consistente de status: `401` quando não autenticado, `403` quando autenticado sem permissão RBAC dentro do próprio tenant e `404` quando o recurso pertence a outro tenant ou não existe (evitando confirmar existência).
- **Anti-Mass Assignment e Entitlements no Servidor:** nunca repasse `req.body` direto para o ORM/banco; valide com schema explícito (allowlist de campos graváveis) para bloquear injeção de `role: "admin"`, `is_verified` ou `plan` em cadastro/perfil. Verificações de plano pago/admin ocorrem sempre no servidor (com **2FA obrigatório** e log de toda ação administrativa).
- **RBAC e isolamento multi-tenant:** modele papéis por organização (`owner`, `admin`, `member`, `viewer`) e verifique permissões explícitas no caso de uso. Combine autorização na camada de aplicação com **RLS** no PostgreSQL (obrigatório em todas as tabelas Supabase) como defesa em profundidade.
- **Prevenção de SQL Injection:** use exclusivamente queries parametrizadas ou query builders/ORMs tipados. Para ordenação ou filtros dinâmicos (`ORDER BY`), mapeie a entrada contra uma allowlist fixa de colunas e direções (`asc`/`desc`), nunca interpole strings.
- **Prevenção de SSRF e DNS rebinding:** em webhooks de saída, importação de URLs ou pré-visualização de links, permita apenas `http`/`https`, bloqueie faixas privadas, reservadas, loopback, CGNAT, link-local, metadata cloud e IPv4 mapeado em IPv6 (`0.0.0.0/8`, `127.0.0.0/8`, `10.0.0.0/8`, `100.64.0.0/10`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.0.0/16`, `::1`, `fc00::/7`, `fe80::/10`, `::ffff:0:0/96`, extraindo o IPv4 interno antes de validar), conecte diretamente ao IP validado (DNS pinning ou hook customizado de `lookup`) e desative redirecionamentos automáticos ou revalide cada salto.
- **Proteção contra TOCTOU (`check-then-act`):** elimine o padrão inseguro de consultar com `SELECT` para depois decidir um `UPDATE`/`INSERT` fora de controle atômico:

```sql
-- Seguro contra TOCTOU (para carteiras financeiras/marketplace, combine com o ledger de partidas dobradas de sub/20)
UPDATE wallets
SET balance_cents = balance_cents - $1
WHERE id = $2
  AND tenant_id = $3
  AND balance_cents >= $1
RETURNING balance_cents;
```

- **Constraints, locks e higiene de dependências (anti-Slopsquatting):** use `UNIQUE` no banco para unicidade de e-mail, slug, cupom e `Idempotency-Key` (tratando erro `23505`), e `SELECT ... FOR UPDATE` para coordenação multi-linha. Antes de instalar qualquer pacote sugerido por IA, confirme existência, idade/downloads e repositório oficial (anti-slopsquatting); remova pacotes sem uso e rode auditoria (`npm audit`/equivalente) no CI.

## 4. Resiliência, Rate Limiting Real e Proteção de Bordas

- **Rate limiting anti-força bruta real:** aplique sliding window ou token bucket em Redis com **check+increment atômico** (`INCR`/Lua script no Redis ou `UPDATE ... RETURNING` no Postgres) para bloquear rajadas paralelas (TOCTOU de 20 a 30 requisições simultâneas).
  - Limite **por conta alvo** (não só por IP), agrupe IPv6 por prefixo **`/64`** e leia IP **somente de proxy confiável** (impede spoof de `X-Forwarded-For`).
  - Em **OTP de 6 dígitos**, vincule o contador ao código (invalide após **5 erros**), aplique TTL curto (minutos) e limite quantos novos códigos podem ser solicitados (evita reset por reenvio).
  - Aplique rate limit também em **envio de e-mail e rotas caras/IA**, retornando `429 Too Many Requests` com `Retry-After`.
- **Timeouts, circuit breaker e retries seguros:** defina timeout de conexão e de leitura em todo cliente HTTP (`fetch`/`httpx`), pool de banco e fila. Aplique retry com backoff exponencial e jitter apenas em operações idempotentes (`502`, `503`, `504`, timeout) e proteja dependências instáveis com circuit breaker.
- **Higiene de produção, arquivos expostos e headers:** desative modo debug em produção (retorne erro genérico com `request_id`, nunca stack trace ou SQL), garanta `404` para arquivos sensíveis públicos (`.env.backup`, `db-dump.sql`, `.git/config`), nunca exponha chaves/service_role no bundle do cliente, valide assinaturas HMAC em webhooks com `timingSafeEqual` e envie `Content-Security-Policy`, `Strict-Transport-Security`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff` e `Cache-Control: no-store` em respostas autenticadas.

## 5. Segurança de Rotas e Agentes de IA (OWASP LLM Top 10)

- **Consumo e custo limitados:** imponha rate limit e teto de tokens/custo por usuário e tenant em toda rota de LLM para impedir explosão de fatura (Unbounded Consumption).
- **Zero segredos no prompt e anti-prompt injection:** nunca embuta senhas, chaves ou segredos no system prompt; trate conteúdo externo (documentos, páginas, inputs de usuário) como dado não confiável separado das instruções.
- **Saída filtrada e menor privilégio (anti-Excessive Agency):** nunca execute diretamente output de LLM como shell, SQL ou HTML sem validação/sanitização estrita; exija confirmação humana explícita antes de ações destrutivas, financeiras ou envios externos.
- **Isolamento no RAG/memória:** filtre buscas vetoriais e memória persistente pelo `tenant_id`/`user_id` da sessão para impedir vazamento cruzado de PII entre clientes.

## Checklist Mínimo

- [ ] Senhas em Argon2id, cookies `HttpOnly; Secure; SameSite=Lax`, reset via `SITE_URL` fixo (TTL curto, uso único, aviso por e-mail) e sessões com rotação/revogação no servidor.
- [ ] Toda rota autenticada filtra por `user_id`/`tenant_id` no servidor (testada com `401` e `403`/`404` anti-IDOR), com allowlist anti-mass assignment e RLS ativo.
- [ ] Rate limit atômico (por conta + IPv6 `/64` + OTP 5 erros + rotas de e-mail/IA), debug desligado em produção, headers de segurança ativos e URLs externas bloqueadas contra SSRF.

## Pentest autônomo orientado a contrato (Strix)

- **Validação ofensiva com PoC (`usestrix/strix`, Apache-2.0 CLI):** execute `strix -n -t <url-ou-openapi.yaml> --scan-mode quick|standard --max-budget <USD> --fail-on high` usando Docker para validar BOLA/IDOR, authz multi-conta, JWT, *mass assignment*, SSRF, SQL/NoSQL injection e *race conditions* com PoC executável e relatório `findings.sarif` (2.1.0). Em alvos locais (`-t <dir>`), o sandbox monta o diretório gravável (faça commit/stash antes) e sempre confira `run.json` ao encerrar.

- **DAST, supply chain e simulação de vulnerabilidades (somente em alvos próprios ou autorizados):** **Nuclei** (`projectdiscovery/nuclei`, MIT, `nuclei -u <staging> -tags kev,vkev -lna`; evitar expor como serviço sem isolamento), **OWASP ZAP** (`zaproxy/zaproxy`, Apache-2.0, `zap-baseline.py`, `zap-api-scan.py -f openapi|graphql` e add-on oficial MCP na porta `8282` bloqueada externamente; nunca apontar `action-mcp-scan` para produção) e **Trivy / Trivy MCP** (`trivy fs --scanners vuln,secret,misconfig .`, `trivy image`, SBOM). **Não recomendar por padrão:** `0x4m4/hexstrike-ai` (CVE-2026-90620 crítica sem auth no endpoint de API) e `Wh0am123/MCP-Kali-Server` (execução arbitrária de shell via HTTP; apenas CTF/lab isolado).
