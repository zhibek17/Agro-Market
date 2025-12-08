from django.core.management.base import BaseCommand
from django.db import transaction
from dwh.models import Region, Product, PriceRecord, WeatherRecord, CurrencyRate
from pathlib import Path
from datetime import datetime
import csv


class Command(BaseCommand):
    help = "Импортирует agro_prices_150k.csv в таблицы Django (Region, Product, PriceRecord, WeatherRecord, CurrencyRate)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--path",
            default="data-generation/output/agro_prices_150k.csv",
            help="Путь до CSV (по умолчанию data-generation/output/agro_prices_150k.csv)",
        )
        parser.add_argument(
            "--limit",
            type=int,
            help="Ограничить количество строк (для быстрой загрузки при тесте)",
        )
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Очистить существующие записи перед загрузкой",
        )

    def handle(self, *args, **options):
        csv_path = Path(options["path"])
        limit = options.get("limit")
        reset = options.get("reset")

        if not csv_path.exists():
            self.stderr.write(self.style.ERROR(f"CSV не найден по пути: {csv_path}"))
            return

        self.stdout.write(f"📂 Читаем файл: {csv_path}")

        if reset:
            self.stdout.write("🧹 Очищаем таблицы PriceRecord / WeatherRecord / CurrencyRate ...")
            PriceRecord.objects.all().delete()
            WeatherRecord.objects.all().delete()
            CurrencyRate.objects.all().delete()

        rows_processed = 0
        weather_written = set()
        currency_written = set()

        with csv_path.open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            with transaction.atomic():
                for row in reader:
                    if limit and rows_processed >= limit:
                        break

                    # 1. Регион / продукт
                    region, _ = Region.objects.get_or_create(name=row["region"])
                    product, _ = Product.objects.get_or_create(
                        name=row["product"],
                        defaults={"category": "Imported"},
                    )

                    # 2. Дата
                    date = datetime.fromisoformat(row["date"]).date()

                    # 3. Цена
                    PriceRecord.objects.update_or_create(
                        product=product,
                        region=region,
                        date=date,
                        defaults={"price": row["price"]},
                    )

                    # 4. Погода (одна запись на день/регион)
                    weather_key = (region.id, date)
                    if weather_key not in weather_written:
                        WeatherRecord.objects.update_or_create(
                            region=region,
                            date=date,
                            defaults={
                                "temperature": row.get("temp") or 0,
                                "precipitation": row.get("precip") or 0,
                                "humidity": 0,
                            },
                        )
                        weather_written.add(weather_key)

                    # 5. Курс валют (берем USD)
                    if date not in currency_written:
                        CurrencyRate.objects.update_or_create(
                            currency="USD",
                            date=date,
                            defaults={"rate": row.get("usd_rate") or 0},
                        )
                        currency_written.add(date)

                    rows_processed += 1
                    if rows_processed % 5000 == 0:
                        self.stdout.write(f"   ... загружено {rows_processed} строк")

        self.stdout.write(self.style.SUCCESS(f"✅ Импорт завершен. Всего обработано {rows_processed} строк."))

