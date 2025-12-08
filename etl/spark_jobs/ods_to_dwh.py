
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, to_date, year, month, quarter, dayofweek, weekofyear
import logging

logger = logging.getLogger(__name__)

class ODSToDWHJob:
    def __init__(self, spark_config):
        self.spark = SparkSession.builder \
            .appName("ODS_to_DWH") \
            .master(spark_config['master']) \
            .config("spark.jars", "/path/to/postgresql-jdbc.jar") \
            .getOrCreate()
        
        self.greenplum_config = {
            "url": "jdbc:postgresql://greenplum:5432/bigdata_dwh",
            "driver": "org.postgresql.Driver",
            "user": "gpadmin",
            "password": "greenplum123"
        }
    
    def load_dimensions(self):
        """Загрузка измерений"""
        # Загрузка dim_product
        ods_df = self.spark.read \
            .format("jdbc") \
            .option("url", self.greenplum_config["url"]) \
            .option("dbtable", "ods.metrics") \
            .option("user", self.greenplum_config["user"]) \
            .option("password", self.greenplum_config["password"]) \
            .load()
        
        # Уникальные продукты
        products_df = ods_df.select("product_id").distinct()
        
        # SCD Type 1 - простое обновление
        # В реальном проекте: проверка существования и UPDATE/INSERT
        
        logger.info("Dimensions loaded/updated")
    
    def load_dim_date(self):
        """Заполнение календарного измерения"""
        # Генерация дат от 2020 до 2025
        from datetime import datetime, timedelta
        
        dates = []
        start_date = datetime(2020, 1, 1)
        end_date = datetime(2025, 12, 31)
        
        current_date = start_date
        while current_date <= end_date:
            dates.append((
                current_date,
                current_date.day,
                current_date.month,
                (current_date.month - 1) // 3 + 1,  # Quarter
                current_date.year,
                current_date.weekday(),
                current_date.isocalendar()[1],  # Week of year
                current_date.strftime('%B')
            ))
            current_date += timedelta(days=1)
        
        date_df = self.spark.createDataFrame(
            dates,
            ["date", "day", "month", "quarter", "year", "day_of_week", "week_of_year", "month_name"]
        )
        
        # Загрузка в DWH
        date_df.write \
            .format("jdbc") \
            .option("url", self.greenplum_config["url"]) \
            .option("dbtable", "dwh.dim_date") \
            .option("user", self.greenplum_config["user"]) \
            .option("password", self.greenplum_config["password"]) \
            .mode("overwrite") \
            .save()
        
        logger.info("dim_date loaded")
    
    def load_fact_table(self):
        """Загрузка факт-таблицы"""
        # Чтение из ODS
        ods_df = self.spark.read \
            .format("jdbc") \
            .option("url", self.greenplum_config["url"]) \
            .option("dbtable", "ods.metrics") \
            .option("user", self.greenplum_config["user"]) \
            .option("password", self.greenplum_config["password"]) \
            .load()
        
        # Фильтр только валидных и не загруженных
        ods_df = ods_df.filter(
            (col("is_valid") == True) & (col("loaded_to_dwh") == False)
        )
        
        # JOIN с измерениями для получения ключей
        # В реальном проекте: JOIN с dim_product, dim_region, dim_date
        
        # Загрузка факта
        ods_df.write \
            .format("jdbc") \
            .option("url", self.greenplum_config["url"]) \
            .option("dbtable", "dwh.fact_metrics") \
            .option("user", self.greenplum_config["user"]) \
            .option("password", self.greenplum_config["password"]) \
            .mode("append") \
            .save()
        
        logger.info(f"Loaded {ods_df.count()} records to fact_metrics")
    
    def run(self):
        """Запуск ETL процесса"""
        try:
            logger.info("Starting ODS → DWH ETL job")
            
            # 1. Загрузка измерений
            self.load_dimensions()
            self.load_dim_date()
            
            # 2. Загрузка фактов
            self.load_fact_table()
            
            logger.info("ODS → DWH ETL job completed successfully")
            
        except Exception as e:
            logger.error(f"ETL job failed: {e}")
            raise
        finally:
            self.spark.stop()