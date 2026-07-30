FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
        docker.io docker-compose-plugin curl \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app/conductor
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app/conductor/

WORKDIR /app
ENV PYTHONPATH=/app
ENV PROSPER_WORKSPACE=/workspace

ENTRYPOINT ["python", "-m", "conductor"]
CMD ["--help"]
