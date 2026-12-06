FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    APP_SETTINGS=production

WORKDIR /app

# Install dependencies first to leverage Docker layer caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 5000

# Create tables (idempotent) then serve with gunicorn.
CMD ["sh", "-c", "flask --app wsgi:app init-db && gunicorn --bind 0.0.0.0:5000 --workers 3 wsgi:app"]
