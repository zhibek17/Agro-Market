from celery import shared_task
from django.conf import settings
from etl.spark_jobs import StagingToODSJob
from etl.spark_jobs import ODSToDWHJob
from etl.spark_jobs import MLPipeline
import logging

logger = logging.getLogger(__name__)

@shared_task(bind=True)
def run_staging_to_ods(self):
    job = StagingToODSJob(settings.SPARK_CONFIG)
    job.run()

@shared_task(bind=True)
def run_ods_to_dwh(self):
    job = ODSToDWHJob(settings.SPARK_CONFIG)
    job.run()

@shared_task(bind=True)
def run_ml_pipeline(self):
    pipeline = MLPipeline(settings.SPARK_CONFIG)
    pipeline.run()
