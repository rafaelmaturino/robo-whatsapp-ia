# 🤖 Robô WhatsApp com IA — Atendimento para Provedor de Internet

Assistente virtual de atendimento no WhatsApp para provedores de internet (ISP),
usando a **WhatsApp Cloud API oficial da Meta**, com **IA plugável** (qualquer
endpoint compatível com OpenAI) e **fallback por regras** — o robô responde
mesmo sem chave de IA.

> Projeto de portfólio com empresa fictícia (**NetFibra**). A arquitetura é a
> mesma usada em produção: webhook → fluxo de atendimento → IA/regras → resposta.

## O problema

Provedores regionais recebem centenas de mensagens repetidas no WhatsApp:
"quais os planos?", "tem cobertura aqui?", "manda a 2ª via", "caiu a internet".
Cada uma consome tempo da equipe de suporte. Este robô resolve as demandas
mais comuns 24h, faz a triagem técnica inicial (LOS, roteador, reinicialização)
e só transfere para humano o que realmente precisa — já com o histórico da conversa.

## Funcionalidades

- 📶 **Planos e preços** com catálogo configurável
- 📍 **Verificação de cobertura** por CEP ou bairro
- 🗓️ **Agendamento de instalação** com geração de protocolo
- 🧾 **2ª via / Pix** (simulado — em produção integra ao ERP do provedor)
- 🔧 **Suporte técnico com triagem**: luz LOS vermelha → chamado prioritário;
  equipamento sem luz → checagem de energia; lentidão → reinicialização guiada
- 🙋 **Transferência para atendente humano** com contexto da conversa
- 🧠 **IA plugável** para perguntas livres (OpenAI, DeepSeek, Groq, Ollama…)
  com prompt restrito ao catálogo — sem inventar preço ou prazo
- 🛟 **Fallback por regras/intenções**: sem chave de IA (ou se a IA cair),
  o atendimento continua funcionando 100% offline
- 💾 **Sessões por telefone** persistidas em SQLite (estado + histórico)
- 🧪 **Endpoint demo** para testar sem WhatsApp e testes automatizados

## Arquitetura

```mermaid
flowchart LR
    C[Cliente no WhatsApp] -->|mensagem| M[WhatsApp Cloud API<br/>Meta]
    M -->|webhook POST /webhook| A[FastAPI]
    A --> F[Fluxo de atendimento<br/>máquina de estados]
    F --> I{Intenção conhecida?}
    I -->|sim| R[Regras + catálogo<br/>planos, cobertura, suporte]
    I -->|pergunta livre| IA[IA plugável<br/>OpenAI-compatível]
    IA -->|erro/sem chave| R
    F <--> S[(SQLite<br/>sessões)]
    R --> E[Envio via Graph API]
    IA --> E
    E --> M --> C
    F -.->|opcional| N[n8n<br/>automações/CRM]
```

Detalhes em [docs/ARQUITETURA.md](docs/ARQUITETURA.md).

## Stack

| Camada | Tecnologia |
|---|---|
| Backend | Python 3.12 + FastAPI + Uvicorn |
| Canal | WhatsApp Cloud API oficial (Meta Graph API) |
| IA | Endpoint compatível com OpenAI (plugável via `.env`) |
| Sessões | SQLite |
| Deploy | Docker / docker-compose (n8n opcional) |
| Testes | pytest (sem rede) |

## Como rodar local

```bash
git clone https://github.com/rafaelmaturino/robo-whatsapp-ia.git
cd robo-whatsapp-ia
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # sem preencher nada, já roda em modo demo
uvicorn app.main:app --reload
```

Testar sem WhatsApp (modo demo):

```bash
curl -X POST localhost:8000/demo/mensagem \
  -H 'Content-Type: application/json' \
  -d '{"telefone": "5548999999999", "texto": "oi", "nome": "Maria"}'
```

Ou com Docker:

```bash
cp .env.example .env
docker compose up -d --build
```

Rodar os testes:

```bash
pip install -r requirements-dev.txt
pytest -q
```

## Como conectar o WhatsApp (Cloud API oficial)

1. Crie um app em [Meta for Developers](https://developers.facebook.com/apps/)
   e adicione o produto **WhatsApp**.
2. Em **WhatsApp → API Setup**, copie o **token de acesso** e o
   **Phone Number ID** para o seu `.env` (`WHATSAPP_TOKEN`,
   `WHATSAPP_PHONE_NUMBER_ID`).
3. Publique a aplicação com HTTPS (ver [docs/DEPLOY.md](docs/DEPLOY.md)).
4. Em **WhatsApp → Configuration → Webhook**, cadastre:
   - **Callback URL:** `https://seu-dominio.com/webhook`
   - **Verify token:** o mesmo valor de `WHATSAPP_VERIFY_TOKEN` no `.env`
   - Assine o campo **messages**.
5. Envie uma mensagem para o número de teste da Meta e veja o robô responder.

## Variáveis de ambiente

| Variável | Obrigatória | Descrição |
|---|---|---|
| `WHATSAPP_TOKEN` | p/ produção | Token da Cloud API (Meta) |
| `WHATSAPP_PHONE_NUMBER_ID` | p/ produção | ID do número remetente |
| `WHATSAPP_VERIFY_TOKEN` | sim | Token que você inventa p/ validar o webhook |
| `GRAPH_API_VERSION` | não | Versão da Graph API (padrão `v21.0`) |
| `AI_API_KEY` | não | Chave da IA; sem ela, usa fallback por regras |
| `AI_BASE_URL` | não | Endpoint OpenAI-compatível (padrão OpenAI) |
| `AI_MODEL` | não | Modelo (padrão `gpt-4o-mini`) |
| `DATABASE_PATH` | não | Caminho do SQLite de sessões |
| `EMPRESA_NOME` | não | Nome exibido na saudação |

## Estrutura do projeto

```
robo-whatsapp-ia/
├── app/
│   ├── main.py        # FastAPI: webhook (GET/POST), /health, /demo
│   ├── fluxo.py       # máquina de estados do atendimento
│   ├── intencoes.py   # detecção de intenções por regras
│   ├── ia.py          # camada de IA plugável + fallback
│   ├── whatsapp.py    # cliente Cloud API + parser do webhook
│   ├── sessoes.py     # sessões por telefone (SQLite)
│   ├── catalogo.py    # planos e cobertura (fictícios)
│   └── config.py      # configuração via ambiente
├── tests/             # pytest: fluxo, intenções, API
├── docs/              # arquitetura e deploy
├── docker-compose.yml # app + n8n opcional
└── Dockerfile
```

## Roadmap

- [ ] Integração com ERP de provedor (IXC/MK Solutions) para 2ª via e cobertura reais
- [ ] Botões e listas interativas do WhatsApp (em vez de menu numerado)
- [ ] Áudio: transcrição (Whisper) e resposta em voz
- [ ] Painel do atendente (assumir conversa, pausar IA por cliente)
- [ ] Métricas: taxa de resolução sem humano, intenções mais frequentes
- [ ] URA inteligente por voz (VoIP/Asterisk) compartilhando o mesmo fluxo

## Autor

**Rafael Maturino** — Analista de Telecomunicações | VoIP/Asterisk e Redes GPON |
Automação com Python, JavaScript e IA

- LinkedIn: https://www.linkedin.com/in/rafael-maturino-a6185921
- GitHub: https://github.com/rafaelmaturino

## Licença

[MIT](LICENSE)
