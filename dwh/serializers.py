# apps/dwh/serializers.py
from rest_framework import serializers
from .models import (
    Product,
    Region,
    PriceRecord,
    CurrencyRate,
    LogisticsCost,
    FuelPriceRecord,
    StorageCost,
    WeatherRecord,
)


class ProductSerializer(serializers.ModelSerializer):
    class Meta:
        model = Product
        fields = ["id", "name", "category", "import_dependency"]


class RegionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Region
        fields = ["id", "name"]


class PriceRecordSerializer(serializers.ModelSerializer):
    product = ProductSerializer(read_only=True)
    region = RegionSerializer(read_only=True)

    class Meta:
        model = PriceRecord
        fields = ["id", "product", "region", "date", "price", "volume"]


class CurrencyRateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CurrencyRate
        fields = ["id", "date", "currency", "rate"]


class LogisticsCostSerializer(serializers.ModelSerializer):
    region = RegionSerializer(read_only=True)

    class Meta:
        model = LogisticsCost
        fields = [
            "id",
            "region",
            "date",
            "fuel_price",
            "avg_transport_cost",
            "distance_factor",
        ]


class FuelPriceRecordSerializer(serializers.ModelSerializer):
    class Meta:
        model = FuelPriceRecord
        fields = ["id", "date", "fuel_type", "price"]


class StorageCostSerializer(serializers.ModelSerializer):
    region = RegionSerializer(read_only=True)

    class Meta:
        model = StorageCost
        fields = [
            "id",
            "region",
            "date",
            "cold_storage",
            "dry_storage",
            "electricity_cost",
        ]


class WeatherRecordSerializer(serializers.ModelSerializer):
    region = RegionSerializer(read_only=True)

    class Meta:
        model = WeatherRecord
        fields = [
            "id",
            "region",
            "date",
            "temperature",
            "precipitation",
            "humidity",
        ]
