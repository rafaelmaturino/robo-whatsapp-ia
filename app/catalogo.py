"""Catálogo fictício da NetFibra: planos, cobertura e respostas base.

Em produção, estes dados viriam do ERP/CRM do provedor (ex.: IXC, MK Solutions).
"""
from __future__ import annotations

PLANOS = [
    {"nome": "Essencial 300 Mega", "velocidade": "300 Mbps", "preco": 79.90,
     "descricao": "Ideal para casa com até 5 dispositivos, streaming em HD."},
    {"nome": "Família 600 Mega", "velocidade": "600 Mbps", "preco": 99.90,
     "descricao": "Streaming 4K, home office e jogos online sem travar."},
    {"nome": "Turbo 1 Giga", "velocidade": "1 Gbps", "preco": 149.90,
     "descricao": "Para quem trabalha de casa e quer o máximo de velocidade."},
]

# Bairros fictícios com cobertura de fibra
BAIRROS_COBERTURA = {
    "centro", "bela vista", "jardim america", "jardim américa", "vila nova",
    "sao jose", "são josé", "parque das flores", "alto da serra", "boa vista",
}

# Prefixos de CEP fictícios atendidos (3 primeiros dígitos)
CEPS_COBERTURA = {"881", "880", "882"}


def texto_planos() -> str:
    linhas = ["📶 *Planos NetFibra* (fibra óptica, sem fidelidade obrigatória):", ""]
    for p in PLANOS:
        linhas.append(f"• *{p['nome']}* — R$ {p['preco']:.2f}/mês".replace(".", ","))
        linhas.append(f"  {p['descricao']}")
    linhas += ["", "Instalação grátis nos planos Família e Turbo. "
                    "Quer verificar a cobertura no seu endereço? Envie seu CEP ou bairro."]
    return "\n".join(linhas)


def verificar_cobertura(texto: str) -> bool | None:
    """Retorna True/False se reconhecer CEP ou bairro; None se não identificar."""
    import re
    import unicodedata

    cep = re.search(r"\b(\d{5})-?(\d{3})\b", texto)
    if cep:
        return cep.group(1)[:3] in CEPS_COBERTURA

    normalizado = unicodedata.normalize("NFKD", texto.lower())
    normalizado = "".join(c for c in normalizado if not unicodedata.combining(c))
    for bairro in BAIRROS_COBERTURA:
        b = unicodedata.normalize("NFKD", bairro)
        b = "".join(c for c in b if not unicodedata.combining(c))
        if b in normalizado:
            return True
    return None
