from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import WeatherRecord, LogisticsCost, CurrencyRate
from .serializers import WeatherRecordSerializer, LogisticsCostSerializer, CurrencyRateSerializer

def dashboard_view(request):
    return render(request, "dashboard.html")

@api_view(["GET"])
def dashboard_summary(request):
    weather = WeatherRecord.objects.all()
    logistics = LogisticsCost.objects.all()
    currency = CurrencyRate.objects.all()

    return Response({
        "weather": WeatherRecordSerializer(weather, many=True).data,
        "logistics": LogisticsCostSerializer(logistics, many=True).data,
        "currency": CurrencyRateSerializer(currency, many=True).data,
    })
