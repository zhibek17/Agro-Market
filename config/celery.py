"""
Celery configuration for AgroMarketAnalytics project.
"""
import os
from celery import Celery
from celery.schedules import crontab

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('agromarket')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')


# Периодические задачи
app.conf.beat_schedule = {
    'run-etl-staging-to-ods': {
        'task': 'etl.tasks.run_staging_to_ods',
        'schedule': crontab(hour=1, minute=0),  # Каждый день в 01:00
    },
    'run-etl-ods-to-dwh': {
        'task': 'etl.tasks.run_ods_to_dwh',
        'schedule': crontab(hour=2, minute=0),  # Каждый день в 02:00
    },
    'run-ml-training': {
        'task': 'etl.tasks.run_ml_pipeline',
        'schedule': crontab(hour=3, minute=0),  # Каждый день в 03:00
    },
}
