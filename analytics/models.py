from django.db import models


class DimProduct(models.Model):
    """Измерение: Продукты"""
    product_id = models.AutoField(primary_key=True)
    product_name = models.CharField(max_length=255, null=False, db_index=True)

    class Meta:
        db_table = 'dim_product'
        verbose_name = 'Продукт'
        verbose_name_plural = 'Продукты'

    def __str__(self):
        return self.product_name


class DimFarm(models.Model):
    """Измерение: Фермы"""
    farm_id = models.AutoField(primary_key=True)
    farm_name = models.CharField(max_length=255, null=False)
    region = models.CharField(max_length=255, null=True, blank=True)

    class Meta:
        db_table = 'dim_farm'
        verbose_name = 'Ферма'
        verbose_name_plural = 'Фермы'

    def __str__(self):
        return self.farm_name


class DimDate(models.Model):
    """Измерение: Даты"""
    date_id = models.AutoField(primary_key=True)
    date = models.DateField(null=False, db_index=True)
    year = models.IntegerField(null=False)
    month = models.IntegerField(null=False)
    day = models.IntegerField(null=False)

    class Meta:
        db_table = 'dim_date'
        verbose_name = 'Дата'
        verbose_name_plural = 'Даты'
        indexes = [
            models.Index(fields=['date']),
        ]

    def __str__(self):
        return str(self.date)


class DimRegion(models.Model):
    """Измерение: Регионы"""
    region_id = models.AutoField(primary_key=True)
    region_name = models.CharField(max_length=255, null=False, unique=True)

    class Meta:
        db_table = 'dim_region'
        verbose_name = 'Регион'
        verbose_name_plural = 'Регионы'

    def __str__(self):
        return self.region_name


class FactSales(models.Model):
    """Факт: Продажи"""
    sales_id = models.AutoField(primary_key=True)
    date_id = models.IntegerField(null=True, blank=True)
    product_id = models.IntegerField(null=True, blank=True)
    farm_id = models.IntegerField(null=True, blank=True)
    quantity = models.IntegerField(null=True, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    total_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)

    class Meta:
        db_table = 'fact_sales'
        verbose_name = 'Продажа'
        verbose_name_plural = 'Продажи'
        indexes = [
            models.Index(fields=['date_id', 'product_id']),
            models.Index(fields=['product_id']),
        ]

    def __str__(self):
        return f"Sale {self.sales_id}"

