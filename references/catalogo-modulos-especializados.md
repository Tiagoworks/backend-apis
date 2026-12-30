# Catálogo de Módulos Especializados (`references/sub/`)

Abra **apenas** os módulos exigidos pelo pedido atual. Não carregue arquivos de domínios fora do escopo da tarefa.

## 1. BaaS, Stacks Enterprise, Operação e Pix BR

- `references/sub/04-firebase-convex-e-baas.md`: Firebase (App Check, Firestore, Functions v2, App Hosting), Convex, PocketBase e Appwrite.
- `references/sub/10-stacks-enterprise-go-php-e-bancos.md`: C#/.NET, Java/Spring, PHP/Laravel, Go, MySQL, SQLite/Turso, MongoDB e SQL Server.
- `references/sub/11-computer-use-e-operacao-em-paineis.md`: Catálogo MCP, CLIs e operação em painéis via Computer Use.
- `references/sub/21-pagamentos-pix-e-gateways-br.md`: Pix, Pix Automático, webhooks/IPN BR, Mercado Pago, PagBank, Pagar.me, Asaas e AbacatePay.

## 2. Jogos (escolha apenas a faixa de escala do jogo)

- `references/sub/12-jogos-casuais-turnos-e-economia.md`: Casual, turnos, guest auth, Cloud Save versionado, leaderboards/shadowban, AdMob SSV, IAP e Remote Config.
- `references/sub/13-jogos-multiplayer-tempo-real-web-indie.md`: `.io`, arenas 2 a 50 jogadores e co-op 2 a 8 jogadores (tick fixo, Colyseus v0.18, Durable Objects, WebRTC/WebTransport, Nakama/EOS/UGS/PlayFab, Glicko-2).
- `references/sub/14-jogos-complexos-frotas-mmo-e-liveops.md`: FPS 60+ Hz, Battle Royale, MMO e LiveOps (Agones, Open Match, Hathora/Edgegap/GameLift, UDP, lag compensation, AOI, Zone Servers, anti-duping, Gacha, anti-cheat).

## 3. Domínios de Produto

- `references/sub/15-saas-b2b-orgs-api-keys-sso-e-flags.md`: Organizações, convites, API keys, SSO SAML/OIDC, SCIM 2.0, entitlements, feature flags e impersonation.
- `references/sub/16-webhooks-saida-e-notificacoes-multicanal.md`: Outbox, webhooks de saída (HMAC, anti-SSRF, circuit breaker) e notificações (Inbox, Push, WhatsApp, SMS).
- `references/sub/17-busca-avancada-hibrida-e-exports.md`: FTS/`pg_trgm`, busca híbrida RRF, Meilisearch/Typesense e exports streaming CSV/XLSX/PDF.
- `references/sub/18-lgpd-gdpr-audit-log-e-ciclo-de-vida-dados.md`: Audit Log append-only, consentimento, anonimização fiscal, DSAR, retenção e Soft Delete.
- `references/sub/19-mobile-offline-first-push-e-attestation.md`: Sync offline-first, Push FCM/APNs, App/Universal Links, forced update `426`, `tus`, Play Integrity/App Attest e exclusão de conta.
- `references/sub/20-ecommerce-marketplace-estoque-e-ledger.md`: Estoque anti-overselling, reservas TTL, cupons, split/escrow, chargeback, ledger partidas dobradas e NF-e/NFS-e.

## 4. Construção Autônoma Multi-Agente

- `references/sub/09-protocolo-parada-subagentes.md`: Carregue somente em construção autônoma completa com equipe de subagentes (`clean_streak >= 2`, quórum unânime e selo do Juiz Imparcial).

## Regra de Uso Progressivo

1. Combine no máximo 1 módulo de stack/BaaS + 1 módulo de pagamento/domínio por rodada para preservar contexto.
2. Sempre mantenha os 7 Invariantes do `SKILL.md` ativos em cima de qualquer módulo especializado aberto.
3. Ao finalizar qualquer entrega com módulos especializados, execute a prova mínima (`build`, testes de contrato e `python3 scripts/api_hygiene_check.py <dir_backend>`).
