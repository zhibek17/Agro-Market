import csv
import json
import time
from pathlib import Path

from kafka import KafkaProducer


CSV_FILE = Path("data-generation/output/agro_prices_150k.csv")
KAFKA_BOOTSTRAP_SERVERS = "localhost:9092"   # или "kafka:9092" в Docker
KAFKA_TOPIC = "prices"
DELAY_SECONDS = 0.01  # пауза между сообщениями (10ms)


def create_producer() -> KafkaProducer:
    return KafkaProducer(
        bootstrap_servers=KAFKA_BOOTSTRAP_SERVERS,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        key_serializer=lambda v: v.encode("utf-8") if v is not None else None,
        linger_ms=50,
        retries=5,
    )


def stream_csv_to_kafka():
    if not CSV_FILE.exists():
        raise FileNotFoundError(f"CSV file not found: {CSV_FILE}")

    producer = create_producer()
    print(f"✅ Connected to Kafka at {KAFKA_BOOTSTRAP_SERVERS}")
    print(f"📤 Streaming data from {CSV_FILE} to topic '{KAFKA_TOPIC}'")

    with CSV_FILE.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)

        for i, row in enumerate(reader, start=1):
            # ключ можно сделать как product#region
            key = f"{row['product']}#{row['region']}"
            producer.send(KAFKA_TOPIC, key=key, value=row)

            if i % 1000 == 0:
                print(f"  → sent {i:,} messages...")
            time.sleep(DELAY_SECONDS)

    producer.flush()
    print("✅ Finished streaming CSV to Kafka")


if __name__ == "__main__":
    stream_csv_to_kafka()
