"""Testes do fluxo/intenções — rodam sem rede e sem chaves."""
import asyncio

import pytest

from app.catalogo import verificar_cobertura
from app.config import Settings
from app.fluxo import FluxoAtendimento
from app.ia import AssistenteIA
from app.intencoes import detectar_intencao
from app.sessoes import RepositorioSessoes
from app.whatsapp import extrair_mensagens


@pytest.fixture()
def fluxo() -> FluxoAtendimento:
    settings = Settings(database_path=":memory:")  # sem IA -> fallback por regras
    return FluxoAtendimento(settings, RepositorioSessoes(":memory:"),
                            AssistenteIA(settings))


def conversar(fluxo: FluxoAtendimento, *mensagens: str) -> list[str]:
    async def _run() -> list[str]:
        return [await fluxo.processar("5548999999999", m) for m in mensagens]
    return asyncio.run(_run())


# --- Intenções ---------------------------------------------------------
@pytest.mark.parametrize("texto,esperado", [
    ("oi", "saudacao"),
    ("quero saber os planos", "planos"),
    ("quanto custa a internet?", "planos"),
    ("tem cobertura no meu bairro?", "cobertura"),
    ("quero contratar", "instalacao"),
    ("preciso da 2ª via do boleto", "segunda_via"),
    ("estou sem internet", "suporte"),
    ("a luz LOS está vermelha", "suporte"),
    ("quero falar com atendente", "humano"),
    ("1", "planos"), ("5", "suporte"), ("6", "humano"),
    ("asdfgh", "desconhecida"),
])
def test_intencoes(texto, esperado):
    assert detectar_intencao(texto) == esperado


# --- Cobertura ---------------------------------------------------------
def test_cobertura_cep_e_bairro():
    assert verificar_cobertura("meu cep é 88110-000") is True
    assert verificar_cobertura("moro no Centro") is True
    assert verificar_cobertura("cep 01310-100") is False
    assert verificar_cobertura("não sei") is None


# --- Fluxo completo ----------------------------------------------------
def test_saudacao_mostra_menu(fluxo):
    (resposta,) = conversar(fluxo, "oi")
    assert "NetFibra" in resposta and "Planos e preços" in resposta


def test_planos_e_cobertura(fluxo):
    respostas = conversar(fluxo, "oi", "1", "2", "88110-000")
    assert "600 Mega" in respostas[1]
    assert "CEP" in respostas[2]
    assert "cobertura de fibra" in respostas[3]


def test_agendamento_gera_protocolo(fluxo):
    respostas = conversar(fluxo, "quero contratar", "Família 600 Mega, de manhã")
    assert "Protocolo" in respostas[1]


def test_segunda_via_pix(fluxo):
    respostas = conversar(fluxo, "oi", "4")
    assert "Pix copia e cola" in respostas[1]


def test_suporte_los_transfere_humano(fluxo):
    respostas = conversar(fluxo, "estou sem internet", "a luz LOS está vermelha piscando")
    assert "chamado técnico" in respostas[1]


def test_suporte_reiniciar_resolve(fluxo):
    respostas = conversar(fluxo, "internet lenta", "luzes normais, mas lenta", "sim, melhorou")
    assert "Que bom que voltou" in respostas[2]


def test_humano_e_volta_menu(fluxo):
    respostas = conversar(fluxo, "oi", "6", "menu")
    assert "atendente humano" in respostas[1]
    assert "Planos e preços" in respostas[2]


def test_fallback_sem_ia(fluxo):
    respostas = conversar(fluxo, "oi", "asdfgh")
    assert "Não entendi" in respostas[1]


# --- Webhook -----------------------------------------------------------
def test_extrair_mensagens_webhook():
    payload = {"entry": [{"changes": [{"value": {
        "contacts": [{"wa_id": "5548999999999", "profile": {"name": "Maria Silva"}}],
        "messages": [{"from": "5548999999999", "type": "text",
                      "text": {"body": "oi"}}],
    }}]}]}
    assert extrair_mensagens(payload) == [
        {"telefone": "5548999999999", "texto": "oi", "nome": "Maria Silva"}]
    assert extrair_mensagens({"entry": []}) == []
