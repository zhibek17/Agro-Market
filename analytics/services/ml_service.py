from django.db import connection
from typing import Dict, List
import numpy as np

class MLService:

    @staticmethod
    def get_forecast_data(filters: Dict = None) -> List[Dict]:
        """Получить данные прогнозов"""
        where_clause = ""
        params = []

        if filters:
            conditions = []
            if filters.get('product_id'):
                conditions.append("dp.product_id = %s")
                params.append(filters['product_id'])
            if filters.get('country'):
                conditions.append("dr.country = %s")
                params.append(filters['country'])
            if conditions:
                where_clause = "WHERE " + " AND ".join(conditions)

        query = f"""
            SELECT 
                dd.date,
                dd.month_name,
                ff.actual_value,
                ff.predicted_value,
                ff.predicted_class,
                dp.product_name,
                dr.region
            FROM dwh.fact_forecast ff
            JOIN dwh.dim_product dp ON ff.product_key = dp.product_key
            JOIN dwh.dim_region dr ON ff.region_key = dr.region_key
            JOIN dwh.dim_date dd ON ff.date_key = dd.date_key
            {where_clause}
            ORDER BY dd.date
            LIMIT 100
        """

        try:
            with connection.cursor() as cursor:
                cursor.execute(query, params)
                columns = [col[0] for col in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]
        except Exception:
            # Таблица не существует или нет данных
            return []

    @staticmethod
    def get_regression_metrics() -> Dict:
        """Получить метрики регрессии"""
        query = """
            SELECT 
                actual_value,
                predicted_value
            FROM dwh.fact_forecast
            WHERE actual_value IS NOT NULL
        """

        try:
            with connection.cursor() as cursor:
                cursor.execute(query)
                results = cursor.fetchall()
        except Exception as e:
            # Таблица не существует или нет данных - это нормально, не логируем как ошибку
            return {
                'rmse': 0,
                'mae': 0,
                'r2': 0,
                'count': 0
            }

        if not results:
            return {
                'rmse': 0,
                'mae': 0,
                'r2': 0,
                'count': 0
            }

        actual = np.array([float(r[0]) for r in results])
        predicted = np.array([float(r[1]) for r in results])

        # RMSE
        rmse = np.sqrt(np.mean((actual - predicted) ** 2))

        # MAE
        mae = np.mean(np.abs(actual - predicted))

        # R²
        ss_tot = np.sum((actual - np.mean(actual)) ** 2)
        ss_res = np.sum((actual - predicted) ** 2)
        r2 = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        return {
            'rmse': round(float(rmse), 2),
            'mae': round(float(mae), 2),
            'r2': round(float(r2), 3),
            'count': len(results)
        }

    @staticmethod
    def get_confusion_matrix() -> Dict:
        """Получить confusion matrix для классификации"""
        query = """
            WITH actual_classes AS (
                SELECT 
                    CASE 
                        WHEN actual_value > LAG(actual_value) OVER (PARTITION BY product_key ORDER BY date_key) * 1.05 
                        THEN 'increase'
                        WHEN actual_value < LAG(actual_value) OVER (PARTITION BY product_key ORDER BY date_key) * 0.95 
                        THEN 'decrease'
                        ELSE 'stable'
                    END as actual_class,
                    predicted_class
                FROM dwh.fact_forecast
                WHERE actual_value IS NOT NULL
            )
            SELECT 
                actual_class,
                predicted_class,
                COUNT(*) as count
            FROM actual_classes
            WHERE actual_class IS NOT NULL
            GROUP BY actual_class, predicted_class
            ORDER BY actual_class, predicted_class
        """

        with connection.cursor() as cursor:
            cursor.execute(query)
            results = cursor.fetchall()

        # Формирование матрицы
        classes = ['decrease', 'stable', 'increase']
        matrix = [[0 for _ in range(3)] for _ in range(3)]

        class_to_idx = {cls: idx for idx, cls in enumerate(classes)}

        for actual, predicted, count in results:
            if actual in class_to_idx and predicted in class_to_idx:
                i = class_to_idx[actual]
                j = class_to_idx[predicted]
                matrix[i][j] = count

        # Расчет метрик
        total = sum(sum(row) for row in matrix)
        accuracy = sum(matrix[i][i] for i in range(3)) / total if total > 0 else 0

        return {
            'matrix': matrix,
            'classes': classes,
            'accuracy': round(accuracy, 3),
            'total_predictions': total
        }

    @staticmethod
    def get_classification_metrics() -> Dict:
        """Метрики классификации (precision, recall, f1)"""
        cm_data = MLService.get_confusion_matrix()
        matrix = cm_data['matrix']
        classes = cm_data['classes']

        metrics = {}
        for idx, cls in enumerate(classes):
            tp = matrix[idx][idx]
            fp = sum(matrix[i][idx] for i in range(3)) - tp
            fn = sum(matrix[idx]) - tp

            precision = tp / (tp + fp) if (tp + fp) > 0 else 0
            recall = tp / (tp + fn) if (tp + fn) > 0 else 0
            f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0

            metrics[cls] = {
                'precision': round(precision, 3),
                'recall': round(recall, 3),
                'f1': round(f1, 3)
            }

        # Средние значения
        avg_precision = np.mean([m['precision'] for m in metrics.values()])
        avg_recall = np.mean([m['recall'] for m in metrics.values()])
        avg_f1 = np.mean([m['f1'] for m in metrics.values()])

        return {
            'by_class': metrics,
            'average': {
                'precision': round(avg_precision, 3),
                'recall': round(avg_recall, 3),
                'f1': round(avg_f1, 3)
            }
        }
