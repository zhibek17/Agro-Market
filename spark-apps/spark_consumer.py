from pyspark.sql import SparkSession
from pyspark.sql.functions import from_json, col, to_date
from pyspark.sql.types import StructType, StructField, StringType, FloatType

# 1. Настройка соединения с БД (имя хоста 'postgres' - из docker-compose)
db_properties = {
    "user": "postgres",
    "password": "postgres",
    "driver": "org.postgresql.Driver"
}
postgres_url = "jdbc:postgresql://postgres:5432/agro"

# 2. Схема данных
schema = StructType([
    StructField("product", StringType(), True),
    StructField("region", StringType(), True),
    StructField("price", StringType(), True),
    StructField("date", StringType(), True)
])

# 3. Инициализация Spark
spark = SparkSession.builder \
    .appName("KafkaSparkConsumer") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")

# 4. Чтение из Kafka
df_raw = spark.readStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "kafka:9093") \
    .option("subscribe", "prices") \
    .option("startingOffsets", "earliest") \
    .load()

# 5. Парсинг и приведение типов
df_parsed = df_raw.selectExpr("CAST(value AS STRING) as json_string") \
    .select(from_json(col("json_string"), schema).alias("data")) \
    .select(
        col("data.product").alias("product_name"),
        col("data.region").alias("region_name"),
        col("data.price").cast("float"),
        to_date(col("data.date")).alias("record_date")
    )

# 6. Функция записи каждого батча в Postgres
def write_to_postgres(df, epoch_id):
    # mode="append" добавляет новые строки
    # table="spark_raw_prices" - таблица создастся сама
    df.write.jdbc(url=postgres_url, table="spark_raw_prices", mode="append", properties=db_properties)
    print(f"Batch {epoch_id} saved to DB!")

# 7. Запуск стрима
query = df_parsed.writeStream \
    .foreachBatch(write_to_postgres) \
    .start()

query.awaitTermination()