# ─── Build stage ──────────────────────────────────────────────────────────────
FROM python:3.12-slim AS base

# System deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Working directory
WORKDIR /app

# Install Python dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY app.py extractor.py mapper.py ./
COPY templates/ ./templates/

# Create temp dirs
RUN mkdir -p /tmp/uploads

# ─── Runtime config ───────────────────────────────────────────────────────────
ENV PYTHONUNBUFFERED=1 \
    PORT=5000 \
    GEMINI_MODEL=gemini-2.0-flash

EXPOSE 5000

# Use gunicorn for production; 2 workers is enough for a single-node demo
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--timeout", "120", "app:app"]
