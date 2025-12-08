from django.core.management.base import BaseCommand
from django.db import connection
from dwh.models import PriceRecord, Product, Region


class Command(BaseCommand):
    help = 'Импорт данных из Spark (spark_raw_prices) в Django'

    def handle(self, *args, **options):
        self.stdout.write("🔄 Подключение к базе данных...")

        with connection.cursor() as cursor:
            # 1. Проверяем наличие таблицы Spark
            cursor.execute("SELECT to_regclass('spark_raw_prices');")
            if not cursor.fetchone()[0]:
                self.stdout.write(self.style.ERROR("❌ Таблица spark_raw_prices не найдена. Сначала запустите Spark."))
                return

            # 2. Выбираем данные
            cursor.execute("""
                SELECT product_name, region_name, "CAST(data.price AS FLOAT)", record_date 
                FROM spark_raw_prices
            """)
            raw_data = cursor.fetchall()

            if not raw_data:
                self.stdout.write("📭 В таблице spark_raw_prices нет данных.")
                return

            self.stdout.write(f"📥 Найдено {len(raw_data)} строк. Начинаем импорт...")

            # 3. Сохраняем в модели Django
            count = 0
            for row in raw_data:
                p_name, r_name, price, date_str = row

                # Пропускаем пустые цены
                if price is None:
                    continue

                # Создаем или берем регион
                region, _ = Region.objects.get_or_create(name=r_name)

                # Создаем или берем продукт
                product, _ = Product.objects.get_or_create(
                    name=p_name,
                    defaults={'category': 'Imported'}
                )

                # Создаем или обновляем запись о цене
                PriceRecord.objects.update_or_create(
                    product=product,
                    region=region,
                    date=date_str,
                    defaults={'price': price}
                )
                count += 1

                if count % 500 == 0:
                    self.stdout.write(f"   ... обработано {count}")

        self.stdout.write(self.style.SUCCESS(f"✅ Успешно! Импортировано {count} записей."))