# ---- Stage 1: install dependencies (build tools stay in this stage) ----
FROM python:3.13-slim AS deps
WORKDIR /build
COPY requirements.txt .
# --prefix puts packages in /install so the next stage can copy just them
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---- Stage 2: the small runtime image ----
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# Run as an unprivileged user, never root
RUN useradd --create-home --uid 10001 app
WORKDIR /app

COPY --from=deps /install /usr/local
# Copy code LAST: code changes often, deps rarely, so the layers above stay cached
COPY app/ ./app/

# CI passes the git commit SHA here, so GET / tells you exactly what is running
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}

USER 10001
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/healthz', timeout=2)"]

# Exec form: uvicorn is PID 1 and receives SIGTERM directly -> graceful shutdown
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
