FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY alembic.ini index.html ./
COPY migracoes migracoes
COPY radar radar
COPY api api
COPY pagina pagina

RUN useradd --no-create-home radar
USER radar

ENV PYTHONPATH=/app
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn api.principal:app --host 0.0.0.0 --port 8000"]
