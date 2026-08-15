"""Servidor MCP (Model Context Protocol) do sistema de gestão de clientes.

Expõe as regras de negócio de ``app.services`` como ferramentas (tools)
que podem ser consumidas por agentes de IA através do protocolo MCP.
Esta é a camada de "interface" do sistema: ela não implementa nenhuma
regra de negócio, apenas traduz chamadas MCP em chamadas ao
``ClienteService``.
"""

from __future__ import annotations

import os

from mcp.server.fastmcp import FastMCP

from app.models import StatusCliente
from app.repository import ClienteNaoEncontradoError, InMemoryClienteRepository
from app.services import ClienteService, DescontoInvalidoError

# Transporte usado pelo servidor: "stdio" (padrão, para uso local com
# clientes MCP como Claude Desktop/Devin) ou "streamable-http" (para
# execução como serviço HTTP, ex: Cloud Run). Controlado via env var
# para permitir o mesmo código em ambos os cenários.
_TRANSPORT = os.getenv("MCP_TRANSPORT", "stdio")
_PORT = int(os.getenv("PORT", "8080"))

mcp = FastMCP("legacy-api-clientes", host="0.0.0.0", port=_PORT)

_repository = InMemoryClienteRepository()
_service = ClienteService(_repository)


@mcp.tool()
def get_cliente_status(cliente_id: int) -> str:
    """Busca um cliente pelo id e retorna seu relatório de status,
    incluindo saldo corrigido por juros de atraso quando aplicável.
    """
    try:
        resultado = _service.obter_status_cliente(cliente_id)
    except ClienteNaoEncontradoError as exc:
        return str(exc)
    return resultado.relatorio


@mcp.tool()
def get_relatorio_geral(filtro_status: str | None = None) -> str:
    """Gera um relatório consolidado de todos os clientes.

    Args:
        filtro_status: Filtra os clientes pelo status informado
            ("ATIVO", "INADIMPLENTE" ou "SUSPENSO"). Se omitido, retorna
            todos os clientes.
    """
    status = None
    if filtro_status is not None:
        try:
            status = StatusCliente(filtro_status.upper())
        except ValueError:
            valores_validos = ", ".join(s.value for s in StatusCliente)
            return f"Status '{filtro_status}' inválido. Valores aceitos: {valores_validos}."

    resumo = _service.gerar_relatorio_geral(filtro_status=status)
    return resumo.relatorio


@mcp.tool()
def aplicar_desconto(cliente_id: int, percentual: float) -> str:
    """Aplica um desconto percentual (ex: 0.10 para 10%) ao saldo de um cliente."""
    try:
        cliente_atualizado = _service.aplicar_desconto(cliente_id, percentual)
    except ClienteNaoEncontradoError as exc:
        return str(exc)
    except DescontoInvalidoError as exc:
        return str(exc)
    return f"Desconto aplicado. Novo saldo do cliente {cliente_atualizado.id}: R${cliente_atualizado.saldo:.2f}"


if __name__ == "__main__":
    mcp.run(transport=_TRANSPORT)
