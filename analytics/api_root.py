from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.urls import reverse


@api_view(["GET"])
def custom_api_root(request, format=None):
    return Response({
        "products": request.build_absolute_uri(reverse("products")),
        "regions": request.build_absolute_uri(reverse("regions")),

        "weather_avg": request.build_absolute_uri("/api/weather/avg/"),
        "weather_stats": request.build_absolute_uri("/api/weather/stats/"),
        "weather_graph": request.build_absolute_uri("/api/weather/graph/"),

        "dashboard_summary": request.build_absolute_uri("/api/dashboard/summary/"),

        "top_expensive": request.build_absolute_uri("/api/prices/top-expensive/"),
        "top_cheap": request.build_absolute_uri("/api/prices/top-cheap/"),
        "top_growth": request.build_absolute_uri("/api/prices/top-growth/"),

        # Router endpoints
        "prices": request.build_absolute_uri("/api/prices/"),
        "logistics": request.build_absolute_uri("/api/logistics/"),
        "weather": request.build_absolute_uri("/api/weather/"),
    })
