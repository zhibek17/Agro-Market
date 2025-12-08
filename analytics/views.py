from django.shortcuts import render
from django.db.models import Avg
from django.conf import settings
from pathlib import Path
from collections import defaultdict, OrderedDict
import csv

from rest_framework import viewsets, views
from rest_framework.decorators import api_view
from rest_framework.response import Response

# Импорт моделей
from dwh.models import (
    PriceRecord, LogisticsCost, WeatherRecord,
    CurrencyRate, Product, Region
)

# Импорт сериалайзеров
from .serializers import (
    PriceRecordSerializer, LogisticsCostSerializer,
    WeatherRecordSerializer, CurrencyRateSerializer,
    ProductSerializer, RegionSerializer,
    TopPriceSerializer, TopCheapPriceSerializer
)


# ==========================================
# 🌐 1. HTML PAGES (FRONTEND)
# ==========================================
from django.shortcuts import render

from django.shortcuts import render

def dashboard_view(request):
    return render(request, "dashboard.html")

def home_view(request):
    """Главная панель (Dashboard)"""
    return render(request, "index.html", {"page": "home"})


def ml_view(request):
    """Страница Spark ML"""
    return render(request, "ml.html")


def realtime_view(request):
    """Страница Kafka Real-time"""
    return render(request, "kafka_realtime.html")


def category_view(request, cat_name):
    """Страницы категорий"""
    return render(request, "index.html", {"page": "category", "cat_filter": cat_name})


def product_analytics_view(request):
    """Страница аналитики по продукту"""
    return render(request, "product_analytics.html")


def region_compare_view(request):
    """Страница сравнения регионов"""
    return render(request, "region_compare.html")


def forecast_view(request):
    """Страница прогнозов"""
    return render(request, "forecast.html")


def weather_impact_view(request):
    """Страница влияния погоды на цены"""
    return render(request, "weather_impact.html")


# ==========================================
# 📊 2. KPI METRICS (API BACKEND)
# ==========================================

@api_view(["GET"])
def kpi_national_avg(request):
    """Средняя цена по стране (KPI)"""
    avg_price = PriceRecord.objects.all().aggregate(avg=Avg('price'))['avg']
    return Response({"avg": round(avg_price, 2) if avg_price else 0})


@api_view(["GET"])
def kpi_movers(request):
    """Топ роста и падения (Имитация волатильности для демо)"""
    # Берем случайные товары для демонстрации
    data = PriceRecord.objects.values('product__name').annotate(
        current_price=Avg('price')
    ).order_by('?')[:10]

    movers = []
    import random
    for item in data:
        # Генерируем фейковое изменение для красоты интерфейса
        change = random.uniform(-15.0, 15.0)
        movers.append({
            "product": item['product__name'],
            "price": round(item['current_price'], 1),
            "change": round(change, 1)
        })

    # Сортируем
    sorted_movers = sorted(movers, key=lambda x: x['change'], reverse=True)
    return Response({
        "growers": sorted_movers[:3],
        "losers": sorted_movers[-3:]
    })


# ==========================================
# 🔌 3. STANDARD CRUD API (НЕДОСТАЮЩИЕ VIEWSETS)
# ==========================================

class PriceRecordViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PriceRecord.objects.all()
    serializer_class = PriceRecordSerializer

    def get_queryset(self):
        queryset = PriceRecord.objects.all()
        product_id = self.request.query_params.get('product', None)
        region_id = self.request.query_params.get('region', None)

        if product_id:
            queryset = queryset.filter(product_id=product_id)
        if region_id:
            queryset = queryset.filter(region_id=region_id)

        return queryset


# ВОТ ЭТОТ КЛАСС ВЫЗЫВАЛ ОШИБКУ (его не было):
class LogisticsCostViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LogisticsCost.objects.all()
    serializer_class = LogisticsCostSerializer


class WeatherRecordViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = WeatherRecord.objects.all()
    serializer_class = WeatherRecordSerializer

    def get_queryset(self):
        queryset = WeatherRecord.objects.all()
        region_id = self.request.query_params.get('region', None)

        if region_id:
            queryset = queryset.filter(region_id=region_id)

        return queryset


class CurrencyRateViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CurrencyRate.objects.all()
    serializer_class = CurrencyRateSerializer


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class RegionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Region.objects.all()
    serializer_class = RegionSerializer


# ==========================================
# 📈 4. SPECIAL CHARTS API
# ==========================================

@api_view(["GET"])
def weather_graph(request):
    """API для графика погоды"""
    region = request.GET.get("region")
    source = request.GET.get("source")

    # Быстрый путь из CSV (без БД)
    if source == "csv":
        return Response(_weather_from_csv(region))

    qs = WeatherRecord.objects.all().order_by('date')
    if region:
        qs = qs.filter(region__name__icontains=region)
    return Response({
        "dates": [str(x.date) for x in qs],
        "values": [x.temperature for x in qs]
    })


@api_view(["GET"])
def weather_avg(request):
    # Добавляем, так как старый код urls мог на него ссылаться
    return Response({"status": "placeholder"})


@api_view(["GET"])
def weather_stats(request):
    return Response({"status": "placeholder"})


@api_view(["GET"])
def dashboard_summary(request):
    """Основной фид для дашборда.

    По умолчанию берем данные из БД. Если передан ?source=csv,
    читаем файл agro_prices_150k.csv и собираем минимум нужных метрик,
    чтобы дашборд отображал данные даже без прогретой БД.
    """
    region = request.GET.get("region", "")
    source = request.GET.get("source")

    if source == "csv":
        return Response(_dashboard_from_csv(region))

    weather = WeatherRecord.objects.filter(region__name__icontains=region)
    logistics = LogisticsCost.objects.filter(region__name__icontains=region)
    prices = PriceRecord.objects.filter(region__name__icontains=region)
    currency = CurrencyRate.objects.all()

    return Response({
        "weather": WeatherRecordSerializer(weather, many=True).data,
        "logistics": LogisticsCostSerializer(logistics, many=True).data,
        "prices": PriceRecordSerializer(prices, many=True).data,
        # Отдаем понятное поле usd для фронтенда
        "currency": [
            {"date": c.date, "usd": float(c.rate), "currency": c.currency}
            for c in currency
        ],
    })


class TopExpensiveProductsView(views.APIView):
    """API для графика цен (Топ дорогих)"""

    def get(self, request):
        data = PriceRecord.objects.values("product__name").annotate(avg_price=Avg("price")).order_by("-avg_price")[:5]
        return Response(TopPriceSerializer([
            {"product": d["product__name"], "avg_price": d["avg_price"]} for d in data
        ], many=True).data)


class TopCheapProductsView(views.APIView):
    def get(self, request):
        data = PriceRecord.objects.values("product__name").annotate(avg_price=Avg("price")).order_by("avg_price")[:3]
        return Response(TopCheapPriceSerializer([
            {"product": d["product__name"], "avg_price": d["avg_price"]} for d in data
        ], many=True).data)


class TopPriceGrowthView(views.APIView):
    def get(self, request):
        return Response([{"region": "Бишкек", "growth_percent": 5.2}])


# ===============================
# 🔧 Helpers для CSV fallback
# ===============================
def _csv_path() -> Path:
    return Path(settings.BASE_DIR) / "data-generation" / "output" / "agro_prices_150k.csv"


def _weather_from_csv(region: str | None):
    path = _csv_path()
    if not path.exists():
        return {"dates": [], "values": []}

    by_date = OrderedDict()
    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if region and region.lower() not in row["region"].lower():
                continue
            date = row["date"]
            if date in by_date:
                continue
            by_date[date] = float(row.get("temp") or 0)
            if len(by_date) >= 60:
                break

    dates = list(by_date.keys())
    values = list(by_date.values())
    return {"dates": dates, "values": values}


def _dashboard_from_csv(region: str):
    path = _csv_path()
    if not path.exists():
        return {
            "weather": [],
            "logistics": [],
            "prices": [],
            "currency": [],
            "error": f"CSV не найден по пути {path}",
        }

    weather = OrderedDict()
    currency = OrderedDict()
    logistics = defaultdict(list)
    prices = []

    with path.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader):
            if region and region.lower() not in row["region"].lower():
                continue

            date = row["date"]
            # Сохраняем цены (берем первые 500 записей для скорости)
            if len(prices) < 500:
                prices.append({
                    "date": date,
                    "product_name": row["product"],
                    "region_name": row["region"],
                    "price": float(row.get("price") or 0),
                })

            # Средние показатели погоды по дате
            if date not in weather:
                weather[date] = {
                    "date": date,
                    "temperature": float(row.get("temp") or 0),
                    "precipitation": float(row.get("precip") or 0),
                }

            # Простейшая метрика логистики — средний объём поставки как суррогат стоимости
            logistics[date].append(float(row.get("volume") or 0))

            # Курс валюты
            if date not in currency:
                currency[date] = {
                    "date": date,
                    "usd": float(row.get("usd_rate") or 0),
                }

            # Ограничиваем чтение, чтобы не держать весь CSV в памяти
            if idx > 2000:
                break

    logistics_avg = [
        {"date": d, "cost": round(sum(vals) / len(vals), 2) if vals else 0}
        for d, vals in logistics.items()
    ]

    return {
        "weather": list(weather.values()),
        "logistics": logistics_avg,
        "prices": prices,
        "currency": list(currency.values()),
    }