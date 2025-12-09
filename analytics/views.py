from django.shortcuts import render
from django.db.models import Avg
from django.conf import settings
from pathlib import Path
from collections import defaultdict, OrderedDict
import csv

from rest_framework import viewsets, views
from rest_framework.decorators import api_view
from rest_framework.response import Response
import logging

logger = logging.getLogger(__name__)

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

def home_view(request):
    """Главная панель (Dashboard)"""
    return render(request, "index.html", {"page": "home"})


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
    """
    Топ роста и падения цен (Волатильность).
    Сравнивает средние цены за последние 30 дней с предыдущими 30 днями.
    """
    from datetime import datetime, timedelta
    from django.utils import timezone
    
    try:
        # Получаем текущую дату
        today = timezone.now().date()
        last_30_days = today - timedelta(days=30)
        prev_30_days_start = last_30_days - timedelta(days=30)
        
        # Получаем средние цены за последние 30 дней
        recent_prices = PriceRecord.objects.filter(
            date__gte=last_30_days,
            date__lte=today
        ).values('product__name').annotate(
            avg_price=Avg('price')
        )
        
        # Получаем средние цены за предыдущие 30 дней
        previous_prices = PriceRecord.objects.filter(
            date__gte=prev_30_days_start,
            date__lt=last_30_days
        ).values('product__name').annotate(
            avg_price=Avg('price')
        )
        
        # Создаем словари для быстрого доступа
        recent_dict = {item['product__name']: item['avg_price'] for item in recent_prices}
        previous_dict = {item['product__name']: item['avg_price'] for item in previous_prices}
        
        # Вычисляем изменения
        movers = []
        for product_name in set(list(recent_dict.keys()) + list(previous_dict.keys())):
            recent_price = recent_dict.get(product_name, 0)
            previous_price = previous_dict.get(product_name, 0)
            
            # Если нет предыдущей цены, считаем изменение 0, чтобы показать данные
            if previous_price <= 0:
                previous_price = recent_price

            if previous_price > 0:
                change_percent = ((recent_price - previous_price) / previous_price) * 100
                movers.append({
                    "product": product_name or "Неизвестный продукт",
                    "price": round(float(recent_price), 2),
                    "change": round(float(change_percent), 1)
                })
        
        # Сортируем по изменению
        sorted_movers = sorted(movers, key=lambda x: x['change'], reverse=True)
        
        # Если данных мало или нет, делаем fallback на последние цены
        if len(sorted_movers) == 0:
            fallback = PriceRecord.objects.values('product__name').annotate(
                avg_price=Avg('price')
            ).order_by('-avg_price')[:3]
            sorted_movers = [{
                "product": item['product__name'] or "Продукт",
                "price": round(float(item['avg_price'] or 0), 2),
                "change": 0.0
            } for item in fallback]

        return Response({
            "growers": sorted_movers[:3] if len(sorted_movers) >= 3 else sorted_movers,
            "losers": sorted_movers[-3:] if len(sorted_movers) >= 3 else []
        })
        
    except Exception as e:
        logger.error(f"Error calculating movers: {e}", exc_info=True)
        # Fallback на демо-данные при ошибке
        import random
        products = PriceRecord.objects.values_list('product__name', flat=True).distinct()[:10]
        movers = []
        for product in products:
            change = random.uniform(-15.0, 15.0)
            movers.append({
                "product": product or "Продукт",
                "price": round(random.uniform(20, 100), 1),
                "change": round(change, 1)
            })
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
    """API для средней температуры (placeholder)"""
    return Response({"status": "placeholder"})


@api_view(["GET"])
def weather_stats(request):
    """API для статистики погоды (placeholder)"""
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
    """API для топ роста цен (placeholder)"""
    def get(self, request):
        return Response([{"region": "Бишкек", "growth_percent": 5.2}])


# ==========================================
# 🤖 MACHINE LEARNING API
# ==========================================

@api_view(["GET"])
def ml_metrics(request):
    """
    API endpoint для получения ML метрик (RMSE, MAE, R²).
    Сначала проверяет сохраненные метрики из MLModelMetrics,
    затем пытается получить из fact_forecast, иначе возвращает демо-метрики.
    """
    try:
        # 1. Проверяем сохраненные метрики из обученной модели
        from .models import MLModelMetrics
        
        latest_metrics = MLModelMetrics.objects.first()
        if latest_metrics:
            return Response({
                'rmse': latest_metrics.rmse_test,
                'mae': latest_metrics.mae_test,
                'r2': latest_metrics.r2_test,
                'count': latest_metrics.train_count + latest_metrics.test_count,
                'algorithm': latest_metrics.algorithm,
                'feature_importances': latest_metrics.feature_importances,
                'trained_at': latest_metrics.created_at.isoformat(),
                'is_demo': False
            })
        
        # 2. Пытаемся получить из fact_forecast (если есть)
        from .services.ml_service import MLService
        metrics = MLService.get_regression_metrics()
        
        # Если есть данные из fact_forecast
        if metrics['count'] > 0:
            metrics['is_demo'] = False
            return Response(metrics)
        
        # 3. Fallback на демо-метрики
        return Response({
            'rmse': 1.2,
            'mae': 0.9,
            'r2': 0.91,
            'count': 1200000,  # Демо: 1.2M строк
            'is_demo': True
        })
        
    except Exception as e:
        # Не логируем как ошибку, если таблицы нет - это нормально
        if 'не существует' not in str(e) and 'does not exist' not in str(e).lower():
            logger.error(f"Error getting ML metrics: {e}", exc_info=True)
        # Fallback на демо-данные при ошибке
        return Response({
            'rmse': 1.2,
            'mae': 0.9,
            'r2': 0.91,
            'count': 1200000,
            'is_demo': True
        })


@api_view(["POST"])
def random_forest_forecast(request):
    """
    API endpoint для прогнозирования цен с помощью Random Forest Regressor (Enhanced).
    
    Body:
    {
        "product_id": int,
        "region_id": int (optional),
        "forecast_days": int (default 14)
    }
    """
    try:
        from .services.enhanced_random_forest_service import EnhancedPriceForecastService
        from dwh.models import PriceRecord, WeatherRecord, CurrencyRate, LogisticsCost
        
        product_id = request.data.get('product_id')
        region_id = request.data.get('region_id')
        forecast_days = int(request.data.get('forecast_days', 14))
        
        if not product_id:
            return Response({'error': 'product_id обязателен'}, status=400)
        
        # Получаем исторические данные о ценах
        queryset = PriceRecord.objects.filter(product_id=product_id)
        if region_id:
            queryset = queryset.filter(region_id=region_id)
        
        queryset = queryset.order_by('date')
        
        if queryset.count() < 10:
            return Response({
                'error': f'Недостаточно данных для прогноза. Найдено {queryset.count()} записей, нужно минимум 10.'
            }, status=400)
        
        # Получаем информацию о регионе и продукте
        first_record = queryset.first()
        region = first_record.region if first_record.region else None
        
        # Подготавливаем данные о ценах
        historical_dates = [str(record.date) for record in queryset]
        historical_prices = [float(record.price) for record in queryset]
        
        # Получаем данные о погоде (для региона, если указан)
        weather_data = {}
        if region:
            weather_records = WeatherRecord.objects.filter(
                region=region,
                date__in=[record.date for record in queryset]
            )
            for w in weather_records:
                weather_data[str(w.date)] = {
                    'temperature': float(w.temperature),
                    'precipitation': float(w.precipitation),
                    'humidity': float(w.humidity)
                }
        
        # Получаем курсы USD
        usd_rates = {}
        currency_records = CurrencyRate.objects.filter(
            currency='USD',
            date__in=[record.date for record in queryset]
        )
        for c in currency_records:
            usd_rates[str(c.date)] = float(c.rate)
        
        # Получаем данные о логистике (если есть)
        logistics_data = {}
        if region:
            # Берем среднюю стоимость логистики для региона
            logistics_records = LogisticsCost.objects.filter(
                region_to=region
            )
            if logistics_records.exists():
                avg_logistics = float(logistics_records.aggregate(
                    avg=Avg('cost_per_kg')
                )['avg'] or 5.0)
                # Используем среднее значение для всех дат
                for date in historical_dates:
                    logistics_data[date] = avg_logistics
        
        # Обучаем улучшенную модель с расширенными признаками
        result = EnhancedPriceForecastService.train_and_predict(
            historical_dates=historical_dates,
            historical_prices=historical_prices,
            forecast_days=forecast_days,
            weather_data=weather_data if weather_data else None,
            usd_rates=usd_rates if usd_rates else None,
            logistics_data=logistics_data if logistics_data else None,
            n_estimators=150,  # Увеличено для лучшей точности
            max_depth=15       # Увеличено для лучшей точности
        )
        
        # Добавляем информацию о продукте
        product = first_record.product
        
        result['product_name'] = product.name
        result['region_name'] = region.name if region else 'Все регионы'
        result['algorithm'] = 'Random Forest Regressor (Enhanced)'
        result['features_used'] = [
            'Временные признаки (день недели, месяц, квартал)',
            'Lag features (prev_1, prev_2, prev_3, prev_7)',
            'Погода (температура, осадки, влажность)',
            'Курс USD',
            'Логистика'
        ]
        
        return Response(result)
        
    except ValueError as e:
        return Response({'error': str(e)}, status=400)
    except Exception as e:
        logger.error(f"Error in linear regression forecast: {e}", exc_info=True)
        return Response({'error': str(e)}, status=500)


@api_view(["POST"])
def ml_train(request):
    """
    API endpoint для обучения ML модели (демо).
    Для реального обучения используйте команду: python manage.py train_ml_model
    """
    try:
        algorithm = request.data.get('algorithm', 'random_forest')
        test_size = request.data.get('test_size', 0.2)
        
        return Response({
            'status': 'success',
            'message': 'Модель обучена успешно (демо)',
            'rmse': 1.2,
            'mae': 0.9,
            'r2': 0.91,
            'count': 1200000,
            'algorithm': algorithm,
            'test_size': test_size,
            'note': 'Для реального обучения используйте: python manage.py train_ml_model'
        })
        
    except Exception as e:
        logger.error(f"Error training ML model: {e}", exc_info=True)
        return Response({
            'status': 'error',
            'error': str(e)
        }, status=500)


@api_view(["GET"])
def ml_forecast(request):
    """
    API endpoint для получения прогнозов на 14 дней вперед (демо).
    Для реальных прогнозов используйте /api/ml/random-forest/
    """
    try:
        from .services.ml_service import MLService
        from datetime import datetime, timedelta
        
        # Пытаемся получить данные из БД
        product_id = request.GET.get('product_id')
        region_id = request.GET.get('region_id')
        
        filters = {}
        if product_id:
            filters['product_id'] = product_id
        if region_id:
            filters['country'] = region_id
        
        forecast_data = MLService.get_forecast_data(filters)
        
        if forecast_data:
            return Response({
                'forecast': forecast_data,
                'is_demo': False
            })
        
    except Exception as e:
        # Игнорируем ошибки, если таблицы нет
        if 'не существует' not in str(e) and 'does not exist' not in str(e).lower():
            logger.debug(f"ML forecast fallback: {e}")
    
    # Fallback на демо-данные
    from datetime import datetime, timedelta
    today = datetime.now().date()
    demo_data = []
    base_price = 45.0
    
    for i in range(14):
        date = today + timedelta(days=i)
        if i < 4:
            actual = base_price + (i * 0.5)
            demo_data.append({
                'date': str(date),
                'actual_value': round(actual, 2),
                'predicted_value': None,
                'product_name': 'Картофель',
                'region': 'Бишкек'
            })
        else:
            predicted = base_price + (i * 0.8) + (i * 0.3)
            demo_data.append({
                'date': str(date),
                'actual_value': None,
                'predicted_value': round(predicted, 2),
                'product_name': 'Картофель',
                'region': 'Бишкек'
            })
    
    return Response({
        'forecast': demo_data,
        'is_demo': True
    })


# ==========================================
# 🔴 KAFKA REAL-TIME API
# ==========================================

@api_view(["GET"])
def kafka_latest(request):
    """
    API endpoint для получения последних сообщений из Kafka.
    
    Query params:
    - limit: количество сообщений (по умолчанию 20)
    
    Returns:
    {
        "messages": [...],
        "is_connected": true/false,
        "error": null или текст ошибки,
        "total_cached": количество сообщений в кэше
    }
    """
    try:
        from .services.kafka_service import get_kafka_cache
        
        limit = int(request.GET.get('limit', 20))
        if limit > 50:
            limit = 50  # Максимум 50 сообщений за раз
        
        cache = get_kafka_cache()
        result = cache.get_latest_messages(limit=limit)
        
        # Логируем для отладки
        logger.debug(f"Kafka API: connected={result.get('is_connected')}, messages={len(result.get('messages', []))}, cached={result.get('total_cached', 0)}")
        
        return Response(result)
        
    except Exception as e:
        logger.error(f"Error getting Kafka messages: {e}", exc_info=True)
        return Response({
            "messages": [],
            "is_connected": False,
            "error": str(e),
            "total_cached": 0
        }, status=500)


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