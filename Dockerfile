# Image for running the MCP server as an HTTP service (e.g. Cloud Run).
FROM python:3.12-slim

WORKDIR /app

# Install dependencies first to take advantage of Docker's layer cache.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

# Cloud Run injects the PORT variable at runtime; the default here is
# only used when running the container locally.
ENV MCP_TRANSPORT=streamable-http \
    PORT=8080

# Non-root user as a security best practice.
RUN useradd --create-home --uid 1000 appuser
USER appuser

EXPOSE 8080

CMD ["python", "-m", "app.mcp_server"]
