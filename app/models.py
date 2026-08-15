"""Entidades de domínio do sistema de gestão de clientes."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class StatusCliente(str, Enum):
    """Possíveis status de um cliente."""

    ATIVO = "ATIVO"
    INADIMPLENTE = "INADIMPLENTE"
    SUSPENSO = "SUSPENSO"


class PlanoCliente(str, Enum):
    """Planos disponíveis para um cliente."""

    BASIC = "BASIC"
    PRO = "PRO"
    ENTERPRISE = "ENTERPRISE"


@dataclass(slots=True)
class Cliente:
    """Representa um cliente cadastrado no sistema."""

    id: int
    nome: str
    status: StatusCliente
    saldo: float
    dias_atraso: int
    plano: PlanoCliente

    def esta_em_atraso(self) -> bool:
        """Indica se o cliente possui dias de atraso registrados."""
        return self.dias_atraso > 0


@dataclass(slots=True, frozen=True)
class StatusClienteResultado:
    """Resultado da consulta de status de um cliente, incluindo o saldo
    já corrigido por juros e o relatório textual formatado."""

    cliente: Cliente
    saldo_com_juros: float
    relatorio: str


@dataclass(slots=True, frozen=True)
class ResumoRelatorioGeral:
    """Resumo agregado de um relatório geral de clientes."""

    total_ativos: int
    total_inadimplentes: int
    total_suspensos: int
    soma_saldo_com_juros: float
    relatorio: str
