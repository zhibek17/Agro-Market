from pyspark.sql import SparkSession
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.regression import LinearRegression

def main():
    spark = SparkSession.builder.appName("TrainPriceModel").getOrCreate()

    df = spark.read.parquet("spark-output/price_features")

    # Вектор признаков
    assembler = VectorAssembler(
        inputCols=[
            "temperature",
            "precipitation",
            "humidity",
            "transport_cost",
            "fuel_price",
            "usd_rate"
        ],
        outputCol="features"
    )

    final_df = assembler.transform(df).select("features", "label")

    # Модель
    lr = LinearRegression(featuresCol="features", labelCol="label")
    model = lr.fit(final_df)

    print("RMSE:", model.summary.rootMeanSquaredError)
    print("R2:", model.summary.r2)

    # сохраняем модель
    model.save("spark-output/model/price_regression")

    spark.stop()

if __name__ == "__main__":
    main()
