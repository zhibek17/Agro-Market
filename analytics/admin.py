from django.contrib import admin
from .models import DimProduct, DimFarm, DimDate, DimRegion, FactSales


@admin.register(DimProduct)
class DimProductAdmin(admin.ModelAdmin):
    list_display = ['product_id', 'product_name']
    search_fields = ['product_name']
    list_per_page = 50


@admin.register(DimFarm)
class DimFarmAdmin(admin.ModelAdmin):
    list_display = ['farm_id', 'farm_name', 'region']
    search_fields = ['farm_name', 'region']
    list_filter = ['region']
    list_per_page = 50


@admin.register(DimDate)
class DimDateAdmin(admin.ModelAdmin):
    list_display = ['date_id', 'date', 'year', 'month', 'day']
    list_filter = ['year', 'month']
    search_fields = ['date']
    list_per_page = 50


@admin.register(DimRegion)
class DimRegionAdmin(admin.ModelAdmin):
    list_display = ['region_id', 'region_name']
    search_fields = ['region_name']
    list_per_page = 50


@admin.register(FactSales)
class FactSalesAdmin(admin.ModelAdmin):
    list_display = ['sales_id', 'date_id', 'product_id', 'farm_id', 'quantity', 'price', 'total_amount']
    list_filter = ['date_id', 'product_id', 'farm_id']
    search_fields = ['sales_id']
    list_per_page = 100
    readonly_fields = ['sales_id']

