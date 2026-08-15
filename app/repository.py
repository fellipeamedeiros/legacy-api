"""Camada de acesso a dados.

Define um contrato (``ClienteRepository``) para acesso aos dados de
clientes e uma implementação em memória (``InMemoryClienteRepository``),
usada como substituto de um banco de dados real. Trocar a fonte de dados
(ex: para SQLite, PostgreSQL, etc.) significa apenas criar uma nova
implementação do protocolo, sem tocar na camada de serviços.
"""

from __future__ import annotations

from typing import Protocol

from app.models import Cliente, PlanoCliente, StatusCliente


class ClienteNaoEncontradoError(Exception):
    """Levantada quando um cliente não é encontrado no repositório."""

    def __init__(self, cliente_id: int) -> None:
        self.cliente_id = cliente_id
        super().__init__(f"Cliente com id={cliente_id} não encontrado.")


class ClienteRepository(Protocol):
    """Contrato para acesso a dados de clientes."""

    def buscar_por_id(self, cliente_id: int) -> Cliente:
        """Busca um cliente pelo id. Levanta ``ClienteNaoEncontradoError`` se não existir."""
        ...

    def listar_todos(self) -> list[Cliente]:
        """Retorna todos os clientes cadastrados."""
        ...

    def salvar(self, cliente: Cliente) -> None:
        """Persiste as alterações feitas em um cliente."""
        ...


class InMemoryClienteRepository:
    """Implementação em memória de ``ClienteRepository``, usada para
    desenvolvimento e testes. Substitui o dicionário global ``d1`` do
    script legado por uma estrutura encapsulada e testável.
    """

    def __init__(self) -> None:
        self._clientes: dict[int, Cliente] = {
            1: Cliente(1, "Joao da Silva", StatusCliente.ATIVO, 1500.75, 0, PlanoCliente.PRO),
            2: Cliente(2, "Maria Oliveira", StatusCliente.INADIMPLENTE, -320.50, 45, PlanoCliente.BASIC),
            3: Cliente(3, "Empresa XPTO LTDA", StatusCliente.ATIVO, 9999.99, 0, PlanoCliente.ENTERPRISE),
            4: Cliente(4, "Carlos Pereira", StatusCliente.SUSPENSO, 0.0, 12, PlanoCliente.BASIC),
        }

    def buscar_por_id(self, cliente_id: int) -> Cliente:
        cliente = self._clientes.get(cliente_id)
        if cliente is None:
            raise ClienteNaoEncontradoError(cliente_id)
        return cliente

    def listar_todos(self) -> list[Cliente]:
        return list(self._clientes.values())

    def salvar(self, cliente: Cliente) -> None:
        self._clientes[cliente.id] = cliente
