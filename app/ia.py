"""Camada de IA plugável (endpoint compatível com OpenAI).

Se AI_API_KEY estiver configurada, perguntas livres são respondidas por um
modelo de linguagem com o contexto da NetFibra. Sem chave (ou em caso de
erro/timeout), retorna None e o fluxo usa o fallback por regras — o robô
nunca fica sem responder.
"""
from __future__ import annotations

import logging

import httpx

from .catalogo import texto_planos
from .config import Settings

logger = logging.getLogger(__name__)

PROMPT_SISTEMA = """Você é o assistente virtual da NetFibra, um provedor de internet fibra óptica.
Responda em português brasileiro, de forma curta, cordial e objetiva (máx. 4 linhas).
Use apenas as informações abaixo; se não souber, ofereça transferir para um atendente humano
(digite 6). Nunca invente preços, prazos ou dados do cliente.

{planos}

Horário de atendimento humano: {horario}.
Serviços pelo WhatsApp: planos (1), cobertura (2), instalação (3), 2ª via/Pix (4),
suporte técnico (5), atendente humano (6)."""


class AssistenteIA:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    @property
    def disponivel(self) -> bool:
        return bool(self.settings.ai_api_key)

    async def responder(self, historico: list[dict], mensagem: str) -> str | None:
        """Resposta da IA ou None para usar o fallback por regras."""
        if not self.disponivel:
            return None
        mensagens = [
            {"role": "system", "content": PROMPT_SISTEMA.format(
                planos=texto_planos(), horario=self.settings.horario_atendimento)},
            *historico[-10:],
            {"role": "user", "content": mensagem},
        ]
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                resp = await client.post(
                    f"{self.settings.ai_base_url.rstrip('/')}/chat/completions",
                    headers={"Authorization": f"Bearer {self.settings.ai_api_key}"},
                    json={"model": self.settings.ai_model, "messages": mensagens,
                          "temperature": 0.3, "max_tokens": 300},
                )
                resp.raise_for_status()
                return resp.json()["choices"][0]["message"]["content"].strip()
        except Exception as exc:  # rede, chave inválida, timeout... -> fallback
            logger.warning("IA indisponível, usando fallback por regras: %s", exc)
            return None
