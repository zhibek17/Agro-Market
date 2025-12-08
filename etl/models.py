from django.db import models
from django.contrib.postgres.fields import JSONField


class StagingMetrics(models.Model):
    '''Staging слой - сырые данные из Kafka'''
    id = models.BigAutoField(primary_key=True)
    product_id = models.CharField(max_length=50)
    region_id = models.CharField(max_length=50)
    date = models.DateField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.IntegerField()
    raw_data = models.JSONField()
    processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'staging"."raw_metrics'
        indexes = [
            models.Index(fields=['processed', 'created_at']),
        ]


class ODSMetrics(models.Model):
    '''ODS слой - очищенные и нормализованные данные'''
    id = models.BigAutoField(primary_key=True)
    product_id = models.CharField(max_length=50)
    region_id = models.CharField(max_length=50)
    date = models.DateField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.IntegerField()
    revenue = models.DecimalField(max_digits=15, decimal_places=2)
    is_valid = models.BooleanField(default=True)
    loaded_to_dwh = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'ods"."metrics'
        indexes = [
            models.Index(fields=['loaded_to_dwh']),
            models.Index(fields=['date']),
        ]



