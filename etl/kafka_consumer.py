from django.core.management.base import BaseCommand
from kafka import KafkaConsumer
from django.conf import settings
import json

class Command(BaseCommand):
    help = "Consume messages from Kafka"

    def handle(self, *args, **kwargs):
        self.stdout.write("🔥 Kafka consumer started...")

        consumer = KafkaConsumer(
            settings.KAFKA_CONFIG['topic_raw_data'],
            bootstrap_servers=settings.KAFKA_CONFIG['bootstrap_servers'],
            value_deserializer=lambda x: json.loads(x.decode('utf-8')),
            auto_offset_reset='earliest'
        )

        for msg in consumer:
            self.stdout.write(f"📩 Received: {msg.value}")
