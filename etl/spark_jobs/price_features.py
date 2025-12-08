from pyspark.sql import SparkSession
from pyspark.sql.functions import col, avg, when

def main():
    spark = SparkSession.builder \
        .appName("PriceFeaturesJob") \
        .getOrCreate()

    # Загружаем таблицы из DWH (PostgreSQL/Greenplum)
    url = "jdbc:postgresql://localhost:5432/agro_dwh"
    props = {
        "user": "postgres",
        "password": "1234",
        "driver": "org.postgresql.Driver"
    }

    price = spark.read.jdbc(url=url, table="dwh_price_record", properties=props)
    weather = spark.read.jdbc(url=url, table="dwh_weather_record", properties=props)
    logistics = spark.read.jdbc(url=url, table="dwh_logistics_cost", properties=props)
    currency = spark.read.jdbc(url=url, table="dwh_currency_rate", properties=props)

    # Join по региону + дате
    df = (
        price
        .join(weather, ["region_id", "date"], "left")
        .join(logistics, ["region_id"], "left")
        .join(currency, ["date"], "left")
    )

    # Фичи
    features = df.select(
        "product_id",
        "region_id",
        col("price").alias("label"),
        "temperature",
        "precipitation",
        "humidity",
        "transport_cost",
        "fuel_price",
        "usd_rate"
    )

    # сохраняем как parquet
    features.write.mode("overwrite").parquet("spark-output/price_features")

    spark.stop()

if __name__ == "__main__":
    main()
