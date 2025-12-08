from pyspark.sql import SparkSession
from pyspark.sql.functions import from_json, col
from pyspark.sql.types import StructType, StructField, StringType, DoubleType

# Параметры PostgreSQL внутри docker-compose
PG_URL = "jdbc:postgresql://postgres:5432/staging_db"
PG_USER = "postgres"
PG_PASSWORD = "postgres"
TABLE = "stg_prices"

# Создаем Spark-сессию
spark = (
    SparkSession.builder
    .appName("KafkaToPostgres")
    .config("spark.jars", "/opt/bitnami/spark/jars/postgresql-42.6.0.jar")
    .getOrCreate()
)

# Схема JSON сообщений от Kafka producer
schema = StructType([
    StructField("product", StringType()),
    StructField("region", StringType()),
    StructField("date", StringType()),
    StructField("price", DoubleType()),
    StructField("volume", DoubleType())
])

# Подключаемся к Kafka
df = (
    spark.readStream
    .format("kafka")
    .option("kafka.bootstrap.servers", "kafka:9092")  # имя контейнера Kafka
    .option("subscribe", "prices_topic")
    .load()
)

# Преобразуем JSON → таблица Spark
json_df = df.select(
    from_json(col("value").cast("string"), schema).alias("data")
).select("data.*")

# Функция для записи отдельных batch-частей
def write_to_pg(batch_df, batch_id):
    print(f"👉 Writing batch {batch_id} to PostgreSQL...")
    batch_df.write \
        .format("jdbc") \
        .option("url", PG_URL) \
        .option("dbtable", TABLE) \
        .option("user", PG_USER) \
        .option("password", PG_PASSWORD) \
        .mode("append") \
        .save()

# Запуск стриминга
(
    json_df.writeStream
    .foreachBatch(write_to_pg)
    .outputMode("update")
    .start()
    .awaitTermination()
)
