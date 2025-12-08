from django.core.management.base import BaseCommand
from kafka import KafkaConsumer

class Command(BaseCommand):
    help = "Consumes messages from Kafka and prints them"

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS("🔥 Kafka consumer started..."))

        consumer = KafkaConsumer(
            "prices",
            bootstrap_servers="localhost:9092",
            auto_offset_reset="earliest",
            enable_auto_commit=True,
            value_deserializer=lambda x: x.decode("utf-8"),
        )

        for msg in consumer:
            self.stdout.write(self.style.WARNING(f"📩 Message: {msg.value}"))
