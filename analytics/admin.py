from django.contrib import admin
from .models import MLModelMetrics
from dwh.models import Product, Region, PriceRecord, WeatherRecord, LogisticsCost, CurrencyRate


# Регистрация моделей из dwh
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'category']
    search_fields = ['name', 'category']
    list_filter = ['category']
    list_per_page = 50


@admin.register(Region)
class RegionAdmin(admin.ModelAdmin):
    list_display = ['id', 'name']
    search_fields = ['name']
    list_per_page = 50


@admin.register(PriceRecord)
class PriceRecordAdmin(admin.ModelAdmin):
    list_display = ['id', 'product', 'region', 'date', 'price']
    list_filter = ['product', 'region', 'date']
    search_fields = ['product__name', 'region__name']
    list_per_page = 100
    date_hierarchy = 'date'


@admin.register(WeatherRecord)
class WeatherRecordAdmin(admin.ModelAdmin):
    list_display = ['id', 'region', 'date', 'temperature', 'precipitation', 'humidity']
    list_filter = ['region', 'date']
    search_fields = ['region__name']
    list_per_page = 100
    date_hierarchy = 'date'


@admin.register(LogisticsCost)
class LogisticsCostAdmin(admin.ModelAdmin):
    list_display = ['id', 'region_from', 'region_to', 'cost_per_kg', 'transport_type']
    list_filter = ['transport_type', 'region_from', 'region_to']
    search_fields = ['transport_type']
    list_per_page = 50


@admin.register(CurrencyRate)
class CurrencyRateAdmin(admin.ModelAdmin):
    list_display = ['id', 'currency', 'rate', 'date']
    list_filter = ['currency', 'date']
    search_fields = ['currency']
    list_per_page = 100
    date_hierarchy = 'date'


# Регистрация ML метрик
@admin.register(MLModelMetrics)
class MLModelMetricsAdmin(admin.ModelAdmin):
    list_display = ['id', 'algorithm', 'r2_test', 'rmse_test', 'mae_test', 'train_count', 'test_count', 'created_at']
    list_filter = ['algorithm', 'created_at']
    readonly_fields = ['created_at']
    list_per_page = 50
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('algorithm', 'created_at')
        }),
        ('Метрики обучения', {
            'fields': ('rmse_train', 'rmse_test', 'mae_test', 'r2_test')
        }),
        ('Данные', {
            'fields': ('train_count', 'test_count', 'feature_importances')
        }),
    )

