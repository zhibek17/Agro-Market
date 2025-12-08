

from django.db import connection
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class OLAPService:

    @staticmethod
    def get_rollup_by_region(filters: Dict = None) -> List[Dict]:
        """
        ROLLUP по регионам: страна → регион → город
        """
        where_clause = ""
        params = []

        if filters:
            conditions = []
            if filters.get('category'):
                conditions.append("dp.category = %s")
                params.append(filters['category'])
            if filters.get('start_date'):
                conditions.append("dd.date >= %s")
                params.append(filters['start_date'])
            if filters.get('end_date'):
                conditions.append("dd.date <= %s")
                params.append(filters['end_date'])

            if conditions:
                where_clause = "WHERE " + " AND ".join(conditions)

        query = f"""
            SELECT 
                dr.country,
                dr.region,
                dr.city,
                SUM(fm.revenue) as total_revenue,
                AVG(fm.price) as avg_price,
                SUM(fm.quantity) as total_quantity,
                COUNT(*) as record_count
            FROM dwh.fact_metrics fm
            JOIN dwh.dim_region dr ON fm.region_key = dr.region_key
            JOIN dwh.dim_product dp ON fm.product_key = dp.product_key
            JOIN dwh.dim_date dd ON fm.date_key = dd.date_key
            {where_clause}
            GROUP BY ROLLUP(dr.country, dr.region, dr.city)
            ORDER BY 
                CASE WHEN dr.country IS NULL THEN 1 ELSE 0 END,
                dr.country,
                CASE WHEN dr.region IS NULL THEN 1 ELSE 0 END,
                dr.region,
                CASE WHEN dr.city IS NULL THEN 1 ELSE 0 END,
                dr.city
        """

        with connection.cursor() as cursor:
            cursor.execute(query, params)
            columns = [col[0] for col in cursor.description]
            results = [dict(zip(columns, row)) for row in cursor.fetchall()]

        # Структурирование результатов
        structured_results = []
        for row in results:
            level = 'total' if not row['country'] else \
                    'country' if not row['region'] else \
                    'region' if not row['city'] else 'city'

            structured_results.append({
                'level': level,
                'country': row['country'],
                'region': row['region'],
                'city': row['city'],
                'total_revenue': float(row['total_revenue'] or 0),
                'avg_price': float(row['avg_price'] or 0),
                'total_quantity': int(row['total_quantity'] or 0),
                'record_count': int(row['record_count'])
            })

        logger.info(f"ROLLUP query returned {len(structured_results)} rows")
        return structured_results

    @staticmethod
    def get_drilldown_countries(filters: Dict = None) -> List[Dict]:
        """Получить список стран (верхний уровень)"""
        where_clause = ""
        params = []

        if filters:
            conditions = []
            if filters.get('category'):
                conditions.append("dp.category = %s")
                params.append(filters['category'])
            if conditions:
                where_clause = "WHERE " + " AND ".join(conditions)

        query = f"""
            SELECT 
                dr.country,
                SUM(fm.revenue) as total_revenue,
                AVG(fm.price) as avg_price,
                COUNT(DISTINCT dr.region) as region_count
            FROM dwh.fact_metrics fm
            JOIN dwh.dim_region dr ON fm.region_key = dr.region_key
            JOIN dwh.dim_product dp ON fm.product_key = dp.product_key
            {where_clause}
            GROUP BY dr.country
            ORDER BY total_revenue DESC
        """

        with connection.cursor() as cursor:
            cursor.execute(query, params)
            columns = [col[0] for col in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    @staticmethod
    def get_drilldown_regions(country: str, filters: Dict = None) -> List[Dict]:
        """Получить регионы для выбранной страны"""
        params = [country]
        where_clause = "WHERE dr.country = %s"

        if filters and filters.get('category'):
            where_clause += " AND dp.category = %s"
            params.append(filters['category'])

        query = f"""
            SELECT 
                dr.region,
                dr.country,
                SUM(fm.revenue) as total_revenue,
                AVG(fm.price) as avg_price,
                COUNT(DISTINCT dr.city) as city_count
            FROM dwh.fact_metrics fm
            JOIN dwh.dim_region dr ON fm.region_key = dr.region_key
            JOIN dwh.dim_product dp ON fm.product_key = dp.product_key
            {where_clause}
            GROUP BY dr.country, dr.region
            ORDER BY total_revenue DESC
        """

        with connection.cursor() as cursor:
            cursor.execute(query, params)
            columns = [col[0] for col in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

    @staticmethod
    def get_drilldown_cities(country: str, region: str, filters: Dict = None) -> List[Dict]:
        """Получить города для выбранного региона"""
        params = [country, region]
        where_clause = "WHERE dr.country = %s AND dr.region = %s"

        if filters and filters.get('category'):
            where_clause += " AND dp.category = %s"
            params.append(filters['category'])

        query = f"""
            SELECT 
                dr.city,
                dr.region,
                dr.country,
                SUM(fm.revenue) as total_revenue,
                AVG(fm.price) as avg_price,
                SUM(fm.quantity) as total_quantity
            FROM dwh.fact_metrics fm
            JOIN dwh.dim_region dr ON fm.region_key = dr.region_key
            JOIN dwh.dim_product dp ON fm.product_key = dp.product_key
            {where_clause}
            GROUP BY dr.country, dr.region, dr.city
            ORDER BY total_revenue DESC

        with connection.cursor() as cursor:
            cursor.execute(query, params)
            columns = [col[0] for col in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]
"""


def get_revenue_rollup():
    return None