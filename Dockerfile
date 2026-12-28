FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY pyproject.toml README.md ./
COPY src ./src

RUN python -m pip install --no-cache-dir . \
    && groupadd --system --gid 10001 sprice \
    && useradd --system --uid 10001 --gid sprice --no-create-home sprice

ENV SPRICE_HOST=0.0.0.0 \
    SPRICE_PORT=8080

USER 10001:10001

EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "from urllib.request import urlopen; urlopen('http://127.0.0.1:8080/api/health', timeout=2).read()" || exit 1

ENTRYPOINT ["sprice"]
CMD ["--host", "0.0.0.0", "--port", "8080"]
