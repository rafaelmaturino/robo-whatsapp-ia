"""Fluxo de atendimento do provedor (máquina de estados por sessão).

Cobre: menu, planos, cobertura por CEP/bairro, instalação/agendamento,
2ª via/Pix (simulado), suporte com triagem LOS/roteador e transferência
para humano. Perguntas livres vão para a IA (se configurada) ou para o
fallback por regras.
"""
from __future__ import annotations

import hashlib
import re

from .catalogo import texto_planos, verificar_cobertura
from .config import Settings
from .ia import AssistenteIA
from .intencoes import detectar_intencao
from .sessoes import RepositorioSessoes, Sessao

MENU = (
    "Como posso ajudar? Digite o número da opção:\n"
    "1️⃣ Planos e preços\n"
    "2️⃣ Verificar cobertura\n"
    "3️⃣ Agendar instalação\n"
    "4️⃣ 2ª via / Pix\n"
    "5️⃣ Suporte técnico\n"
    "6️⃣ Falar com atendente"
)


class FluxoAtendimento:
    def __init__(self, settings: Settings, sessoes: RepositorioSessoes,
                 ia: AssistenteIA) -> None:
        self.settings = settings
        self.sessoes = sessoes
        self.ia = ia

    async def processar(self, telefone: str, texto: str, nome: str = "") -> str:
        sessao = self.sessoes.obter(telefone)
        if nome and "nome" not in sessao.dados:
            sessao.dados["nome"] = nome.split()[0]
        sessao.registrar("user", texto)

        resposta = await self._responder(sessao, texto.strip())
        sessao.registrar("assistant", resposta)
        self.sessoes.salvar(sessao)
        return resposta

    # ------------------------------------------------------------------
    async def _responder(self, sessao: Sessao, texto: str) -> str:
        intencao = detectar_intencao(texto)

        # Estados que aguardam uma resposta específica do cliente
        if sessao.estado == "cobertura" and intencao not in ("menu", "humano"):
            return self._resposta_cobertura(sessao, texto)
        if sessao.estado == "agendamento" and intencao not in ("menu", "humano"):
            return self._resposta_agendamento(sessao, texto)
        if sessao.estado == "suporte" and intencao not in ("menu", "humano"):
            return self._resposta_suporte(sessao, texto)
        if sessao.estado == "humano" and intencao != "menu":
            return ("Você já está na fila para um atendente humano. "
                    "Assim que possível alguém responde por aqui. "
                    "Digite *menu* para voltar ao robô.")

        # Intenções diretas (menu numérico ou palavras-chave)
        if intencao == "saudacao" or sessao.estado == "inicio":
            sessao.estado = "menu"
            nome = sessao.dados.get("nome")
            ola = f"Olá, {nome}! 👋" if nome else "Olá! 👋"
            if intencao not in ("saudacao", "desconhecida", "menu"):
                # Primeira mensagem já com pedido (ex.: "quero saber os planos")
                return await self._executar_intencao(sessao, intencao, texto)
            return f"{ola} Sou o assistente virtual da *{self.settings.empresa_nome}*.\n\n{MENU}"

        if intencao == "menu":
            sessao.estado = "menu"
            return MENU

        if intencao != "desconhecida":
            return await self._executar_intencao(sessao, intencao, texto)

        # Pergunta livre: tenta IA, senão fallback cordial com menu
        resposta_ia = await self.ia.responder(sessao.historico[:-1], texto)
        if resposta_ia:
            return resposta_ia
        return ("Não entendi muito bem 🤔 Posso ajudar com planos, cobertura, "
                "instalação, 2ª via e suporte.\n\n" + MENU)

    async def _executar_intencao(self, sessao: Sessao, intencao: str, texto: str) -> str:
        if intencao == "planos":
            sessao.estado = "menu"
            return texto_planos() + "\n\nDigite *2* para verificar cobertura ou *3* para agendar."
        if intencao == "cobertura":
            sessao.estado = "cobertura"
            return "Para verificar a cobertura, envie seu *CEP* (ex.: 88110-000) ou o nome do seu *bairro*."
        if intencao == "instalacao":
            sessao.estado = "agendamento"
            return ("Ótimo! Para agendar a instalação, me diga o *plano desejado* "
                    "e o *melhor período* (manhã ou tarde).\n"
                    "Ex.: Família 600 Mega, de manhã")
        if intencao == "segunda_via":
            sessao.estado = "menu"
            return self._segunda_via(sessao)
        if intencao == "suporte":
            sessao.estado = "suporte"
            sessao.dados["suporte_passo"] = 1
            return ("Vamos resolver! 🔧 Primeiro, olhe o equipamento da fibra (ONU/roteador):\n"
                    "• A luz *LOS* está vermelha piscando?\n"
                    "• Todas as luzes estão apagadas?\n"
                    "• As luzes estão normais, mas a internet está lenta/sem navegar?\n"
                    "Me conte o que você vê.")
        if intencao == "humano":
            sessao.estado = "humano"
            return (f"Transferindo para um atendente humano 🙋\n"
                    f"Horário: {self.settings.horario_atendimento}. "
                    "Sua conversa e o histórico já foram encaminhados.")
        if intencao == "horario":
            sessao.estado = "menu"
            return (f"Nosso atendimento humano funciona {self.settings.horario_atendimento}. "
                    "O robô atende 24h por aqui 😊\n\n" + MENU)
        sessao.estado = "menu"
        return MENU

    # ------------------------------------------------------------------
    def _resposta_cobertura(self, sessao: Sessao, texto: str) -> str:
        resultado = verificar_cobertura(texto)
        if resultado is True:
            sessao.estado = "menu"
            sessao.dados["cobertura"] = texto
            return ("✅ Temos cobertura de fibra no seu endereço!\n\n"
                    + texto_planos()
                    + "\n\nDigite *3* para agendar a instalação.")
        if resultado is False:
            sessao.estado = "menu"
            return ("😕 Ainda não chegamos com fibra nesse endereço, mas estamos expandindo. "
                    "Posso te avisar quando chegar? Digite *6* para falar com um atendente "
                    "e deixar seu contato na lista de espera.")
        return ("Não consegui identificar o CEP/bairro. Pode enviar no formato "
                "*88110-000* ou o nome do bairro? Digite *menu* para voltar.")

    def _resposta_agendamento(self, sessao: Sessao, texto: str) -> str:
        sessao.estado = "menu"
        protocolo = hashlib.md5(
            (sessao.telefone + texto).encode()).hexdigest()[:8].upper()
        sessao.dados["agendamento"] = {"pedido": texto, "protocolo": protocolo}
        return (f"✅ Pedido de instalação registrado!\n"
                f"• Solicitação: {texto}\n"
                f"• Protocolo: *{protocolo}*\n"
                "Nossa equipe confirma o dia e horário por aqui em até 1 dia útil. "
                "A instalação leva cerca de 1h e o roteador Wi-Fi já está incluso.")

    def _resposta_suporte(self, sessao: Sessao, texto: str) -> str:
        passo = sessao.dados.get("suporte_passo", 1)
        t = texto.lower()
        if passo == 1:
            if "los" in t or "vermelha" in t:
                sessao.estado = "humano"
                return ("Luz LOS vermelha indica problema no sinal da fibra (rompimento "
                        "ou conector). Já abri um chamado técnico prioritário e transferi "
                        "para um atendente, que vai agendar a visita. 🚐\n"
                        "Não mexa nos cabos da fibra, por favor.")
            if "apagad" in t or "sem luz" in t:
                sessao.dados["suporte_passo"] = 2
                return ("Equipamento sem luz geralmente é energia. Confira se a fonte "
                        "está na tomada e se o botão liga/desliga está acionado. "
                        "Testou em outra tomada? Me diga o resultado.")
            # Lento / luzes normais
            sessao.dados["suporte_passo"] = 3
            return ("Vamos reiniciar: desligue o roteador da tomada, aguarde *30 segundos* "
                    "e ligue de novo. Espere 2 minutos e teste a navegação. "
                    "Melhorou? (sim/não)")
        # Passos 2 e 3: resultado do teste
        if re.search(r"\b(sim|voltou|melhorou|funcionou|resolveu)\b", t):
            sessao.estado = "menu"
            sessao.dados.pop("suporte_passo", None)
            return ("Que bom que voltou! 🎉 Se cair de novo, é só chamar. "
                    "Posso ajudar em algo mais?\n\n" + MENU)
        sessao.estado = "humano"
        return ("Entendi. Vou transferir para o suporte humano com tudo que já testamos, "
                "para não precisar repetir. Um atendente assume por aqui. 🙋")

    def _segunda_via(self, sessao: Sessao) -> str:
        # Simulação: em produção, consultar o ERP e gerar Pix/boleto reais.
        codigo = hashlib.md5(sessao.telefone.encode()).hexdigest()[:12]
        return ("🧾 *2ª via da sua fatura* (demonstração)\n"
                "• Plano Família 600 Mega — R$ 99,90\n"
                "• Vencimento: dia 10\n\n"
                f"Pix copia e cola (simulado): `00020126netfibra-{codigo}`\n"
                "Após o pagamento, a liberação é automática em poucos minutos.")
