"""
Улучшенный сервис для Random Forest Regressor с расширенными признаками.

Добавлены признаки:
- Погода (температура, осадки, влажность)
- Курс USD
- Логистика
- Lag features (предыдущие значения цен: prev_1, prev_2, prev_3, prev_7)
- Временные признаки (день недели, месяц, квартал)

Это значительно улучшает точность прогнозирования!
"""
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score, mean_absolute_error
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
import logging

logger = logging.getLogger(__name__)


class EnhancedPriceForecastService:
    """Улучшенный сервис для прогнозирования цен с помощью Random Forest Regressor"""
    
    @staticmethod
    def prepare_features(
        dates: List[str],
        prices: List[float],
        weather_data: Optional[Dict] = None,
        usd_rates: Optional[Dict] = None,
        logistics_data: Optional[Dict] = None
    ) -> Tuple[np.ndarray, np.ndarray, List[str]]:
        """
        Подготовка расширенных признаков для Random Forest Regressor.
        
        Признаки:
        1. Временные:
           - Дни от начала (временной тренд)
           - Месяц (сезонность)
           - День месяца
           - День недели
           - Неделя года
           - Квартал
        
        2. Lag features (окно временного ряда):
           - prev_1 (цена 1 день назад)
           - prev_2 (цена 2 дня назад)
           - prev_3 (цена 3 дня назад)
           - prev_7 (цена 7 дней назад)
        
        3. Погода:
           - Температура
           - Осадки (precipitation)
           - Влажность
        
        4. Экономические:
           - Курс USD
        
        5. Логистика:
           - Стоимость логистики (если доступна)
        
        Args:
            dates: Список дат в формате 'YYYY-MM-DD'
            prices: Список цен
            weather_data: Dict {date: {temperature, precipitation, humidity}}
            usd_rates: Dict {date: rate}
            logistics_data: Dict {date: cost}
            
        Returns:
            X: Матрица признаков (n_samples, n_features)
            y: Вектор целевых значений (цены)
            valid_dates: Список дат, для которых удалось создать признаки
        """
        X = []
        y = []
        valid_dates = []
        
        if not dates or not prices:
            return np.array([]), np.array([]), []
        
        # Первая дата как точка отсчета
        base_date = datetime.fromisoformat(dates[0])
        
        # Создаем словари для быстрого доступа
        price_dict = {date: price for date, price in zip(dates, prices)}
        
        for i, (date_str, price) in enumerate(zip(dates, prices)):
            try:
                date = datetime.fromisoformat(date_str)
                features = []
                
                # ========== ВРЕМЕННЫЕ ПРИЗНАКИ ==========
                # Дни от начала
                days_from_start = (date - base_date).days
                features.append(days_from_start)
                
                # Месяц (1-12)
                features.append(date.month)
                
                # День месяца (1-31)
                features.append(date.day)
                
                # День недели (0=понедельник, 6=воскресенье)
                features.append(date.weekday())
                
                # Неделя года (1-52)
                features.append(date.isocalendar()[1])
                
                # Квартал (1-4)
                features.append((date.month - 1) // 3 + 1)
                
                # ========== LAG FEATURES (окно временного ряда) ==========
                # prev_1: цена 1 день назад
                prev_1_date = (date - timedelta(days=1)).strftime('%Y-%m-%d')
                prev_1 = price_dict.get(prev_1_date, price)  # Если нет данных, используем текущую цену
                features.append(float(prev_1))
                
                # prev_2: цена 2 дня назад
                prev_2_date = (date - timedelta(days=2)).strftime('%Y-%m-%d')
                prev_2 = price_dict.get(prev_2_date, price)
                features.append(float(prev_2))
                
                # prev_3: цена 3 дня назад
                prev_3_date = (date - timedelta(days=3)).strftime('%Y-%m-%d')
                prev_3 = price_dict.get(prev_3_date, price)
                features.append(float(prev_3))
                
                # prev_7: цена 7 дней назад
                prev_7_date = (date - timedelta(days=7)).strftime('%Y-%m-%d')
                prev_7 = price_dict.get(prev_7_date, price)
                features.append(float(prev_7))
                
                # ========== ПОГОДА ==========
                if weather_data and date_str in weather_data:
                    weather = weather_data[date_str]
                    features.append(float(weather.get('temperature', 15.0)))
                    features.append(float(weather.get('precipitation', 0.0)))
                    features.append(float(weather.get('humidity', 50.0)))
                else:
                    # Если нет данных о погоде, используем средние значения
                    features.extend([15.0, 0.0, 50.0])
                
                # ========== КУРС USD ==========
                if usd_rates and date_str in usd_rates:
                    features.append(float(usd_rates[date_str]))
                else:
                    # Если нет данных, используем средний курс (примерно 89 сом)
                    features.append(89.0)
                
                # ========== ЛОГИСТИКА ==========
                if logistics_data and date_str in logistics_data:
                    features.append(float(logistics_data[date_str]))
                else:
                    # Если нет данных, используем среднюю стоимость
                    features.append(5.0)
                
                X.append(features)
                y.append(float(price))
                valid_dates.append(date_str)
                
            except Exception as e:
                logger.warning(f"Error processing date {date_str}: {e}")
                continue
        
        return np.array(X), np.array(y), valid_dates
    
    @staticmethod
    def train_and_predict(
        historical_dates: List[str],
        historical_prices: List[float],
        forecast_days: int = 14,
        weather_data: Optional[Dict] = None,
        usd_rates: Optional[Dict] = None,
        logistics_data: Optional[Dict] = None,
        n_estimators: int = 150,
        max_depth: int = 15
    ) -> Dict:
        """
        Обучает улучшенный Random Forest Regressor и делает прогноз.
        
        Args:
            historical_dates: Исторические даты
            historical_prices: Исторические цены
            forecast_days: Количество дней для прогноза
            weather_data: Данные о погоде {date: {temperature, precipitation, humidity}}
            usd_rates: Курсы USD {date: rate}
            logistics_data: Данные о логистике {date: cost}
            n_estimators: Количество деревьев (увеличено до 150)
            max_depth: Максимальная глубина (увеличена до 15)
            
        Returns:
            Dict с метриками, прогнозом и важностью признаков
        """
        if len(historical_dates) < 10:
            raise ValueError("Недостаточно данных для обучения. Нужно минимум 10 записей.")
        
        # Подготовка данных с расширенными признаками
        X, y, valid_dates = EnhancedPriceForecastService.prepare_features(
            historical_dates,
            historical_prices,
            weather_data,
            usd_rates,
            logistics_data
        )
        
        if len(X) == 0:
            raise ValueError("Не удалось подготовить данные")
        
        # Нужно минимум 7 записей для lag features
        if len(X) < 7:
            raise ValueError("Недостаточно данных для lag features. Нужно минимум 7 записей.")
        
        # Разделение на train/test (80/20)
        split_idx = int(len(X) * 0.8)
        X_train, X_test = X[:split_idx], X[split_idx:]
        y_train, y_test = y[:split_idx], y[split_idx:]
        
        # Обучение улучшенной модели
        model = RandomForestRegressor(
            n_estimators=n_estimators,
            max_depth=max_depth,
            random_state=42,
            n_jobs=-1,
            min_samples_split=5,
            min_samples_leaf=2,
            max_features='sqrt'  # Используем sqrt для лучшей производительности
        )
        model.fit(X_train, y_train)
        
        # Предсказания на тестовой выборке
        y_pred_test = model.predict(X_test)
        
        # Метрики
        rmse = np.sqrt(mean_squared_error(y_test, y_pred_test))
        mae = mean_absolute_error(y_test, y_pred_test)
        r2 = r2_score(y_test, y_pred_test)
        
        # Предсказания для всех исторических данных
        y_pred_all = model.predict(X)
        
        # Важность признаков
        feature_names = [
            'Дни от начала', 'Месяц', 'День месяца', 'День недели', 'Неделя года', 'Квартал',
            'Цена (день-1)', 'Цена (день-2)', 'Цена (день-3)', 'Цена (день-7)',
            'Температура', 'Осадки', 'Влажность',
            'Курс USD', 'Логистика'
        ]
        importances = model.feature_importances_
        feature_importances = {
            name: float(importance) 
            for name, importance in zip(feature_names, importances)
        }
        
        # Прогноз на будущее
        last_date = datetime.fromisoformat(historical_dates[-1])
        base_date = datetime.fromisoformat(historical_dates[0])
        price_dict = {date: price for date, price in zip(historical_dates, historical_prices)}
        
        forecast = []
        for i in range(1, forecast_days + 1):
            future_date = last_date + timedelta(days=i)
            date_str = future_date.strftime('%Y-%m-%d')
            
            features = []
            
            # Временные признаки
            days_from_start = (future_date - base_date).days
            features.append(days_from_start)
            features.append(future_date.month)
            features.append(future_date.day)
            features.append(future_date.weekday())
            features.append(future_date.isocalendar()[1])
            features.append((future_date.month - 1) // 3 + 1)
            
            # Lag features (используем последние известные цены)
            prev_1_date = (future_date - timedelta(days=1)).strftime('%Y-%m-%d')
            prev_1 = price_dict.get(prev_1_date, historical_prices[-1])
            features.append(float(prev_1))
            
            prev_2_date = (future_date - timedelta(days=2)).strftime('%Y-%m-%d')
            prev_2 = price_dict.get(prev_2_date, historical_prices[-1])
            features.append(float(prev_2))
            
            prev_3_date = (future_date - timedelta(days=3)).strftime('%Y-%m-%d')
            prev_3 = price_dict.get(prev_3_date, historical_prices[-1])
            features.append(float(prev_3))
            
            prev_7_date = (future_date - timedelta(days=7)).strftime('%Y-%m-%d')
            prev_7 = price_dict.get(prev_7_date, historical_prices[-1])
            features.append(float(prev_7))
            
            # Погода (используем последние известные данные или средние)
            if weather_data and date_str in weather_data:
                weather = weather_data[date_str]
                features.append(float(weather.get('temperature', 15.0)))
                features.append(float(weather.get('precipitation', 0.0)))
                features.append(float(weather.get('humidity', 50.0)))
            else:
                # Используем средние значения или последние известные
                features.extend([15.0, 0.0, 50.0])
            
            # Курс USD
            if usd_rates and date_str in usd_rates:
                features.append(float(usd_rates[date_str]))
            else:
                # Используем последний известный курс
                if usd_rates:
                    last_usd = list(usd_rates.values())[-1] if usd_rates else 89.0
                    features.append(float(last_usd))
                else:
                    features.append(89.0)
            
            # Логистика
            if logistics_data and date_str in logistics_data:
                features.append(float(logistics_data[date_str]))
            else:
                features.append(5.0)
            
            X_future = np.array([features])
            predicted_price = model.predict(X_future)[0]
            
            # Доверительный интервал (±10% от цены)
            confidence_interval = predicted_price * 0.1
            
            forecast.append({
                'date': date_str,
                'predicted_price': round(float(predicted_price), 2),
                'min_price': round(float(predicted_price - confidence_interval), 2),
                'max_price': round(float(predicted_price + confidence_interval), 2),
            })
        
        return {
            'model_metrics': {
                'rmse': round(float(rmse), 2),
                'mae': round(float(mae), 2),
                'r2': round(float(r2), 3),
                'train_samples': len(X_train),
                'test_samples': len(X_test),
            },
            'forecast': forecast,
            'historical_fit': [
                {
                    'date': date,
                    'actual_price': round(float(price), 2),
                    'predicted_price': round(float(pred), 2)
                }
                for date, price, pred in zip(valid_dates, y, y_pred_all)
            ],
            'feature_importances': feature_importances
        }

