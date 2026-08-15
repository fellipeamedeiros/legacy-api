# Imagem para execução do servidor MCP como serviço HTTP (ex: Cloud Run).
FROM python:3.12-slim

WORKDIR /app

# Instala dependências primeiro para aproveitar o cache de camadas do Docker.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

# Cloud Run injeta a variável PORT em tempo de execução; o default aqui
# é usado apenas para execução local do container.
ENV MCP_TRANSPORT=streamable-http \
    PORT=8080

# Usuário não-root por boa prática de segurança.
RUN useradd --create-home --uid 1000 appuser
USER appuser

EXPOSE 8080

CMD ["python", "-m", "app.mcp_server"]
