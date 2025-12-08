

from pyspark.sql import SparkSession
from pyspark.ml.feature import VectorAssembler, StringIndexer, OneHotEncoder
from pyspark.ml.regression import RandomForestRegressor, LinearRegression
from pyspark.ml.classification import RandomForestClassifier
from pyspark.ml.evaluation import RegressionEvaluator, MulticlassClassificationEvaluator
from pyspark.ml import Pipeline
from pyspark.sql.functions import col, lag, avg as spark_avg, when
from pyspark.sql.window import Window
import logging

logger = logging.getLogger(__name__)

class MLPipeline:
    def __init__(self, spark_config):
        self.spark = SparkSession.builder \
            .appName("ML_Pipeline") \
            .master(spark_config['master']) \
            .config("spark.jars", "/path/to/postgresql-jdbc.jar") \
            .getOrCreate()
        
        self.greenplum_config = {
            "url": "jdbc:postgresql://greenplum:5432/bigdata_dwh",
            "driver": "org.postgresql.Driver",
            "user": "gpadmin",
            "password": "greenplum123"
        }
    
    def load_data(self):
        """Загрузка данных из DWH"""
        df = self.spark.read \
            .format("jdbc") \
            .option("url", self.greenplum_config["url"]) \
            .option("dbtable", """
                (SELECT 
                    fm.price,
                    fm.quantity,
                    fm.revenue,
                    dp.category,
                    dr.country,
                    dr.region,
                    dd.month,
                    dd.day_of_week,
                    dd.quarter
                FROM dwh.fact_metrics fm
                JOIN dwh.dim_product dp ON fm.product_key = dp.product_key
                JOIN dwh.dim_region dr ON fm.region_key = dr.region_key
                JOIN dwh.dim_date dd ON fm.date_key = dd.date_key
                ORDER BY dd.date) as metrics
            """) \
            .option("user", self.greenplum_config["user"]) \
            .option("password", self.greenplum_config["password"]) \
            .load()
        
        logger.info(f"Loaded {df.count()} records for ML")
        return df
    
    def feature_engineering(self, df):
        """Создание признаков"""
        # Lag-признаки (прошлые значения)
        window_spec = Window.partitionBy("category", "region").orderBy("month")
        
        df = df.withColumn("price_lag_1", lag("price", 1).over(window_spec))
        df = df.withColumn("price_lag_2", lag("price", 2).over(window_spec))
        
        # Moving average
        window_ma = Window.partitionBy("category").orderBy("month").rowsBetween(-3, 0)
        df = df.withColumn("price_ma_3", spark_avg("price").over(window_ma))
        
        # Удаление NaN
        df = df.na.drop()
        
        # Целевая переменная для регрессии
        df = df.withColumn("target_price", col("price"))
        
        # Классы для классификации (рост/падение/стабильно)
        df = df.withColumn(
            "price_change_class",
            when(col("price") > col("price_lag_1") * 1.05, "increase")
            .when(col("price") < col("price_lag_1") * 0.95, "decrease")
            .otherwise("stable")
        )
        
        return df
    
    def build_regression_pipeline(self):
        """Построение пайплайна регрессии"""
        # Индексирование категориальных признаков
        category_indexer = StringIndexer(inputCol="category", outputCol="category_idx")
        country_indexer = StringIndexer(inputCol="country", outputCol="country_idx")
        region_indexer = StringIndexer(inputCol="region", outputCol="region_idx")
        
        # One-Hot Encoding
        category_encoder = OneHotEncoder(inputCol="category_idx", outputCol="category_vec")
        country_encoder = OneHotEncoder(inputCol="country_idx", outputCol="country_vec")
        
        # Сборка вектора признаков
        feature_cols = [
            "category_vec", "country_vec",
            "month", "day_of_week", "quarter",
            "price_lag_1", "price_lag_2", "price_ma_3",
            "quantity"
        ]
        
        assembler = VectorAssembler(inputCols=feature_cols, outputCol="features")
        
        # Модель
        rf_regressor = RandomForestRegressor(
            featuresCol="features",
            labelCol="target_price",
            numTrees=100,
            maxDepth=10
        )
        
        # Pipeline
        pipeline = Pipeline(stages=[
            category_indexer, country_indexer, region_indexer,
            category_encoder, country_encoder,
            assembler,
            rf_regressor
        ])
        
        return pipeline
    
    def build_classification_pipeline(self):
        """Построение пайплайна классификации"""
        category_indexer = StringIndexer(inputCol="category", outputCol="category_idx")
        country_indexer = StringIndexer(inputCol="country", outputCol="country_idx")
        
        # Индексирование целевой переменной
        label_indexer = StringIndexer(inputCol="price_change_class", outputCol="label")
        
        category_encoder = OneHotEncoder(inputCol="category_idx", outputCol="category_vec")
        country_encoder = OneHotEncoder(inputCol="country_idx", outputCol="country_vec")
        
        feature_cols = [
            "category_vec", "country_vec",
            "month", "day_of_week",
            "price_lag_1", "price_lag_2"
        ]
        
        assembler = VectorAssembler(inputCols=feature_cols, outputCol="features")
        
        rf_classifier = RandomForestClassifier(
            featuresCol="features",
            labelCol="label",
            numTrees=100,
            maxDepth=10
        )
        
        pipeline = Pipeline(stages=[
            category_indexer, country_indexer, label_indexer,
            category_encoder, country_encoder,
            assembler,
            rf_classifier
        ])
        
        return pipeline
    
    def train_and_evaluate(self, df):
        """Обучение и оценка моделей"""
        # Split data
        train_df, test_df = df.randomSplit([0.8, 0.2], seed=42)
        
        # ===== РЕГРЕССИЯ =====
        logger.info("Training regression model...")
        regression_pipeline = self.build_regression_pipeline()
        regression_model = regression_pipeline.fit(train_df)
        
        # Предсказания
        predictions = regression_model.transform(test_df)
        
        # Метрики регрессии
        evaluator_rmse = RegressionEvaluator(
            labelCol="target_price",
            predictionCol="prediction",
            metricName="rmse"
        )
        evaluator_mae = RegressionEvaluator(
            labelCol="target_price",
            predictionCol="prediction",
            metricName="mae"
        )
        evaluator_r2 = RegressionEvaluator(
            labelCol="target_price",
            predictionCol="prediction",
            metricName="r2"
        )
        
        rmse = evaluator_rmse.evaluate(predictions)
        mae = evaluator_mae.evaluate(predictions)
        r2 = evaluator_r2.evaluate(predictions)
        
        logger.info(f"Regression Metrics - RMSE: {rmse:.2f}, MAE: {mae:.2f}, R²: {r2:.3f}")
        
        # ===== КЛАССИФИКАЦИЯ =====
        logger.info("Training classification model...")
        classification_pipeline = self.build_classification_pipeline()
        classification_model = classification_pipeline.fit(train_df)
        
        # Предсказания
        class_predictions = classification_model.transform(test_df)
        
        # Метрики классификации
        evaluator_acc = MulticlassClassificationEvaluator(
            labelCol="label",
            predictionCol="prediction",
            metricName="accuracy"
        )
        evaluator_f1 = MulticlassClassificationEvaluator(
            labelCol="label",
            predictionCol="prediction",
            metricName="f1"
        )
        
        accuracy = evaluator_acc.evaluate(class_predictions)
        f1 = evaluator_f1.evaluate(class_predictions)
        
        logger.info(f"Classification Metrics - Accuracy: {accuracy:.3f}, F1: {f1:.3f}")
        
        # Сохранение моделей
        regression_model.write().overwrite().save("/models/regression_model")
        classification_model.write().overwrite().save("/models/classification_model")
        
        return {
            'rmse': rmse,
            'mae': mae,
            'r2': r2,
            'accuracy': accuracy,
            'f1': f1
        }
    
    def run(self):
        """Запуск ML пайплайна"""
        try:
            logger.info("Starting ML Pipeline")
            
            # 1. Загрузка данных
            df = self.load_data()
            
            # 2. Feature Engineering
            df = self.feature_engineering(df)
            
            # 3. Обучение и оценка
            metrics = self.train_and_evaluate(df)
            
            logger.info(f"ML Pipeline completed. Metrics: {metrics}")
            
            return metrics
            
        except Exception as e:
            logger.error(f"ML Pipeline failed: {e}")
            raise
        finally:
            self.spark.stop()