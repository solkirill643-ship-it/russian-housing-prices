#!/usr/bin/env bash
# Пересборка PNG-диаграмм из исходников Graphviz и графиков из JSON-витрин.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")"
for f in *.dot; do dot -Tpng -Gdpi=150 "$f" -o "../img/${f%.dot}.png"; done
python3 charts.py
