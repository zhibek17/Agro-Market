import os
import django
import random
from datetime import datetime, timedelta
from decimal import Decimal

# Настройка окружения Django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

# Импорт моделей (после django.setup!)
from dwh.models import Region, Product, PriceRecord, WeatherRecord, LogisticsCost, CurrencyRate


def run_seed():
    print("🌱 Начинаем посев данных...")

    # 1. Создаем Регионы
    regions_list = ["Бишкек", "Ош", "Нарын", "Талас", "Джалал-Абад", "Баткен", "Иссык-Куль"]
    db_regions = []
    for r in regions_list:
        obj, created = Region.objects.get_or_create(name=r)
        db_regions.append(obj)
    print(f"✅ Регионы готовы: {len(db_regions)}")

    # 2. Создаем Продукты
    products_data = {
        "Картофель": "Овощи",
        "Морковь": "Овощи",
        "Лук репчатый": "Овощи",
        "Пшеница": "Зерновые",
        "Мука 1 сорт": "Мучное",
        "Говядина": "Мясо",
        "Баранина": "Мясо",
        "Молоко": "Молочка"
    }
    db_products = []
    for name, cat in products_data.items():
        obj, created = Product.objects.get_or_create(name=name, defaults={'category': cat})
        db_products.append(obj)
    print(f"✅ Продукты готовы: {len(db_products)}")

    # 3. Генерируем Цены и Погоду за последние 30 дней
    today = datetime.now().date()
    price_count = 0
    weather_count = 0

    for i in range(30):  # Проходим по 30 дням назад
        current_date = today - timedelta(days=i)

        # Для каждого региона...
        for region in db_regions:
            # ...создаем погоду
            WeatherRecord.objects.get_or_create(
                region=region,
                date=current_date,
                defaults={
                    'temperature': random.uniform(-5, 25),  # Температура от -5 до +25
                    'precipitation': random.choice([0, 0, 0, 5, 12.5]),  # Дождик иногда
                    'humidity': random.uniform(30, 80)
                }
            )
            weather_count += 1

            # ...для каждого продукта создаем цену
            for product in db_products:
                # Базовая цена зависит от типа продукта
                base_price = 20
                if product.name in ["Говядина", "Баранина"]:
                    base_price = 450
                elif product.name in ["Пшеница", "Мука 1 сорт"]:
                    base_price = 40

                # Добавляем случайный шум (+/- 10%) и региональный коэффициент
                fluctuation = random.uniform(0.9, 1.1)
                reg_coeff = 1.0
                if region.name == "Бишкек": reg_coeff = 1.15  # В столице дороже
                if region.name == "Нарын" and product.category == "Мясо": reg_coeff = 0.9  # В Нарыне мясо дешевле

                final_price = Decimal(base_price * fluctuation * reg_coeff)

                PriceRecord.objects.create(
                    product=product,
                    region=region,
                    date=current_date,
                    price=final_price
                )
                price_count += 1

    print(f"✅ Загружено {weather_count} записей погоды")
    print(f"✅ Загружено {price_count} записей цен")
    print("🎉 Успешно завершено!")


if __name__ == "__main__":
    run_seed()