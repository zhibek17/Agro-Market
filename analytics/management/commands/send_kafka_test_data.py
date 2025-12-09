"""
Django management команда для отправки тестовых данных в Kafka топик 'prices'.
Использование: python manage.py send_kafka_test_data [--count N] [--interval SECONDS]
"""
from django.core.management.base import BaseCommand
from kafka import KafkaProducer
import json
import time
import random
from datetime import datetime, timedelta


class Command(BaseCommand):
    help = "Отправляет тестовые данные в Kafka топик 'prices' для демонстрации real-time дашборда"

    def add_arguments(self, parser):
        parser.add_argument(
            '--count',
            type=int,
            default=0,
            help='Количество сообщений для отправки (0 = бесконечно)',
        )
        parser.add_argument(
            '--interval',
            type=float,
            default=2.0,
            help='Интервал между сообщениями в секундах (по умолчанию 2.0)',
        )

    def handle(self, *args, **options):
        count = options['count']
        interval = options['interval']
        
        self.stdout.write(self.style.SUCCESS("🚀 Kafka Producer запущен..."))
        
        try:
            producer = KafkaProducer(
                bootstrap_servers=['localhost:9092'],
                value_serializer=lambda v: json.dumps(v).encode('utf-8')
            )

            self.stdout.write(self.style.SUCCESS(f"✅ Подключено к Kafka"))
            self.stdout.write(f"📤 Отправка данных в топик 'prices'...")
            if count > 0:
                self.stdout.write(f"   Количество сообщений: {count}")
            else:
                self.stdout.write(f"   Режим: бесконечная отправка (Ctrl+C для остановки)")
            self.stdout.write(f"   Интервал: {interval} секунд\n")
            
            products = [
                "Potato", "Tomato", "Onion", "Carrot", "Apple",
                "Rice", "Beef", "Milk", "Eggs", "Cucumber",
                "Cabbage", "Garlic", "Bell_Pepper", "Banana", "Orange",
            ]
            
            regions = [
                "Bishkek", "Osh", "Jalal-Abad", "Naryn", "Talas", "Batken", "Chui"
            ]
            
            base_prices = {
                "Potato": 40, "Tomato": 120, "Onion": 50, "Carrot": 60, "Apple": 100,
                "Rice": 80, "Beef": 400, "Milk": 70, "Eggs": 90, "Cucumber": 100,
                "Cabbage": 35, "Garlic": 200, "Bell_Pepper": 150, "Banana": 80, "Orange": 90,
            }
            
            sent = 0
            
            try:
                while count == 0 or sent < count:
                    product = random.choice(products)
                    region = random.choice(regions)
                    base_price = base_prices.get(product, 50)
                    # Добавляем случайные колебания цены
                    price = round(base_price * random.uniform(0.85, 1.15), 2)
                    volume = random.randint(100, 2000)
                    
                    # Генерируем дату (последние 30 дней)
                    days_ago = random.randint(0, 30)
                    date = (datetime.now() - timedelta(days=days_ago)).strftime('%Y-%m-%d')
                    
                    message = {
                        "product": product,
                        "region": region,
                        "date": date,
                        "price": price,
                        "volume": volume,
                        "temp": round(random.uniform(-5, 25), 1),
                        "precip": round(random.uniform(0, 10), 2),
                        "usd_rate": round(random.uniform(80, 95), 2),
                        "source": "test_producer"
                    }
                    
                    producer.send("prices", value=message)
                    sent += 1
                    
                    self.stdout.write(
                        self.style.SUCCESS(
                            f"  [{sent}] 📤 {product} | {region} | {price} сом | {date}"
                        )
                    )
                    
                    if count == 0 or sent < count:
                        time.sleep(interval)
                        
            except KeyboardInterrupt:
                self.stdout.write(self.style.WARNING("\n\n🛑 Остановлено пользователем"))
            finally:
                producer.flush()
                producer.close()
                self.stdout.write(self.style.SUCCESS(f"\n✅ Отправлено {sent} сообщений"))
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"\n❌ Ошибка: {e}")
            )
            self.stdout.write(
                self.style.WARNING("Убедитесь, что Kafka запущен: docker-compose up -d kafka zookeeper")
            )

