# syntax=docker/dockerfile:1

# 1. Build da SPA. O Node não vai para a imagem final.
FROM node:26-slim AS frontend-build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# 2. Base Python
FROM python:3.15-slim AS python-base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1
WORKDIR /app
COPY requirements.txt ./
RUN pip install -r requirements.txt

# 3. Desenvolvimento (docker-compose.yml monta o código em /app)
FROM python-base AS backend-dev
COPY requirements-dev.txt ./
RUN pip install -r requirements-dev.txt
COPY . .
ENTRYPOINT ["sh", "/app/entrypoint.sh"]
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]

# 4. Produção (alvo padrão)
FROM python-base AS backend
RUN useradd --system --uid 10001 --home-dir /app app
COPY . .
COPY --from=frontend-build /app/frontend/dist ./frontend/dist
RUN mkdir -p /app/media /app/staticfiles && chown app /app/media /app/staticfiles
# Informada por GET /api/v1/auth/session/ (ex.: o SHA do commit).
ARG BUILD_VERSION=dev
ENV BUILD_VERSION=$BUILD_VERSION
USER app
EXPOSE 8000
ENTRYPOINT ["sh", "/app/entrypoint.sh"]
CMD ["gunicorn", "core.wsgi:application", "--bind", "0.0.0.0:8000", \
     "--workers", "3", "--worker-class", "gthread", "--threads", "2", "--timeout", "60"]
