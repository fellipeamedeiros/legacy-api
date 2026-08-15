"""Camada de aplicação do sistema de gestão de clientes.

Este pacote substitui o script monolítico ``sistema_legado.py`` por uma
estrutura com responsabilidades separadas:

- ``models``: entidades de domínio.
- ``config``: configuração via variáveis de ambiente.
- ``repository``: acesso a dados (hoje em memória, facilmente substituível).
- ``services``: regras de negócio (juros, desconto, relatórios).
- ``mcp_server``: exposição das funcionalidades como ferramentas MCP.
"""
