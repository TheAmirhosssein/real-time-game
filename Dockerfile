FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

COPY requirements-server.txt .
RUN pip install --no-cache-dir -r requirements-server.txt

COPY core_duel ./core_duel

EXPOSE 8000
CMD ["uvicorn", "core_duel.server.app:app", "--host", "0.0.0.0", "--port", "8000"]
