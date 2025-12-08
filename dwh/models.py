from django.db import models


class Region(models.Model):
    name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=100, unique=True)
    category = models.CharField(max_length=50, blank=True, null=True)  # Овощи, Мясо и т.д.

    def __str__(self):
        return self.name


class WeatherRecord(models.Model):
    region = models.ForeignKey(Region, on_delete=models.CASCADE)
    date = models.DateField()
    temperature = models.FloatField()  # Градусы Цельсия
    precipitation = models.FloatField(default=0.0)  # Осадки мм
    humidity = models.FloatField(default=0.0)  # Влажность %

    class Meta:
        unique_together = ('region', 'date')


class PriceRecord(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    region = models.ForeignKey(Region, on_delete=models.CASCADE)
    date = models.DateField()
    price = models.DecimalField(max_digits=10, decimal_places=2)  # Цена в сомах


class LogisticsCost(models.Model):
    region_from = models.ForeignKey(Region, related_name='logistics_from', on_delete=models.CASCADE)
    region_to = models.ForeignKey(Region, related_name='logistics_to', on_delete=models.CASCADE)
    cost_per_kg = models.DecimalField(max_digits=8, decimal_places=2)
    transport_type = models.CharField(max_length=50)  # Грузовик, Поезд...


class CurrencyRate(models.Model):
    currency = models.CharField(max_length=3)  # USD, EUR, RUB
    rate = models.DecimalField(max_digits=10, decimal_places=4)
    date = models.DateField()