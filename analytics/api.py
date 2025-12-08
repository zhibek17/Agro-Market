from django.db import models
from django.db.models import Avg
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import generics, views

from dwh.models import (
    WeatherRecord,
    LogisticsCost,
    PriceRecord,
    CurrencyRate,
    Product,
    Region,
)

from .serializers import (
    WeatherRecordSerializer,
    LogisticsCostSerializer,
    PriceRecordSerializer,
    CurrencyRateSerializer,
    TopPriceSerializer,
    TopCheapPriceSerializer,
    TopGrowthSerializer,
    ProductSerializer,
    RegionSerializer,
)


# -----------------------
# LIST VIEWS
# -----------------------
class ProductListView(generics.ListAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer


class RegionListView(generics.ListAPIView):
    queryset = Region.objects.all()
    serializer_class = RegionSerializer


# -----------------------
# WEATHER ANALYTICS
# -----------------------
@api_view(["GET"])
def weather_avg(request):
    region = request.GET.get("region")
    date_from = request.GET.get("date_from")
    date_to = request.GET.get("date_to")

    qs = WeatherRecord.objects.all()

    if region:
        qs = qs.filter(region__name__icontains=region)
    if date_from:
        qs = qs.filter(date__gte=date_from)
    if date_to:
        qs = qs.filter(date__lte=date_to)

    result = qs.aggregate(
        avg_temp=models.Avg("temperature"),
        avg_prec=models.Avg("precipitation"),
        avg_hum=models.Avg("humidity"),
    )

    return Response(result)


@api_view(["GET"])
def weather_stats(request):
    region = request.GET.get("region")

    qs = WeatherRecord.objects.all()
    if region:
        qs = qs.filter(region__name__icontains=region)

    result = qs.aggregate(
        min_temp=models.Min("temperature"),
        max_temp=models.Max("temperature"),
        min_prec=models.Min("precipitation"),
        max_prec=models.Max("precipitation"),
        min_hum=models.Min("humidity"),
        max_hum=models.Max("humidity"),
    )

    return Response(result)


@api_view(["GET"])
def weather_graph(request):
    region = request.GET.get("region")

    qs = WeatherRecord.objects.all()
    if region:
        qs = qs.filter(region__name__icontains=region)

    qs = qs.order_by("date")

    return Response({
        "dates": [str(x.date) for x in qs],
        "temperature": [x.temperature for x in qs],
        "precipitation": [x.precipitation for x in qs],
    })


# -----------------------
# DASHBOARD SUMMARY
# -----------------------
@api_view(["GET"])
def dashboard_summary(request):
    region = request.GET.get("region", "")

    weather = WeatherRecord.objects.filter(region__name__icontains=region)
    logistics = LogisticsCost.objects.filter(region__name__icontains=region)
    prices = PriceRecord.objects.filter(region__name__icontains=region)
    currency = CurrencyRate.objects.all()

    return Response({
        "weather": WeatherRecordSerializer(weather, many=True).data,
        "logistics": LogisticsCostSerializer(logistics, many=True).data,
        "prices": PriceRecordSerializer(prices, many=True).data,
        "currency": CurrencyRateSerializer(currency, many=True).data,
    })


# ------------------------------
# TOP-3: самые дорогие продукты
# ------------------------------
class TopExpensiveProductsView(views.APIView):

    def get(self, request, *args, **kwargs):
        qs = PriceRecord.objects.all()

        region = request.query_params.get("region")
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")

        if region:
            qs = qs.filter(region__name__icontains=region)
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)

        data = (
            qs.values("product__name")
            .annotate(avg_price=Avg("price"))
            .order_by("-avg_price")[:3]
        )

        prepared = [
            {"product": row["product__name"], "avg_price": row["avg_price"]}
            for row in data
        ]

        return Response(TopPriceSerializer(prepared, many=True).data)


# ------------------------------
# TOP-3: самые дешёвые продукты
# ------------------------------
class TopCheapProductsView(views.APIView):

    def get(self, request, *args, **kwargs):
        qs = PriceRecord.objects.all()

        region = request.query_params.get("region")
        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")

        if region:
            qs = qs.filter(region__name__icontains=region)
        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)

        data = (
            qs.values("product__name")
            .annotate(avg_price=Avg("price"))
            .order_by("avg_price")[:3]
        )

        prepared = [
            {"product": row["product__name"], "avg_price": row["avg_price"]}
            for row in data
        ]

        return Response(TopCheapPriceSerializer(prepared, many=True).data)


# ----------------------------------------
# TOP-3: регионы с максимальным ростом цен
# ----------------------------------------
class TopPriceGrowthView(views.APIView):

    def get(self, request, *args, **kwargs):
        qs = PriceRecord.objects.all()

        date_from = request.query_params.get("date_from")
        date_to = request.query_params.get("date_to")

        if date_from:
            qs = qs.filter(date__gte=date_from)
        if date_to:
            qs = qs.filter(date__lte=date_to)

        results = []

        for region in Region.objects.all():
            region_qs = qs.filter(region=region).order_by("date")
            if not region_qs.exists():
                continue

            first_price = region_qs.first().price
            last_price = region_qs.last().price

            if first_price == 0:
                continue

            growth_percent = (last_price - first_price) / first_price * 100.0

            results.append(
                {
                    "region": region.name,
                    "growth_percent": round(growth_percent, 2),
                }
            )

        results = sorted(results, key=lambda x: x["growth_percent"], reverse=True)[:3]

        return Response(TopGrowthSerializer(results, many=True).data)
