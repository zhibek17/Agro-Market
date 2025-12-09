from django.urls import path
from rest_framework.routers import DefaultRouter
from . import views  # Импортируем весь модуль views целиком

# Роутер для стандартных CRUD операций
router = DefaultRouter()
router.register(r'prices', views.PriceRecordViewSet, basename='prices')
router.register(r'logistics', views.LogisticsCostViewSet, basename='logistics')
router.register(r'weather', views.WeatherRecordViewSet, basename='weather')
router.register(r'currency', views.CurrencyRateViewSet, basename='currency')
router.register(r'products', views.ProductViewSet, basename='products')
router.register(r'regions', views.RegionViewSet, basename='regions')

urlpatterns = [
    # Кастомные API (которых нет в роутере)
    path("weather/avg/", views.weather_avg, name="weather-avg"),
    path("weather/stats/", views.weather_stats, name="weather-stats"),
    path("weather/graph/", views.weather_graph, name="weather-graph"),
    path("dashboard/summary/", views.dashboard_summary, name="dashboard-summary"),

    # Аналитика цен
    path("prices/top-expensive/", views.TopExpensiveProductsView.as_view(), name="top-expensive"),
    path("prices/top-cheap/", views.TopCheapProductsView.as_view(), name="top-cheap"),
    path("prices/top-growth/", views.TopPriceGrowthView.as_view(), name="top-growth"),
    
    # Kafka Real-time
    path("kafka/latest/", views.kafka_latest, name="kafka-latest"),
    
    # Machine Learning
    path("ml/metrics/", views.ml_metrics, name="ml-metrics"),
    path("ml/forecast/", views.ml_forecast, name="ml-forecast"),
    path("ml/train/", views.ml_train, name="ml-train"),
    path("ml/random-forest/", views.random_forest_forecast, name="random-forest-forecast"),
]

urlpatterns += router.urls