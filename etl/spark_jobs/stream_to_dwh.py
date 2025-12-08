from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import *

GP_URL = "jdbc:postgresql://greenplum_db:5432/agro_dwh"
GP_USER = "gpadmin"
GP_PASS = "gpadmin"
GP_DRIVER = "org.postgresql.Driver"

KAFKA_BOOTSTRAP = "kafka:9092"
TOPIC = "prices"

# -----------------------------
# 1. Spark Session
# -----------------------------
spark = (
    SparkSession.builder
        .appName("KafkaToGreenplumDWH")
        .getOrCreate()
)

spark.sparkContext.setLogLevel("WARN")

# -----------------------------
# 2. Kafka → Raw Stream
# -----------------------------
raw = (
    spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
        .option("subscribe", TOPIC)
        .load()
)

json_schema = StructType([
    StructField("date", StringType()),
    StructField("product", StringType()),
    StructField("region", StringType()),
    StructField("price", DoubleType()),
    StructField("volume", IntegerType()),
    StructField("temp", DoubleType()),
    StructField("precip", DoubleType()),
    StructField("usd_rate", DoubleType())
])

df = (
    raw.selectExpr("CAST(value AS STRING)")
        .select(F.from_json("value", json_schema).alias("data"))
        .select("data.*")
        .withColumn("date", F.to_date("date"))
)

# -----------------------------
# 3. DIM TABLES HANDLING
# -----------------------------

def upsert_dim(table, key_col, key_value):
    """Возвращает ID записи. Создаёт новую, если нет."""
    existing = spark.read \
        .format("jdbc") \
        .option("url", GP_URL) \
        .option("dbtable", table) \
        .option("user", GP_USER) \
        .option("password", GP_PASS) \
        .option("driver", GP_DRIVER) \
        .load() \
        .filter(F.col(key_col) == key_value)

    rows = existing.collect()

    if rows:
        return rows[0][0]  # id первой строки

    # если не найдено – вставляем
    new_row = spark.createDataFrame([(key_value,)], [key_col])
    new_row.write \
        .format("jdbc") \
        .option("url", GP_URL) \
        .option("dbtable", table) \
        .option("user", GP_USER) \
        .option("password", GP_PASS) \
        .option("driver", GP_DRIVER) \
        .mode("append") \
        .save()

    # перечитать ID
    after = spark.read.format("jdbc") \
        .option("url", GP_URL) \
        .option("dbtable", table) \
        .option("user", GP_USER) \
        .option("password", GP_PASS) \
        .option("driver", GP_DRIVER) \
        .load() \
        .filter(F.col(key_col) == key_value)

    return after.collect()[0][0]

# -----------------------------------------------------
# 4. MAIN WRITE: в fact_weather + fact_currency + fact_sales
# -----------------------------------------------------
def write_to_dwh(batch_df, batch_id):

    rows = batch_df.collect()
    if not rows:
        return

    for r in rows:
        # 1) Dim date
        date_id = upsert_dim("dim_date", "date", r["date"])

        # 2) Dim product
        product_id = upsert_dim("dim_product", "product_name", r["product"])

        # 3) Dim region
        region_id = upsert_dim("dim_region", "region_name", r["region"])

        # ---------------------
        # fact_weather
        # ---------------------
        if r["temp"] is not None:
            weather_df = spark.createDataFrame([(
                date_id,
                region_id,
                r["temp"],
                r["precip"]
            )], ["date_id", "region_id", "temperature", "precipitation"])

            weather_df.write.format("jdbc") \
                .option("url", GP_URL) \
                .option("dbtable", "fact_weather") \
                .option("user", GP_USER) \
                .option("password", GP_PASS) \
                .option("driver", GP_DRIVER) \
                .mode("append") \
                .save()

        # ---------------------
        # fact_currency
        # ---------------------
        if r["usd_rate"] is not None:
            cur_df = spark.createDataFrame([(
                date_id,
                "USD",
                r["usd_rate"]
            )], ["date_id", "currency", "rate"])

            cur_df.write.format("jdbc") \
                .option("url", GP_URL) \
                .option("dbtable", "fact_currency") \
                .option("user", GP_USER) \
                .option("password", GP_PASS) \
                .option("driver", GP_DRIVER) \
                .mode("append") \
                .save()

        # ---------------------
        # fact_sales
        # ---------------------
        sales_df = spark.createDataFrame([(
            date_id,
            product_id,
            1,             # farm_id (можно пока ставить 1, потом сделаем нормальный)
            r["volume"],
            r["price"],
            r["price"] * r["volume"]
        )], ["date_id", "product_id", "farm_id", "quantity", "price", "total_amount"])

        sales_df.write.format("jdbc") \
            .option("url", GP_URL) \
            .option("dbtable", "fact_sales") \
            .option("user", GP_USER) \
            .option("password", GP_PASS) \
            .option("driver", GP_DRIVER) \
            .mode("append") \
            .save()

# -----------------------------
# 5. START STREAM
# -----------------------------
(
    df.writeStream
        .foreachBatch(write_to_dwh)
        .outputMode("append")
        .option("checkpointLocation", "/tmp/checkpoints/dwh")
        .start()
        .awaitTermination()
)
