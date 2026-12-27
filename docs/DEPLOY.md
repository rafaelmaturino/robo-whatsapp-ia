# Deploy em VPS

A Meta exige que o webhook seja **HTTPS público**. Roteiro mínimo numa VPS
Linux (2 GB de RAM já sobra):

## 1. Subir a aplicação

```bash
git clone https://github.com/rafaelmaturino/robo-whatsapp-ia.git
cd robo-whatsapp-ia
cp .env.example .env
nano .env        # preencha WHATSAPP_TOKEN, WHATSAPP_PHONE_NUMBER_ID etc.
docker compose up -d --build
curl localhost:8000/health
```

## 2. HTTPS com Caddy (automático) ou Nginx + Certbot

Exemplo com **Caddy** (`/etc/caddy/Caddyfile`) — certificado Let's Encrypt
automático, basta o domínio apontar para a VPS:

```
robo.seudominio.com.br {
    reverse_proxy localhost:8000
}
```

```bash
sudo systemctl reload caddy
curl https://robo.seudominio.com.br/health
```

## 3. Cadastrar o webhook na Meta

1. [Meta for Developers](https://developers.facebook.com/apps/) → seu app →
   **WhatsApp → Configuration**.
2. **Callback URL:** `https://robo.seudominio.com.br/webhook`
3. **Verify token:** exatamente o valor de `WHATSAPP_VERIFY_TOKEN` do `.env`.
4. Clique em **Verify and save** (a Meta faz um GET de verificação).
5. Em **Webhook fields**, assine **messages**.

## 4. Número de produção

- O número de teste da Meta serve para validar o fluxo.
- Para produção: adicione seu número comercial em **WhatsApp → API Setup**,
  verifique a empresa (Meta Business) e gere um **token permanente**
  (System User) — o token temporário expira em 24h.
- Custos: a Cloud API cobra por conversa iniciada pela empresa; respostas
  dentro da janela de 24h do cliente têm custo baixo/gratuito conforme a
  categoria. Consulte a tabela vigente da Meta para o Brasil.

## 5. Operação

```bash
docker compose logs -f app     # logs (inclui fallback de IA e erros de envio)
docker compose restart app     # reiniciar após mudar o .env
```

- Sessões ficam em `./data/sessoes.db` (volume) — inclua no backup da VPS.
- Healthcheck: monitore `GET /health` (Uptime Kuma/Zabbix).
- n8n opcional: `docker compose --profile automacao up -d` (porta 5678;
  proteja com senha/reverse proxy antes de expor).
