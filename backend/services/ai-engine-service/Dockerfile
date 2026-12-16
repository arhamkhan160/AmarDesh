FROM python:3.11-slim
WORKDIR /app

# libgl1/libglib2.0-0: Pillow/onnxruntime transitive runtime needs on slim.
RUN apt-get update && apt-get install -y --no-install-recommends \
      libgl1 libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY shared /app/shared
COPY services/ai-engine-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY services/ai-engine-service/app /app/app

ENV PYTHONPATH=/app
EXPOSE 8000
# --host "": asyncio opens IPv4 and IPv6 sockets (Railway private network is IPv6)
CMD ["uvicorn", "app.main:app", "--host", "", "--port", "8000"]
