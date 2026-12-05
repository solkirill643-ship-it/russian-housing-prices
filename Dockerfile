# Воспроизводимое окружение: Java 17 + Python 3.12 + PySpark 4.0.1
FROM python:3.12-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-17-jre-headless curl procps \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
ENV SPARK_LOCAL_IP=127.0.0.1 \
    PYTHONDONTWRITEBYTECODE=1

# Данные и результаты монтируются с хоста, чтобы не терять их при удалении контейнера
VOLUME ["/app/data", "/app/results"]

# По умолчанию: полный прогон (загрузка, Spark, графики, проверка)
CMD ["bash", "scripts/run.sh"]
