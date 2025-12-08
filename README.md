# Big Data Analytics Platform

Полнофункциональная аналитическая платформа с:
- **Greenplum** (DWH)
- **Apache Kafka** (Real-time streaming)
- **Apache Spark** (ETL & ML)
- **Django** (Backend & API)
- **Celery** (Task scheduling)

## Архитектура

```
Источники данных → Kafka → Staging → ODS → DWH (Greenplum)
                                              ↓
                                         Spark ML
                                              ↓
                                      Django REST API
                                              ↓
                                        Web Dashboard
```

## Установка и запуск

### 1. Клонирование и установка зависимостей

```bash
git clone <your-repo>
cd bigdata_platform
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate  # Windows

pip install -r requirements.txt
```

### 2. Настройка .env файла

Создайте файл `.env` в корне проекта:

```env
SECRET_KEY=your-django-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

GREENPLUM_HOST=localhost
GREENPLUM_PORT=5432
GREENPLUM_NAME=bigdata_dwh
GREENPLUM_USER=gpadmin
GREENPLUM_PASSWORD=greenplum123

KAFKA_BOOTSTRAP_SERVERS=localhost:9092
KAFKA_TOPIC_RAW_DATA=raw_metrics
KAFKA_TOPIC_PROCESSED=processed_metrics
KAFKA_GROUP_ID=bigdata_consumer_group

REDIS_URL=redis://localhost:6379/0

SPARK_MASTER=local[*]
SPARK_APP_NAME=BigDataPlatform
```

### 3. Запуск инфраструктуры через Docker

```bash
docker-compose up -d
```

Это запустит:
- Greenplum (PostgreSQL)
- Kafka + Zookeeper
- Redis

### 4. Инициализация базы данных

```bash
# Создание схем в Greenplum
python manage.py dbshell

CREATE SCHEMA staging;
CREATE SCHEMA ods;
CREATE SCHEMA dwh;

\q

# Миграции Django
python manage.py makemigrations
python manage.py migrate

# Создание суперпользователя
python manage.py createsuperuser
```

### 5. Заполнение тестовыми данными

```bash
# Создать management command для генерации данных
python manage.py generate_test_data
```

### 6. Запуск Kafka Consumer (в отдельном терминале)

```bash
python manage.py consume_kafka
```

### 7. Запуск Celery Worker (в отдельном терминале)

```bash
celery -A config worker -l info
```

### 8. Запуск Celery Beat (в отдельном терминале)

```bash
celery -A config beat -l info
```

### 9. Запуск Django сервера

```bash
python manage.py runserver
```

### 10. Открыть дашборд

Откройте браузер: http://localhost:8000

## API Endpoints

### Fast Queries
- `GET /api/top3/products/` - Top-3 продукты
- `GET /api/top3/regions/` - Top-3 регионы
- `GET /api/metrics/max/` - Максимальное значение

### OLAP
- `GET /api/olap/rollup/` - ROLLUP агрегация
- `GET /api/olap/drilldown/` - DRILLDOWN навигация

### ML
- `GET /api/ml/metrics/` - ML метрики (RMSE, MAE, R², Confusion Matrix)
- `GET /api/ml/forecast/` - Прогнозы

### Документация API
- Swagger: http://localhost:8000/swagger/
- ReDoc: http://localhost:8000/redoc/

## Запуск ETL вручную

```bash
# Staging → ODS
python manage.py run_etl staging_to_ods

# ODS → DWH
python manage.py run_etl ods_to_dwh

# ML Pipeline
python manage.py run_ml_pipeline
```

## Структура DWH (Greenplum)

### Измерения (Dimensions)
- `dwh.dim_product` - Продукты
- `dwh.dim_region` - Регионы
- `dwh.dim_date` - Календарь

### Факты (Facts)
- `dwh.fact_metrics` - Метрики (цена, количество, выручка)
-