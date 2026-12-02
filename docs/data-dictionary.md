# Словарь данных

## Исходные файлы (`data/raw/`)

| Файл | Разделитель | Многострочные поля | Байт |
|---|---|---|---|
| `real_property_deals_russia_2024-2026.csv` | `,` | да | 1 330 536 491 |
| `gisgkh_20260917.csv` | `;` | да | 584 316 632 |
| `cian_2024_2025.csv` | `,` | нет | 278 191 340 |

### Сделки: 17 столбцов, используются 12
Все столбцы: `number`, `okato`, `region_code`, `district`, `city`, `quarter_cad_number`, `street`, `realestate_type_code`, `wall_material_code`, `year_build`, `floor`, `purpose_code`, `area`, `period_start_date`, `deal_price`, `currency`, `doc_type`.
Используются: `region_code`, `period_start_date`, `doc_type` (ДКП, ДДУ), `number` (договоров в строке), `realestate_type_code` («Помещения»), `purpose_code` («Жилое»), `currency` («рубль»), `district`, `city`, `quarter_cad_number`, `area`, `deal_price`.

### Жилфонд: не менее 20 столбцов, используются 7
Начало заголовка: `full_address`, `region_name`, `region_oktmo`, `region_okato`, `municipality_oktmo`, `municipality_okato`, `postal_code`, `latitude`, `longitude`, `qc_geo`, `timezone`, `flats`, `fias_id`, `cadastral_number`, `gisgkh_guid`, `house_type`, `life_cycle_stage`, `comissioning_year`, `building_year`, `plan_series`, … Используются: `gisgkh_guid`, `region_name`, `house_type` («Многоквартирный»), `condition`, `cadastral_number`, `building_year`, `deterioration`.

### Циан: 59 столбцов, используются 4
Начало заголовка: `cluster_id`, `city_name`, `category`, `boundary`, `months`, `nearest_metro_distance`, `city_center_distance`, `bus_stops`, `property_listings_total`, `prices_25`, `prices_50`, `prices_75`, … Используются: `city_name` (английское название), `category` (`flat sale`, `flat rent`), `months` (строка со списком месяцев в одинарных кавычках), `prices_50_meter` (медиана цены за метр в геокластере).

## Промежуточный слой: `data/processed/dkp.parquet`
Колонки: `region`, `quarter`, `contract`, `district`, `city`, `cad_quarter`, `area`, `price_per_m2`. 24 файла, разбиение по `region`, `quarter`, `cad_quarter`.

## Витрины (`results/`)
Образцы записей: `docs/schemas/*.example.json`.

| Файл | Содержание |
|---|---|
| 01_quality | аудит по региону и кварталу: строки, группы, пригодные ДКП и ДДУ, счётчики ошибок |
| 02_quarterly_regions | квартальные квартили цены по регионам (n ≥ 30) |
| 03_northwest_cities | то же по городам Северо-Запада |
| 04_contract_types | ДКП и ДДУ по кварталам с II кв. 2025 |
| 05_housing_coverage | покрытие жилфонда кадастровым кварталом |
| 06_join_coverage | покрытие соединения цен и домов |
| 07_focus_blocks | кварталы Петербурга и Ленобласти с ценами и жилфондом |
| 08_cian_coverage | число записей Циан по городам и категориям |
| 09_spb_offer_vs_contract | Петербург: сделки и предложения |
| 10, 13, 15 | время этапов, секунды |
| 11_matched_panel | сопоставимые группы, охват, бутстрэп |
| 12_housing_associations | корреляции цены и жилфонда |
| 14_benchmark_*_worker | замеры масштабирования |
| 16_national_quarterly | общероссийский ряд |
| 17_filter_sensitivity | три сценария очистки |
| 18_city_source_comparison | сделки и Циан по городам и годам |
| 19_statistical_price_flags | флаги Тьюки |
| 20_geography_summary | сводка для графика географии |
| inputs | манифест входных файлов |

## Правила
Основная выборка: ДКП, жилые помещения, один договор в строке, рубли, площадь 10–400 м², цена 5 000–2 000 000 ₽/м². Порог публикации групп — 30 наблюдений. Кадастровый квартал — часть номера вида `NN:NN:N…N`, район — первые две части.
