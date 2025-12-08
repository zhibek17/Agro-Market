from django.contrib import admin
from django.urls import path, include
from analytics import views
from analytics.views import dashboard_view

urlpatterns = [
    # 🌍 HTML страницы
    path('admin/', admin.site.urls),
    path("dashboard/", dashboard_view, name="dashboard"),

    path('', views.home_view, name='home'),
    path('ml/', views.ml_view, name='ml_page'),
    path('realtime/', views.realtime_view, name='kafka_page'),
    path('category/<str:cat_name>/', views.category_view, name='cat_page'),
    path('product-analytics/', views.product_analytics_view, name='product_analytics'),
    path('region-compare/', views.region_compare_view, name='region_compare'),
    path('forecast/', views.forecast_view, name='forecast'),
    path('weather-impact/', views.weather_impact_view, name='weather_impact'),

    # 🔌 API для графиков KPI
    path('api/kpi/avg/', views.kpi_national_avg),
    path('api/kpi/movers/', views.kpi_movers),

    # 🔌 И все остальные API (weather, prices)
    path('api/', include('analytics.urls')),
]
