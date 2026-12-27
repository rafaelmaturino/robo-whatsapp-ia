# Arquitetura

## Visão geral

O robô é um serviço FastAPI que recebe mensagens da **WhatsApp Cloud API**
via webhook, decide a resposta em um **fluxo de atendimento** (máquina de
estados por telefone) e devolve a resposta pela Graph API da Meta.

```mermaid
sequenceDiagram
    participant Cliente
    participant Meta as WhatsApp Cloud API
    participant API as FastAPI (/webhook)
    participant Fluxo
    participant IA as IA (OpenAI-compatível)
    participant DB as SQLite

    Cliente->>Meta: "estou sem internet"
    Meta->>API: POST /webhook (payload messages)
    API->>Fluxo: processar(telefone, texto)
    Fluxo->>DB: carrega sessão/estado
    Fluxo->>Fluxo: detecta intenção (regras)
    alt pergunta livre
        Fluxo->>IA: chat/completions (contexto NetFibra)
        IA-->>Fluxo: resposta (ou erro -> fallback)
    end
    Fluxo->>DB: salva estado + histórico
    Fluxo-->>API: texto da resposta
    API->>Meta: POST /{phone_number_id}/messages
    Meta-->>Cliente: resposta do robô
```

## Decisões de projeto

### 1. Regras primeiro, IA depois
Intenções transacionais (planos, cobertura, 2ª via, suporte, humano) são
resolvidas por regras determinísticas: resposta previsível, custo zero e sem
risco de a IA inventar preço/prazo. A IA só entra em **perguntas livres**,
com prompt restrito ao catálogo. Se a IA estiver sem chave, lenta ou fora do
ar, o fallback responde com o menu — o atendimento nunca trava.

### 2. IA plugável
Qualquer endpoint compatível com a API da OpenAI funciona trocando três
variáveis (`AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL`): OpenAI, DeepSeek, Groq,
OpenRouter, Ollama local etc. Isso permite otimizar custo por token sem
mudar código.

### 3. Sessões em SQLite
Estado do fluxo + últimas 20 mensagens por telefone. SQLite basta para um
provedor regional (milhares de conversas/dia) e simplifica o deploy em VPS.
A interface `RepositorioSessoes` isola a troca futura para PostgreSQL/Redis.

### 4. Sem segredos no código
Tudo via variáveis de ambiente (`.env`, fora do Git). O webhook valida o
`hub.verify_token` no cadastro; em produção, recomenda-se também validar a
assinatura `X-Hub-Signature-256` dos POSTs com o App Secret da Meta.

## Estados do fluxo

| Estado | Significado | Próxima entrada esperada |
|---|---|---|
| `inicio` | primeira mensagem | saudação ou pedido direto |
| `menu` | aguardando opção/intenção | número do menu ou texto livre |
| `cobertura` | pediu CEP/bairro | CEP ou nome do bairro |
| `agendamento` | pediu plano/período | texto do pedido |
| `suporte` | triagem técnica em andamento | sintoma / resultado do teste |
| `humano` | transferido p/ atendente | robô silencia (exceto `menu`) |

## Pontos de integração (produção)

- **ERP do provedor** (IXC, MK Solutions, Voalle): substituir `catalogo.py`
  e a 2ª via simulada por consultas reais (cobertura, fatura, Pix).
- **n8n** (perfil opcional no docker-compose): alertas no Telegram/e-mail
  quando transferir para humano, registro em CRM/planilha, follow-up.
- **Monitoramento** (Zabbix/Uptime Kuma): endpoint `/health` para healthcheck.
