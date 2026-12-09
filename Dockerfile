FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
COPY web ./web
RUN useradd -m appuser && mkdir -p /data && chown -R appuser /app /data
USER appuser
EXPOSE 8000
# 1 worker: SQLite com um processo escritor (ADR-003)
CMD ["uvicorn", "app.main:app_factory", "--factory", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
