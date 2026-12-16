FROM python:3.14.3-slim

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

EXPOSE 8000

# compose adds --reload for local dev; the image itself runs the production server
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
