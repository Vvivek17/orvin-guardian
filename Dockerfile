FROM node:20-bookworm-slim AS web
WORKDIR /web
COPY web/package*.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.12-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app/backend GUARDIAN_DATA_DIR=/app/data PORT=8000
RUN apt-get update && apt-get install -y --no-install-recommends git ca-certificates && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --create-home guardian
WORKDIR /app
COPY backend/requirements-guardian.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY --chown=guardian:guardian backend/ /app/backend/
COPY --from=web --chown=guardian:guardian /web/dist /app/web/dist
RUN mkdir -p /app/data && chown guardian:guardian /app/data
USER guardian
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=4s --start-period=10s CMD python -c "import os,urllib.request;urllib.request.urlopen('http://127.0.0.1:'+os.getenv('PORT','8000')+'/health',timeout=3)"
CMD ["sh", "-c", "exec uvicorn guardian.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
