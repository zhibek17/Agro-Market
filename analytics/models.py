"""
Модели для сохранения ML метрик и результатов обучения
"""
from django.db import models

# JSONField доступен в Django 3.1+ напрямую из django.db.models
try:
    from django.db.models import JSONField
except ImportError:
    # Для старых версий Django
    from django.contrib.postgres.fields import JSONField


class MLModelMetrics(models.Model):
    """Метрики обученной ML модели"""
    algorithm = models.CharField(max_length=50)  # random_forest, linear
    rmse_train = models.FloatField()
    rmse_test = models.FloatField()
    mae_test = models.FloatField()
    r2_test = models.FloatField()
    train_count = models.IntegerField()
    test_count = models.IntegerField()
    feature_importances = models.JSONField(default=dict, blank=True)  # Для Random Forest
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'ML Model Metrics'
        verbose_name_plural = 'ML Model Metrics'
    
    def __str__(self):
        return f"{self.algorithm} - R²: {self.r2_test:.3f} (trained {self.created_at.strftime('%Y-%m-%d %H:%M')})"
