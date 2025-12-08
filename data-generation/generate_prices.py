import random
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

# ----- Настройки генерации -----

# 30 продуктов, чтобы выйти на 150k+ строк
PRODUCTS = [
    "Potato", "Tomato", "Onion", "Carrot", "Apple",
    "Rice", "Beef", "Milk", "Eggs", "Cucumber",
    "Cabbage", "Garlic", "Bell_Pepper", "Banana", "Orange",
    "Flour", "Sugar", "Salt", "Butter", "Cheese",
    "Chicken", "Lamb", "Pasta", "Buckwheat", "Tomato_Paste",
    "Yogurt", "Cottage_Cheese", "Sunflower_Oil", "Tea", "Coffee"
]

REGIONS = [
    "Bishkek", "Osh", "Jalal-Abad",
    "Naryn", "Talas", "Batken", "Chui"
]

START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2025, 1, 1)  # не включительно

OUTPUT_DIR = Path("data-generation/output")
OUTPUT_FILE = OUTPUT_DIR / "agro_prices_150k.csv"

RANDOM_SEED = 42  # чтобы генерация была воспроизводимой


def generate_prices():
    random.seed(RANDOM_SEED)

    rows = []
    current_date = START_DATE

    while current_date < END_DATE:
        # Немного сезонности: зимой овощи дороже, летом дешевле
        month = current_date.month

        for product in PRODUCTS:
            for region in REGIONS:
                # Базовая цена по продукту
                base_price = get_base_price(product)

                # Сезонный коэффициент
                seasonal_coef = get_seasonal_coef(product, month)

                # Региональный коэффициент (например, Бишкек чуть дороже)
                region_coef = get_region_coef(region)

                price = base_price * seasonal_coef * region_coef
                price = round(random.uniform(price * 0.9, price * 1.1), 2)

                # Объём поставки
                volume = random.randint(200, 2500)

                # Погода (псевдо-реалистичная)
                temp, precip = get_weather_for_region_and_date(region, month)

                # Курс доллара (примерно 80–95)
                usd_rate = round(random.uniform(80, 95), 2)

                rows.append([
                    current_date.date().isoformat(),  # date
                    product,                          # product
                    region,                           # region
                    price,                            # price
                    "kg",                             # unit (упрощённо)
                    volume,                           # volume
                    round(temp, 1),                   # temp
                    round(precip, 2),                 # precip
                    usd_rate,                         # usd_rate
                    "Synthetic"                       # source
                ])

        current_date += timedelta(days=1)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows, columns=[
        "date",
        "product",
        "region",
        "price",
        "unit",
        "volume",
        "temp",
        "precip",
        "usd_rate",
        "source"
    ])
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"✅ Generated {len(df):,} rows to {OUTPUT_FILE}")


def get_base_price(product: str) -> float:
    """Базовая цена по продукту (в сомах за кг)."""
    cheap = ["Potato", "Onion", "Carrot", "Cabbage", "Flour", "Sugar", "Salt"]
    mid = ["Tomato", "Apple", "Rice", "Milk", "Eggs", "Cucumber", "Banana",
           "Orange", "Pasta", "Buckwheat", "Tomato_Paste", "Yogurt",
           "Cottage_Cheese", "Sunflower_Oil", "Tea"]
    expensive = ["Beef", "Chicken", "Lamb", "Butter", "Cheese", "Coffee"]

    if product in cheap:
        return random.uniform(20, 60)
    if product in mid:
        return random.uniform(50, 150)
    if product in expensive:
        return random.uniform(200, 600)
    return random.uniform(40, 120)


def get_seasonal_coef(product: str, month: int) -> float:
    """Простая сезонная логика."""
    # Летом овощи дешевле, зимой дороже
    summer_months = {6, 7, 8}
    winter_months = {12, 1, 2}

    if product in ["Tomato", "Cucumber", "Bell_Pepper"]:
        if month in summer_months:
            return 0.7
        if month in winter_months:
            return 1.4
    if product in ["Potato", "Onion", "Carrot", "Cabbage"]:
        if month in winter_months:
            return 1.2
    # мясо немного дороже к праздникам (допустим, декабрь)
    if product in ["Beef", "Lamb", "Chicken"] and month == 12:
        return 1.2

    return 1.0


def get_region_coef(region: str) -> float:
    """Региональные различия в ценах."""
    if region == "Bishkek":
        return 1.05
    if region == "Osh":
        return 0.98
    if region == "Naryn":
        return 1.08
    if region == "Batken":
        return 0.95
    return 1.0


def get_weather_for_region_and_date(region: str, month: int) -> tuple[float, float]:
    """Очень упрощённая модель погоды."""
    # Базовая температура по месяцам (Цельсий)
    base_temp_by_month = {
        1: -5, 2: -3, 3: 2, 4: 10,
        5: 16, 6: 21, 7: 24, 8: 23,
        9: 17, 10: 10, 11: 3, 12: -1
    }
    base_temp = base_temp_by_month.get(month, 10)

    # Коррекция по региону
    if region in ["Naryn"]:
        base_temp -= 5
    elif region in ["Osh", "Jalal-Abad", "Batken"]:
        base_temp += 3

    temp = random.uniform(base_temp - 3, base_temp + 3)

    # Осадки (мм)
    if month in [3, 4, 5]:
        precip = random.uniform(1, 15)
    else:
        precip = random.uniform(0, 8)

    return temp, precip


if __name__ == "__main__":
    generate_prices()
