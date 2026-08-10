# legacy-api

> "Se funciona, não mexe." — algum programador, em algum lugar, em algum ano.

Este repositório contém um sistema **intencionalmente legado** de gestão de clientes e relatórios, escrito em Python. Ele existe como o **"Estado A"** de uma demonstração de *vibecoding*: usar IA para refatorar um código ruim (mas funcional) em um **servidor MCP (Model Context Protocol)** moderno, bem estruturado e testável — o "Estado B".

Ou seja: isto **não é** um exemplo de boas práticas. É o oposto, de propósito.

## O que o sistema faz

Simula um sisteminha interno de gestão de clientes:

- Busca dados de um cliente e gera um "relatório de status" (com cálculo de juros por atraso).
- Gera um relatório geral de todos os clientes, com filtro por status.
- Aplica desconto no saldo de um cliente.
- Faz um "login" de administrador (não use isso como referência de segurança, por favor).

Os dados dos clientes ficam num dicionário em memória (`d1`), simulando um banco de dados.

## Estrutura do projeto

```
legacy-api/
└── sistema_legado.py   # tudo. literalmente tudo está aqui.
```

Sim, é um único arquivo. Sim, é assim de propósito.

## Como rodar

Requer apenas Python 3 (sem dependências externas — nem isso o "Fulano" quis instalar).

```bash
python sistema_legado.py
```

Isso vai:

1. Fazer login de admin.
2. Buscar e imprimir o relatório de alguns clientes.
3. Aplicar um desconto de teste.
4. Gerar relatórios gerais (com e sem filtro de status).
5. Imprimir um monte de coisa no terminal, porque é assim que este sistema "loga".

## "Débitos técnicos" propositalmente incluídos

Este código foi escrito para servir de material didático de refatoração. Ele contém, de propósito:

- **Arquitetura monolítica**: um único arquivo, sem separação de camadas (sem MVC, sem repositórios, sem services).
- **Mistura de responsabilidades**: acesso a dados, regra de negócio, formatação de string e `print()` de log, tudo dentro das mesmas funções.
- **Estado global**: `cache_clientes`, `contador_chamadas`, `ultimo_erro`.
- **Nomenclatura ruim**: `d1`, `temp_var`, `x`, `k`.
- **Valores hardcoded**: string de conexão, chave de API, usuário/senha de admin, URL de serviço externo.
- **Sem type hints e sem docstrings** em lugar nenhum.
- **Tratamento de exceção genérico** (`except Exception: pass`), escondendo erros silenciosamente.
- **Lógica fortemente acoplada**, difícil de testar isoladamente — a função de relatório geral chama a função de status individual dentro de um loop, misturando side effects e cálculo.

**Não use este código como referência de como escrever software.** Ele existe para ser refatorado.

## Objetivo da demonstração

A ideia é usar este repositório como ponto de partida para, com auxílio de IA, evoluir o código para:

- Separação clara de responsabilidades (camadas de dados, domínio, apresentação).
- Remoção de estado global e valores hardcoded (uso de variáveis de ambiente / config).
- Tipagem estática e docstrings.
- Tratamento de exceções específico e significativo.
- Exposição das funcionalidades como ferramentas de um **servidor MCP**, permitindo que agentes de IA consultem clientes e gerem relatórios de forma padronizada.

## Aviso

Credenciais, chaves de API e URLs presentes neste código são **fictícias**, criadas apenas para fins de demonstração. Não faça isso em produção. Nunca.
