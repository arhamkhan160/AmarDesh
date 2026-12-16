FROM python:3.11-slim
WORKDIR /app

COPY shared /app/shared
COPY services/notification-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/notification-service/app /app/app

ENV PYTHONPATH=/app
EXPOSE 8000
# --host "": asyncio opens IPv4 and IPv6 sockets (Railway private network is IPv6)
CMD ["uvicorn", "app.main:app", "--host", "", "--port", "8000"]
