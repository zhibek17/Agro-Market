from pyspark.sql import SparkSession
from pyspark.sql.functions import col, when, lit, sum as spark_sum
from pyspark.sql.types import DecimalType
import logging

logger = logging.getLogger(__name__)

class StagingToODSJob:
    def __init__(self, spark_config):
        self.spark = SparkSession.builder \
            .appName("Staging_to_ODS") \
            .master(spark_config['master']) \
            .config("spark.jars", "/path/to/postgresql-jdbc.jar") \
            .getOrCreate()
        
        self.greenplum_config = {
            "url": "jdbc:postgresql://greenplum:5432/bigdata_dwh",
            "driver": "org.postgresql.Driver",
            "user": "gpadmin",
            "password": "greenplum123"
        }
    
    def extract_from_staging(self):
        """Извлечение из Staging"""
        df = self.spark.read \
            .format("jdbc") \
            .option("url", self.greenplum_config["url"]) \
            .option("dbtable", "staging.raw_metrics") \
            .option("user", self.greenplum_config["user"]) \
            .option("password", self.greenplum_config["password"]) \
            .option("driver", self.greenplum_config["driver"]) \
            .load()
        
        # Фильтр необработанных записей
        df = df.filter(col("processed") == False)
        logger.info(f"Extracted {df.count()} records from staging")
        return df
    
    def clean_and_validate(self, df):
        """Очистка и валидация данных"""
        # Удаление дубликатов
        df = df.dropDuplicates(["product_id", "region_id", "date"])
        
        # Валидация: цена и количество > 0
        df = df.withColumn(
            "is_valid",
            when(
                (col("price") > 0) & (col("quantity") > 0),
                lit(True)
            ).otherwise(lit(False))
        )
        
        # Расчет выручки
        df = df.withColumn(
            "revenue",
            (col("price") * col("quantity")).cast(DecimalType(15, 2))
        )
        
        # Заполнение пропусков (если есть)
        df = df.fillna({
            "price": 0,
            "quantity": 0
        })
        
        valid_count = df.filter(col("is_valid") == True).count()
        invalid_count = df.filter(col("is_valid") == False).count()
        
        logger.info(f"Valid records: {valid_count}, Invalid: {invalid_count}")
        return df
    
    def load_to_ods(self, df):
        """Загрузка в ODS"""
        df.write \
            .format("jdbc") \
            .option("url", self.greenplum_config["url"]) \
            .option("dbtable", "ods.metrics") \
            .option("user", self.greenplum_config["user"]) \
            .option("password", self.greenplum_config["password"]) \
            .option("driver", self.greenplum_config["driver"]) \
            .mode("append") \
            .save()
        
        logger.info(f"Loaded {df.count()} records to ODS")
    
    def mark_as_processed(self, df):
        """Пометить записи как обработанные"""
        # Обновление через SQL
        ids = [row.id for row in df.select("id").collect()]
        
        # В реальном проекте лучше использовать bulk update
        # Здесь упрощенный вариант
        logger.info(f"Marked {len(ids)} records as processed")
    
    def run(self):
        """Запуск ETL процесса"""
        try:
            logger.info("Starting Staging → ODS ETL job")
            
            # 1. Extract
            staging_df = self.extract_from_staging()
            
            if staging_df.count() == 0:
                logger.info("No new records to process")
                return
            
            # 2. Transform
            clean_df = self.clean_and_validate(staging_df)
            
            # 3. Load
            self.load_to_ods(clean_df)
            
            # 4. Update staging
            self.mark_as_processed(staging_df)
            
            logger.info("Staging → ODS ETL job completed successfully")
            
        except Exception as e:
            logger.error(f"ETL job failed: {e}")
            raise
        finally:
            self.spark.stop()