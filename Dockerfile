FROM python:3.11-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GATELOOP_WORKSPACE=/workspace \
    GATELOOP_STATE_DIR=/data

RUN groupadd --system gateloop && useradd --system --gid gateloop --create-home gateloop
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN pip install --no-cache-dir .
RUN mkdir -p /workspace /data && chown -R gateloop:gateloop /app /workspace /data
USER gateloop
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')"
CMD ["gateloop", "serve", "--host", "0.0.0.0", "--port", "8000"]

