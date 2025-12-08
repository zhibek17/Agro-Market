from pyspark.sql import SparkSession
from pyspark.ml.feature import VectorAssembler
from pyspark.ml.regression import LinearRegressionModel

def main():
    spark = SparkSession.builder.appName("PricePrediction").getOrCreate()

    df = spark.read.parquet("spark-output/price_features")

    model = LinearRegressionModel.load("spark-output/model/price_regression")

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

    df = assembler.transform(df)

    prediction_df = model.transform(df)

    prediction_df.select(
        "product_id",
        "region_id",
        "label",
        "prediction"
    ).write.mode("overwrite").parquet("spark-output/predictions")

    spark.stop()

if __name__ == "__main__":
    main()
