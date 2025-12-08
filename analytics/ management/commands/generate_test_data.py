from django.core.management.base import BaseCommand
from faker import Faker
from kafka import KafkaProducer
import json
import random

fake = Faker()

class Command(BaseCommand):
    help = "Generate test data and send it to Kafka topic 'prices'"

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("🌱 Generating test data..."))

        producer = KafkaProducer(
            bootstrap_servers='localhost:9092',
            value_serializer=lambda v: json.dumps(v).encode('utf-8')
        )

        for i in range(10):
            message = {
                "product": fake.word(),
                "price": round(random.uniform(10, 500), 2),
                "region": fake.city()
            }
            producer.send("prices", message)
            self.stdout.write(f"📤 Sent: {message}")

        self.stdout.write(self.style.SUCCESS("✅ Test data generation complete!"))
