# 1. Use slim base image to save ~700MB base size
FROM python:3.11-slim

WORKDIR /app

# 2. Install minimal build dependencies and clean apt cache immediately
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir --upgrade pip setuptools wheel

# 3. Use --no-cache-dir on PyTorch to avoid storing duplicate wheels
RUN pip install --no-cache-dir torch==2.3.1 --index-url https://download.pytorch.org/whl/cpu

# 4. Copy and install requirements with no cache
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app:$PYTHONPATH

CMD ["python", "cli.py"]
