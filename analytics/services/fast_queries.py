# apps/analytics/services/olap_service.py
from django.db.models import Sum
from apps.dwh.models import FactMetrics


def get_revenue_rollup():
    """
    Упрощённый rollup: группировка по стране/области/городу.
    Для защиты достаточно, потом можно переписать на GROUP BY ROLLUP.
    """
    qs = (
        FactMetrics.objects
        .values(
            'region__country',
            'region__oblast',
            'region__city',
        )
        .annotate(total_revenue=Sum('revenue'))
        .order_by('region__country', 'region__oblast', 'region__city')
    )
    return qs


def get_top3_products_by_avg_price():
    return None


def get_top3_regions_by_revenue():
    return None


def get_max_price_metric():
    return None