"""Testes unitários das regras de negócio em ``app.services``."""

from __future__ import annotations

import pytest

from app.models import Cliente, PlanoCliente, StatusCliente
from app.repository import ClienteNaoEncontradoError, InMemoryClienteRepository
from app.services import (
    ClienteService,
    DescontoInvalidoError,
    calcular_saldo_com_juros,
    montar_relatorio_cliente,
)


@pytest.fixture
def repository() -> InMemoryClienteRepository:
    return InMemoryClienteRepository()


@pytest.fixture
def service(repository: InMemoryClienteRepository) -> ClienteService:
    return ClienteService(repository)


class TestCalcularSaldoComJuros:
    def test_sem_atraso_retorna_saldo_original(self) -> None:
        cliente = Cliente(1, "Fulano", StatusCliente.ATIVO, 1000.0, 0, PlanoCliente.PRO)
        assert calcular_saldo_com_juros(cliente) == 1000.0

    def test_com_atraso_aplica_juros_proporcional(self) -> None:
        cliente = Cliente(1, "Fulano", StatusCliente.INADIMPLENTE, 1000.0, 10, PlanoCliente.BASIC)
        # 1000 - (1000 * 0.02 * 10) = 800.0
        assert calcular_saldo_com_juros(cliente, taxa_juros_dia=0.02) == 800.0

    def test_saldo_negativo_com_atraso(self) -> None:
        cliente = Cliente(1, "Fulano", StatusCliente.INADIMPLENTE, -320.50, 45, PlanoCliente.BASIC)
        resultado = calcular_saldo_com_juros(cliente, taxa_juros_dia=0.02)
        assert resultado == pytest.approx(-32.05, abs=0.01)


class TestMontarRelatorioCliente:
    def test_contem_dados_principais_do_cliente(self) -> None:
        cliente = Cliente(1, "Fulano", StatusCliente.ATIVO, 1000.0, 0, PlanoCliente.PRO)
        relatorio = montar_relatorio_cliente(cliente, saldo_com_juros=1000.0)
        assert "Fulano" in relatorio
        assert "ATIVO" in relatorio
        assert "PRO" in relatorio

    def test_cliente_inadimplente_inclui_alerta_de_cobranca(self) -> None:
        cliente = Cliente(2, "Beltrana", StatusCliente.INADIMPLENTE, -50.0, 5, PlanoCliente.BASIC)
        relatorio = montar_relatorio_cliente(cliente, saldo_com_juros=-45.0)
        assert "cobrança" in relatorio.lower()


class TestClienteServiceObterStatusCliente:
    def test_retorna_status_de_cliente_existente(self, service: ClienteService) -> None:
        resultado = service.obter_status_cliente(1)
        assert resultado.cliente.id == 1
        assert resultado.relatorio != ""

    def test_levanta_erro_para_cliente_inexistente(self, service: ClienteService) -> None:
        with pytest.raises(ClienteNaoEncontradoError):
            service.obter_status_cliente(999)


class TestClienteServiceGerarRelatorioGeral:
    def test_sem_filtro_considera_todos_os_clientes(self, service: ClienteService) -> None:
        resumo = service.gerar_relatorio_geral()
        assert resumo.total_ativos + resumo.total_inadimplentes + resumo.total_suspensos == 4

    def test_com_filtro_considera_apenas_status_informado(self, service: ClienteService) -> None:
        resumo = service.gerar_relatorio_geral(filtro_status=StatusCliente.INADIMPLENTE)
        assert resumo.total_ativos == 0
        assert resumo.total_suspensos == 0
        assert resumo.total_inadimplentes == 1


class TestClienteServiceAplicarDesconto:
    def test_aplica_desconto_dentro_do_limite(self, service: ClienteService) -> None:
        cliente_atualizado = service.aplicar_desconto(1, 0.10)
        assert cliente_atualizado.saldo == pytest.approx(1500.75 * 0.90, abs=0.01)

    def test_recusa_desconto_acima_do_limite(self, service: ClienteService) -> None:
        with pytest.raises(DescontoInvalidoError):
            service.aplicar_desconto(1, 0.99)

    def test_recusa_desconto_negativo(self, service: ClienteService) -> None:
        with pytest.raises(DescontoInvalidoError):
            service.aplicar_desconto(1, -0.10)

    def test_levanta_erro_para_cliente_inexistente(self, service: ClienteService) -> None:
        with pytest.raises(ClienteNaoEncontradoError):
            service.aplicar_desconto(999, 0.10)
