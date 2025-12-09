"""
Django management команда для обучения ML модели на данных из PriceRecord.
Использование: python manage.py train_ml_model [--algorithm random_forest|linear] [--test-size 0.2]
"""
from django.core.management.base import BaseCommand
from django.db.models import Avg, Count
from dwh.models import PriceRecord, Product, Region, WeatherRecord
from analytics.models import MLModelMetrics
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Обучает ML модель для прогнозирования цен на основе исторических данных"

    def add_arguments(self, parser):
        parser.add_argument(
            '--algorithm',
            type=str,
            default='random_forest',
            choices=['random_forest', 'linear'],
            help='Алгоритм для обучения (random_forest или linear)',
        )
        parser.add_argument(
            '--test-size',
            type=float,
            default=0.2,
            help='Размер тестовой выборки (0.0-1.0)',
        )
        parser.add_argument(
            '--min-records',
            type=int,
            default=100,
            help='Минимальное количество записей для обучения',
        )

    def handle(self, *args, **options):
        algorithm = options['algorithm']
        test_size = options['test_size']
        min_records = options['min_records']
        
        self.stdout.write(self.style.SUCCESS("🤖 Начинаем обучение ML модели..."))
        
        # 1. Загружаем данные
        self.stdout.write("📊 Загрузка данных из БД...")
        
        # Получаем данные с ценами и связанными данными
        price_records = PriceRecord.objects.select_related('product', 'region').all()
        
        if price_records.count() < min_records:
            self.stdout.write(
                self.style.ERROR(
                    f"❌ Недостаточно данных для обучения. Найдено {price_records.count()} записей, требуется минимум {min_records}."
                )
            )
            self.stdout.write(
                self.style.WARNING("💡 Загрузите данные: python manage.py import_agro_csv")
            )
            return
        
        self.stdout.write(f"✅ Загружено {price_records.count()} записей")
        
        # 2. Подготовка признаков
        self.stdout.write("🔧 Подготовка признаков...")
        
        X = []  # Признаки
        y = []  # Целевая переменная (цена)
        
        for record in price_records:
            try:
                # Получаем погодные данные для региона и даты
                weather = WeatherRecord.objects.filter(
                    region=record.region,
                    date=record.date
                ).first()
                
                # Признаки
                features = [
                    float(record.product.id),  # ID продукта
                    float(record.region.id),   # ID региона
                    float(record.date.month),  # Месяц (сезонность)
                    float(weather.temperature) if weather else 15.0,  # Температура
                    float(weather.precipitation) if weather else 0.0,   # Осадки
                    float(weather.humidity) if weather else 50.0,      # Влажность
                ]
                
                X.append(features)
                y.append(float(record.price))
                
            except Exception as e:
                continue
        
        if len(X) < min_records:
            self.stdout.write(
                self.style.ERROR(f"❌ Недостаточно валидных данных: {len(X)} записей")
            )
            return
        
        X = np.array(X)
        y = np.array(y)
        
        self.stdout.write(f"✅ Подготовлено {len(X)} образцов с {len(X[0])} признаками")
        
        # 3. Разделение на train/test
        self.stdout.write(f"📦 Разделение данных (test_size={test_size})...")
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=42
        )
        
        self.stdout.write(f"   Train: {len(X_train)} | Test: {len(X_test)}")
        
        # 4. Обучение модели
        self.stdout.write(f"🎓 Обучение модели ({algorithm})...")
        
        if algorithm == 'random_forest':
            model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
        else:
            model = LinearRegression()
        
        model.fit(X_train, y_train)
        self.stdout.write(self.style.SUCCESS("✅ Модель обучена"))
        
        # 5. Оценка модели
        self.stdout.write("📈 Оценка модели...")
        
        y_pred_train = model.predict(X_train)
        y_pred_test = model.predict(X_test)
        
        rmse_train = np.sqrt(mean_squared_error(y_train, y_pred_train))
        rmse_test = np.sqrt(mean_squared_error(y_test, y_pred_test))
        mae_test = mean_absolute_error(y_test, y_pred_test)
        r2_test = r2_score(y_test, y_pred_test)
        
        self.stdout.write(self.style.SUCCESS("\n📊 Результаты обучения:"))
        self.stdout.write(f"   Train RMSE: {rmse_train:.2f} сом")
        self.stdout.write(f"   Test RMSE:  {rmse_test:.2f} сом")
        self.stdout.write(f"   Test MAE:   {mae_test:.2f} сом")
        self.stdout.write(f"   Test R²:    {r2_test:.3f}")
        
        # 6. Важность признаков (для Random Forest)
        feature_importances = {}
        if algorithm == 'random_forest':
            feature_names = ['Product ID', 'Region ID', 'Month', 'Temperature', 'Precipitation', 'Humidity']
            importances = model.feature_importances_
            self.stdout.write("\n🔍 Важность признаков:")
            for name, importance in sorted(zip(feature_names, importances), key=lambda x: x[1], reverse=True):
                self.stdout.write(f"   {name}: {importance:.3f}")
                feature_importances[name] = float(importance)
        
        # 7. Сохраняем метрики в БД
        self.stdout.write("\n💾 Сохранение метрик в БД...")
        try:
            MLModelMetrics.objects.create(
                algorithm=algorithm,
                rmse_train=rmse_train,
                rmse_test=rmse_test,
                mae_test=mae_test,
                r2_test=r2_test,
                train_count=len(X_train),
                test_count=len(X_test),
                feature_importances=feature_importances
            )
            self.stdout.write(self.style.SUCCESS("✅ Метрики сохранены в БД"))
        except Exception as e:
            self.stdout.write(self.style.WARNING(f"⚠️  Не удалось сохранить метрики: {e}"))
        
        self.stdout.write(self.style.SUCCESS("\n✅ Обучение завершено успешно!"))
        self.stdout.write(
            self.style.SUCCESS(
                f"\n📊 Метрики сохранены! Обновите страницу /ml/ чтобы увидеть результаты."
            )
        )

