"""Regras de negócio da gestão de clientes.

Esta camada não conhece detalhes de acesso a dados (usa apenas o
contrato ``ClienteRepository``) nem detalhes de transporte/apresentação
(MCP, HTTP, CLI); ela apenas implementa as regras de negócio e formata
relatórios textuais, o que a torna fácil de testar isoladamente.
"""

from __future__ import annotations

import logging
from datetime import datetime

from app.config import settings
from app.models import Cliente, ResumoRelatorioGeral, StatusCliente, StatusClienteResultado
from app.repository import ClienteRepository

logger = logging.getLogger(__name__)


class DescontoInvalidoError(Exception):
    """Levantada quando um percentual de desconto fora do permitido é solicitado."""


def calcular_saldo_com_juros(cliente: Cliente, taxa_juros_dia: float | None = None) -> float:
    """Calcula o saldo do cliente aplicando juros proporcionais aos dias de atraso."""
    if not cliente.esta_em_atraso():
        return cliente.saldo

    taxa = taxa_juros_dia if taxa_juros_dia is not None else settings.taxa_juros_atraso
    return round(cliente.saldo - (cliente.saldo * taxa * cliente.dias_atraso), 2)


def montar_relatorio_cliente(cliente: Cliente, saldo_com_juros: float) -> str:
    """Formata o relatório textual de um único cliente."""
    mensagens_status = {
        StatusCliente.INADIMPLENTE: "Cliente inadimplente. Recomenda-se ação de cobrança.",
        StatusCliente.SUSPENSO: "Cliente suspenso.",
        StatusCliente.ATIVO: "Cliente em situação regular.",
    }

    linhas = [
        "-" * 40,
        f"RELATORIO DE CLIENTE #{cliente.id}",
        f"Nome: {cliente.nome}",
        f"Status: {cliente.status.value}",
        f"Plano: {cliente.plano.value}",
        f"Saldo bruto: R${cliente.saldo:.2f}",
        f"Dias de atraso: {cliente.dias_atraso}",
        f"Saldo com juros: R${saldo_com_juros:.2f}",
        f">>> {mensagens_status[cliente.status]}",
        "-" * 40,
    ]
    return "\n".join(linhas)


class ClienteService:
    """Serviço de aplicação para consulta e gestão de clientes."""

    def __init__(self, repository: ClienteRepository) -> None:
        self._repository = repository

    def obter_status_cliente(self, cliente_id: int) -> StatusClienteResultado:
        """Busca um cliente e retorna seu status consolidado, incluindo
        saldo corrigido por juros e relatório textual formatado."""
        cliente = self._repository.buscar_por_id(cliente_id)
        saldo_com_juros = calcular_saldo_com_juros(cliente)
        relatorio = montar_relatorio_cliente(cliente, saldo_com_juros)
        logger.info("Status consultado para cliente id=%s status=%s", cliente.id, cliente.status.value)
        return StatusClienteResultado(cliente=cliente, saldo_com_juros=saldo_com_juros, relatorio=relatorio)

    def gerar_relatorio_geral(self, filtro_status: StatusCliente | None = None) -> ResumoRelatorioGeral:
        """Gera um relatório consolidado de todos os clientes, com filtro
        opcional por status."""
        clientes = self._repository.listar_todos()
        if filtro_status is not None:
            clientes = [c for c in clientes if c.status == filtro_status]

        blocos_relatorio = [f"RELATORIO GERAL - {datetime.now().isoformat()}"]
        total_ativos = total_inadimplentes = total_suspensos = 0
        soma_saldo = 0.0

        for cliente in clientes:
            resultado = self.obter_status_cliente(cliente.id)
            blocos_relatorio.append(resultado.relatorio)

            if cliente.status is StatusCliente.ATIVO:
                total_ativos += 1
            elif cliente.status is StatusCliente.INADIMPLENTE:
                total_inadimplentes += 1
            elif cliente.status is StatusCliente.SUSPENSO:
                total_suspensos += 1

            soma_saldo += resultado.saldo_com_juros

        soma_saldo = round(soma_saldo, 2)
        blocos_relatorio.append(
            "\n".join(
                [
                    "===== RESUMO GERAL =====",
                    f"Total ativos: {total_ativos}",
                    f"Total inadimplentes: {total_inadimplentes}",
                    f"Total suspensos: {total_suspensos}",
                    f"Soma de saldo (com juros): R${soma_saldo:.2f}",
                ]
            )
        )

        return ResumoRelatorioGeral(
            total_ativos=total_ativos,
            total_inadimplentes=total_inadimplentes,
            total_suspensos=total_suspensos,
            soma_saldo_com_juros=soma_saldo,
            relatorio="\n\n".join(blocos_relatorio),
        )

    def aplicar_desconto(self, cliente_id: int, percentual: float) -> Cliente:
        """Aplica um desconto percentual ao saldo de um cliente.

        Levanta ``DescontoInvalidoError`` se o percentual estiver fora do
        intervalo permitido (0 a ``settings.limite_desconto``).
        """
        if not 0 <= percentual <= settings.limite_desconto:
            raise DescontoInvalidoError(
                f"Percentual de desconto {percentual:.2%} fora do limite permitido "
                f"(0% a {settings.limite_desconto:.0%})."
            )

        cliente = self._repository.buscar_por_id(cliente_id)
        novo_saldo = round(cliente.saldo - (cliente.saldo * percentual), 2)
        cliente_atualizado = Cliente(
            id=cliente.id,
            nome=cliente.nome,
            status=cliente.status,
            saldo=novo_saldo,
            dias_atraso=cliente.dias_atraso,
            plano=cliente.plano,
        )
        self._repository.salvar(cliente_atualizado)
        logger.info("Desconto de %.2f%% aplicado ao cliente id=%s", percentual * 100, cliente_id)
        return cliente_atualizado
