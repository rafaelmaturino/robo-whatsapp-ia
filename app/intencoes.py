"""Detecção de intenções por regras (fallback sem IA e atalhos do menu).

Funciona 100% offline: é o que garante resposta mesmo sem chave de IA.
"""
from __future__ import annotations

import re
import unicodedata


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto.lower().strip())
    return "".join(c for c in texto if not unicodedata.combining(c))


# Intenção -> padrões (regex sobre texto normalizado, sem acentos)
_PADROES: dict[str, list[str]] = {
    "humano": [r"\bhuman", r"\batendente\b", r"\bfalar com (alguem|pessoa|voces)\b",
               r"\boperador\b"],
    "segunda_via": [r"2[ªa]?\s*via", r"\bboleto\b", r"\bfatura\b", r"\bpix\b",
                    r"\bpagar\b", r"\bcobranca\b"],
    "suporte": [r"\bsem internet\b", r"\bcaiu\b", r"\blento\b", r"\blenta\b",
                r"\blos\b", r"\bluz vermelha\b", r"\broteador\b", r"\bnao funciona\b",
                r"\bproblema\b", r"\bsuporte\b", r"\bsem sinal\b", r"\btravando\b"],
    "planos": [r"\bplano", r"\bpreco", r"\bvalor", r"\bquanto custa\b",
               r"\bvelocidade", r"\bmega", r"\bgiga"],
    "cobertura": [r"\bcobertura\b", r"\batende(m)? (meu|minha|aqui)\b",
                  r"\bcep\b", r"\bdisponivel\b", r"\btem fibra\b"],
    "instalacao": [r"\binstala", r"\bagendar\b", r"\bcontratar\b",
                   r"\bquero assinar\b", r"\bnovo cliente\b"],
    "horario": [r"\bhorario\b", r"\bfuncionamento\b", r"\babre\b", r"\bfecha\b"],
    "saudacao": [r"^(oi|ola|bom dia|boa tarde|boa noite|e ai|opa)\b"],
    "menu": [r"^menu$", r"^voltar$", r"^inicio$"],
}

# Atalhos numéricos do menu principal
_MENU_NUMERICO = {
    "1": "planos",
    "2": "cobertura",
    "3": "instalacao",
    "4": "segunda_via",
    "5": "suporte",
    "6": "humano",
}


def detectar_intencao(texto: str) -> str:
    """Retorna a intenção detectada ou 'desconhecida'."""
    normalizado = _normalizar(texto)
    if normalizado in _MENU_NUMERICO:
        return _MENU_NUMERICO[normalizado]
    for intencao, padroes in _PADROES.items():
        if any(re.search(p, normalizado) for p in padroes):
            return intencao
    return "desconhecida"
