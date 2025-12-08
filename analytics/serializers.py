from rest_framework import serializers
from dwh.models import (
    PriceRecord, LogisticsCost, WeatherRecord,
    CurrencyRate, Product, Region
)

# --- 1. Основные ModelSerializer (Связь с таблицами БД) ---

class RegionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Region
        fields = '__all__'

class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = '__all__'

class PriceRecordSerializer(serializers.ModelSerializer):
    # Добавляем названия, чтобы в JSON было не "product: 1", а "product_name: Картофель"
    product_name = serializers.CharField(source='product.name', read_only=True)
    region_name = serializers.CharField(source='region.name', read_only=True)

    class Meta:
        model = PriceRecord
        fields = '__all__'

class LogisticsCostSerializer(serializers.ModelSerializer):
    class Meta:
        model = LogisticsCost
        fields = '__all__'

class WeatherRecordSerializer(serializers.ModelSerializer):
    region_name = serializers.CharField(source='region.name', read_only=True)
    class Meta:
        model = WeatherRecord
        fields = '__all__'

class CurrencyRateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CurrencyRate
        fields = '__all__'

# --- 2. Кастомные Serializer для аналитики (Для графиков и топов) ---

class TopPriceSerializer(serializers.Serializer):
    product = serializers.CharField()
    avg_price = serializers.DecimalField(max_digits=10, decimal_places=2)

class TopCheapPriceSerializer(serializers.Serializer):
    product = serializers.CharField()
    avg_price = serializers.DecimalField(max_digits=10, decimal_places=2)

class TopGrowthSerializer(serializers.Serializer):
    region = serializers.CharField()
    growth_percent = serializers.FloatField()