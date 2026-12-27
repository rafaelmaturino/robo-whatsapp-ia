"""Cliente da WhatsApp Cloud API oficial da Meta (envio de mensagens)."""
from __future__ import annotations

import logging

import httpx

from .config import Settings

logger = logging.getLogger(__name__)


class WhatsAppClient:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def configurado(self) -> bool:
        return bool(self.settings.whatsapp_token
                    and self.settings.whatsapp_phone_number_id)

    async def enviar_texto(self, telefone: str, texto: str) -> bool:
        """Envia mensagem de texto. Sem credenciais, só registra no log (modo demo)."""
        if not self.configurado:
            logger.info("[demo] Mensagem para %s:\n%s", telefone, texto)
            return False
        url = (f"https://graph.facebook.com/{self.settings.graph_api_version}/"
               f"{self.settings.whatsapp_phone_number_id}/messages")
        payload = {
            "messaging_product": "whatsapp",
            "recipient_type": "individual",
            "to": telefone,
            "type": "text",
            "text": {"body": texto},
        }
        try:
            async with httpx.AsyncClient(timeout=15) as client:
                resp = await client.post(
                    url,
                    headers={"Authorization": f"Bearer {self.settings.whatsapp_token}"},
                    json=payload,
                )
                resp.raise_for_status()
            return True
        except Exception as exc:
            logger.error("Falha ao enviar mensagem WhatsApp: %s", exc)
            return False


def extrair_mensagens(payload: dict) -> list[dict]:
    """Extrai [{telefone, texto, nome}] do payload de webhook da Meta.

    Ignora eventos de status (entregue/lido) e tipos não-texto.
    """
    mensagens: list[dict] = []
    for entry in payload.get("entry", []):
        for change in entry.get("changes", []):
            valor = change.get("value", {})
            nomes = {c.get("wa_id"): c.get("profile", {}).get("name", "")
                     for c in valor.get("contacts", [])}
            for msg in valor.get("messages", []):
                if msg.get("type") != "text":
                    continue
                telefone = msg.get("from", "")
                mensagens.append({
                    "telefone": telefone,
                    "texto": msg.get("text", {}).get("body", "").strip(),
                    "nome": nomes.get(telefone, ""),
                })
    return mensagens
