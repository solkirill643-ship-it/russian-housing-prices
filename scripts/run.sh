#!/usr/bin/env bash
# Полный прогон: загрузка -> очистка и витрины (Spark) -> исследования -> графики -> проверка.
# Использование: bash scripts/run.sh [каталог_данных] [каталог_результатов]
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
raw="${1:-$root/data/raw}"
output="${2:-$root/results}"
stage="${STAGE_DIR:-$root/data/processed/dkp.parquet}"
export SPARK_LOCAL_IP="${SPARK_LOCAL_IP:-127.0.0.1}"
export PYSPARK_PYTHON="${PYSPARK_PYTHON:-python3}"
export PYTHONDONTWRITEBYTECODE=1
export MPLCONFIGDIR="${MPLCONFIGDIR:-${TMPDIR:-/tmp}/russia-housing-mpl}"
submit="${SPARK_SUBMIT:-spark-submit}"

# 1. Загрузка с проверкой длины и SHA-256
bash scripts/download.sh "$raw"

# 2. ETL: чтение CSV, аудит качества, очистка, витрины, запись Parquet
"$submit" --master 'local[6]' --driver-memory 3g --conf spark.ui.enabled=false \
  --conf spark.sql.shuffle.partitions=36 src/etl/analyze.py \
  --data "$raw" --output "$output" --stage-deals "$stage"

# 3. Исследования на Parquet: сопоставимые группы, бутстрэп, связь с жилфондом
"$submit" --master 'local[6]' --driver-memory 2g --conf spark.ui.enabled=false \
  --conf spark.sql.shuffle.partitions=24 src/research/research.py \
  --deals "$stage" --results "$output"

# 4. (по желанию) замер горизонтального масштабирования: 1 и 2 воркера Spark Standalone
if [[ "${RUN_BENCHMARK:-0}" == 1 ]]; then
  for workers in 1 2; do
    "$submit" --master "local-cluster[$workers,2,1024]" --driver-memory 2g --executor-memory 1g \
      --executor-cores 2 --conf spark.ui.enabled=false --conf spark.sql.adaptive.enabled=false \
      --conf spark.sql.shuffle.partitions=24 --conf spark.sql.files.maxPartitionBytes=8388608 \
      --conf spark.driver.extraJavaOptions=-XX:ActiveProcessorCount=4 \
      --conf spark.executor.extraJavaOptions=-XX:ActiveProcessorCount=2 \
      src/benchmark/benchmark.py --deals "$stage" \
      --output "$output/14_benchmark_${workers}_worker.json"
  done
fi

# 5. Графики и HTML-страница, затем проверка согласованности витрин
"$PYSPARK_PYTHON" src/reporting/report.py --results "$output" --output "$output/view"
"$PYSPARK_PYTHON" src/reporting/verify.py --results "$output"
