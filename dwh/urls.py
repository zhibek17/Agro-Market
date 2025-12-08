# apps/dwh/urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import PriceRecordViewSet, LogisticsCostViewSet, WeatherRecordViewSet

router = DefaultRouter()
router.register(r"prices", PriceRecordViewSet, basename="prices")
router.register(r"logistics", LogisticsCostViewSet, basename="logistics")
router.register(r"weather", WeatherRecordViewSet, basename="weather")

urlpatterns = [
    path("", include(router.urls)),
]
