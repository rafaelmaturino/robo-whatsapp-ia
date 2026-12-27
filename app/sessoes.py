"""Sessões de conversa por telefone, persistidas em SQLite.

Guarda o estado do fluxo (menu, aguardando CEP, suporte etc.) e o histórico
recente, para o robô manter contexto entre mensagens.
"""
from __future__ import annotations

import json
import sqlite3
import threading
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Sessao:
    telefone: str
    estado: str = "inicio"          # inicio | menu | cobertura | agendamento | suporte | humano
    dados: dict = field(default_factory=dict)
    historico: list[dict] = field(default_factory=list)  # [{"role": ..., "content": ...}]

    def registrar(self, role: str, content: str) -> None:
        self.historico.append({"role": role, "content": content})
        self.historico = self.historico[-20:]  # mantém só as últimas 20 mensagens


class RepositorioSessoes:
    def __init__(self, caminho: str = ":memory:") -> None:
        if caminho != ":memory:":
            Path(caminho).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(caminho, check_same_thread=False)
        self._lock = threading.Lock()
        with self._lock:
            self._conn.execute(
                """CREATE TABLE IF NOT EXISTS sessoes (
                       telefone TEXT PRIMARY KEY,
                       estado TEXT NOT NULL,
                       dados TEXT NOT NULL,
                       historico TEXT NOT NULL
                   )"""
            )
            self._conn.commit()

    def obter(self, telefone: str) -> Sessao:
        with self._lock:
            linha = self._conn.execute(
                "SELECT estado, dados, historico FROM sessoes WHERE telefone = ?",
                (telefone,),
            ).fetchone()
        if linha is None:
            return Sessao(telefone=telefone)
        return Sessao(
            telefone=telefone,
            estado=linha[0],
            dados=json.loads(linha[1]),
            historico=json.loads(linha[2]),
        )

    def salvar(self, sessao: Sessao) -> None:
        with self._lock:
            self._conn.execute(
                """INSERT INTO sessoes (telefone, estado, dados, historico)
                   VALUES (?, ?, ?, ?)
                   ON CONFLICT(telefone) DO UPDATE SET
                       estado = excluded.estado,
                       dados = excluded.dados,
                       historico = excluded.historico""",
                (
                    sessao.telefone,
                    sessao.estado,
                    json.dumps(sessao.dados, ensure_ascii=False),
                    json.dumps(sessao.historico, ensure_ascii=False),
                ),
            )
            self._conn.commit()

    def limpar(self, telefone: str) -> None:
        with self._lock:
            self._conn.execute("DELETE FROM sessoes WHERE telefone = ?", (telefone,))
            self._conn.commit()
