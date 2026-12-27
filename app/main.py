"""API FastAPI: webhook da WhatsApp Cloud API + endpoint de demonstração.

Rodar local:  uvicorn app.main:app --reload
Demo sem WhatsApp: POST /demo/mensagem {"telefone": "5548999999999", "texto": "oi"}
"""
from __future__ import annotations

import logging

from fastapi import FastAPI, Query, Request, Response
from pydantic import BaseModel

from .config import load_settings
from .fluxo import FluxoAtendimento
from .ia import AssistenteIA
from .sessoes import RepositorioSessoes
from .whatsapp import WhatsAppClient, extrair_mensagens

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")

settings = load_settings()
sessoes = RepositorioSessoes(settings.database_path)
fluxo = FluxoAtendimento(settings, sessoes, AssistenteIA(settings))
whatsapp = WhatsAppClient(settings)

app = FastAPI(
    title="Robô WhatsApp com IA — NetFibra",
    description="Atendimento automatizado para provedor de internet via "
                "WhatsApp Cloud API oficial da Meta, com IA plugável e "
                "fallback por regras.",
    version="1.0.0",
)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "whatsapp_configurado": whatsapp.configurado,
            "ia_configurada": bool(settings.ai_api_key)}


@app.get("/webhook")
async def verificar_webhook(
    hub_mode: str = Query("", alias="hub.mode"),
    hub_verify_token: str = Query("", alias="hub.verify_token"),
    hub_challenge: str = Query("", alias="hub.challenge"),
) -> Response:
    """Verificação do webhook exigida pela Meta ao cadastrar a URL."""
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        return Response(content=hub_challenge, media_type="text/plain")
    return Response(status_code=403, content="Token de verificação inválido")


@app.post("/webhook")
async def receber_webhook(request: Request) -> dict:
    """Recebe mensagens do WhatsApp, processa o fluxo e responde."""
    payload = await request.json()
    for msg in extrair_mensagens(payload):
        resposta = await fluxo.processar(msg["telefone"], msg["texto"], msg["nome"])
        await whatsapp.enviar_texto(msg["telefone"], resposta)
    return {"status": "ok"}


class MensagemDemo(BaseModel):
    telefone: str = "5548999999999"
    texto: str
    nome: str = ""


@app.post("/demo/mensagem")
async def demo(mensagem: MensagemDemo) -> dict:
    """Testa o robô sem WhatsApp (útil para portfólio e desenvolvimento)."""
    resposta = await fluxo.processar(mensagem.telefone, mensagem.texto, mensagem.nome)
    return {"resposta": resposta}
