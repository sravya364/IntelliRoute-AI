FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app

WORKDIR /app

COPY backend/requirements.lock.txt /tmp/requirements.txt

RUN pip install --no-cache-dir -r /tmp/requirements.txt

RUN groupadd --system appgroup \
    && useradd --system --gid appgroup appuser \
    && mkdir -p /app/data \
    && chown appuser:appgroup /app/data

COPY backend/app /app/backend/app
COPY backend/__init__.py /app/backend/__init__.py
COPY datasets /app/datasets
COPY benchmarks /app/benchmarks

ENV DATABASE_PATH=/app/data/intelliroute.db

USER appuser

EXPOSE 8001

CMD ["python", "-m", "uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8001"]
