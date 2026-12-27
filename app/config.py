"""Configuração via variáveis de ambiente (sem segredos no código)."""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    # WhatsApp Cloud API (Meta)
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""
    whatsapp_verify_token: str = "netfibra-verify-token"
    graph_api_version: str = "v21.0"

    # IA plugável (endpoint compatível com OpenAI). Sem chave -> fallback por regras.
    ai_api_key: str = ""
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"

    # App
    database_path: str = "data/sessoes.db"
    empresa_nome: str = "NetFibra"
    horario_atendimento: str = "seg a sex, 8h às 18h; sáb, 8h às 12h"


def load_settings() -> Settings:
    return Settings(
        whatsapp_token=os.getenv("WHATSAPP_TOKEN", ""),
        whatsapp_phone_number_id=os.getenv("WHATSAPP_PHONE_NUMBER_ID", ""),
        whatsapp_verify_token=os.getenv("WHATSAPP_VERIFY_TOKEN", "netfibra-verify-token"),
        graph_api_version=os.getenv("GRAPH_API_VERSION", "v21.0"),
        ai_api_key=os.getenv("AI_API_KEY", ""),
        ai_base_url=os.getenv("AI_BASE_URL", "https://api.openai.com/v1"),
        ai_model=os.getenv("AI_MODEL", "gpt-4o-mini"),
        database_path=os.getenv("DATABASE_PATH", "data/sessoes.db"),
        empresa_nome=os.getenv("EMPRESA_NOME", "NetFibra"),
    )
