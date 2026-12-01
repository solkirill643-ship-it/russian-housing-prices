# Архитектура

Подробное описание с пояснениями — в [статье](article.md), разделы 3 и 5. Здесь собраны схемы и соответствие компонентов файлам репозитория.

| Компонент | Файл | Вход | Выход |
|---|---|---|---|
| Загрузка и проверка целостности | `scripts/download.sh` | URL зафиксированных ревизий | `data/raw/*.csv` |
| ETL, аудит, витрины 01–09, 17–19 | `src/etl/analyze.py` | CSV | `data/processed/dkp.parquet`, `results/*.json` |
| Сопоставимые группы, бутстрэп, связь с жилфондом | `src/research/research.py` | Parquet, `07_focus_blocks.json` | `11`, `12`, `13`, `16` |
| Замер масштабирования | `src/benchmark/benchmark.py` | Parquet | `14_benchmark_*_worker.json` |
| Графики и HTML | `src/reporting/report.py` | JSON | `results/view/` |
| Проверка согласованности | `src/reporting/verify.py` | JSON | код возврата, сообщение |
| Регрессионные тесты | `tests/test_analysis.py` | — | результат unittest |
| Единый запуск | `scripts/run.sh` | — | всё перечисленное |

Исходники диаграмм — в `docs/diagrams/*.dot` (Graphviz), пересборка: `bash docs/diagrams/build.sh`.

![Архитектура](img/architecture.png)
![Концептуальная модель](img/conceptual_model.png)
![UML-диаграмма данных](img/data_model_uml.png)
![Варианты использования](img/use_cases.png)
![Схема замера масштабирования](img/spark_deployment.png)
