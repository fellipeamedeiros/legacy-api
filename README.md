# legacy-api

> "Se funciona, não mexe." — algum programador, em algum lugar, em algum ano.

Este repositório contém um sistema de gestão de clientes e relatórios, escrito em Python, usado como demonstração de *vibecoding*: partir de um código legado ruim (porém funcional) e, com auxílio de IA, evoluí-lo para um **servidor MCP (Model Context Protocol)** moderno, bem estruturado e testável.

- **Estado A** — `sistema_legado.py`: monolito intencionalmente mal escrito (mantido no repositório como referência histórica do "antes").
- **Estado B** — pacote `app/`: versão modernizada, exposta como servidor MCP. É o que este README documenta a partir de agora.

## O que o sistema faz

O servidor MCP expõe três ferramentas (tools) para gestão de clientes:

- `get_cliente_status`: busca um cliente pelo id e retorna seu relatório de status (com saldo corrigido por juros de atraso, quando aplicável).
- `get_relatorio_geral`: gera um relatório consolidado de todos os clientes, com filtro opcional por status (`ATIVO`, `INADIMPLENTE`, `SUSPENSO`).
- `aplicar_desconto`: aplica um desconto percentual ao saldo de um cliente, respeitando um limite máximo configurável.

Os dados de clientes ficam em um repositório em memória (`InMemoryClienteRepository`), facilmente substituível por uma implementação com banco de dados real.

## Estrutura do projeto

```
legacy-api/
├── app/
│   ├── config.py        # configuração via variáveis de ambiente (.env)
│   ├── models.py         # entidades de domínio (Cliente, StatusCliente, ...)
│   ├── repository.py     # acesso a dados (contrato + implementação em memória)
│   ├── services.py       # regras de negócio (juros, desconto, relatórios)
│   └── mcp_server.py      # servidor MCP, expõe as regras de negócio como tools
├── tests/
│   └── test_services.py  # testes unitários das regras de negócio
├── sistema_legado.py      # Estado A: código legado original, mantido como referência
├── pyproject.toml
├── requirements.txt        # dependências para build da imagem Docker
├── Dockerfile              # imagem para execução como serviço HTTP (Cloud Run)
└── .env.example
```

## Como rodar

Requer Python 3.11+.

```bash
pip install -e .
cp .env.example .env   # ajuste os valores conforme necessário
```

### Rodar o servidor MCP (local, via stdio)

```bash
python -m app.mcp_server
```

Por padrão o servidor usa transporte *stdio*, no formato esperado por clientes MCP locais (ex: Claude Desktop, Devin, ou qualquer cliente que implemente o protocolo). Para conectar um cliente MCP local, configure-o para executar `python -m app.mcp_server` neste diretório.

### Rodar como serviço HTTP (Docker / Cloud Run)

Para expor o servidor como serviço HTTP (necessário em ambientes como Cloud Run), defina `MCP_TRANSPORT=streamable-http`:

```bash
docker build -t legacy-api-mcp .
docker run -p 8080:8080 legacy-api-mcp
```

O endpoint MCP fica disponível em `POST http://localhost:8080/mcp`. A porta é lida da variável de ambiente `PORT` (padrão `8080`), compatível com o contrato do Cloud Run.

Para publicar no Cloud Run:

```bash
gcloud run deploy legacy-api-mcp \
  --source . \
  --region <sua-regiao> \
  --allow-unauthenticated \
  --set-env-vars MCP_TRANSPORT=streamable-http
```

Ajuste `--allow-unauthenticated` e as demais variáveis de ambiente (`LEGACY_API_*`) conforme a política de segurança do seu ambiente.

### Rodar os testes

```bash
pip install -e ".[dev]"
pytest
```

## Configuração

Todos os valores sensíveis ou específicos de ambiente são lidos de variáveis de ambiente (prefixo `LEGACY_API_`), nunca hardcoded no código. Veja `.env.example` para a lista completa (chave de API, credenciais de admin, limite de desconto, taxa de juros, etc.).

## Do legado à modernização

O arquivo `sistema_legado.py` (Estado A) contém, de propósito, uma série de más práticas — arquitetura monolítica, estado global, valores hardcoded, ausência de type hints/docstrings, tratamento de exceções genérico e lógica fortemente acoplada. O pacote `app/` (Estado B) resolve cada um desses pontos:

| Problema no legado | Solução na modernização |
| --- | --- |
| Tudo em um arquivo só | Camadas separadas: `models`, `config`, `repository`, `services`, `mcp_server` |
| Estado global (`cache_clientes`, `contador_chamadas`) | Estado encapsulado em instâncias (repositório, serviço) |
| Valores hardcoded (chaves, credenciais, URLs) | Configuração via `pydantic-settings` e variáveis de ambiente |
| Sem type hints / docstrings | Tipagem completa e docstrings em todas as funções públicas |
| `except Exception: pass` | Exceções de domínio específicas (`ClienteNaoEncontradoError`, `DescontoInvalidoError`) |
| Lógica acoplada, difícil de testar | Regras de negócio isoladas em `services.py`, com 13 testes unitários cobrindo os principais cenários |
| Prints como forma de "log" | `logging` padrão do Python |
| Sem interface para agentes de IA | Exposição via servidor MCP (`FastMCP`), com tools tipadas e documentadas |

## Aviso

Credenciais, chaves de API e URLs presentes neste repositório (inclusive no código legado) são **fictícias**, criadas apenas para fins de demonstração. Não faça isso em produção. Nunca.
