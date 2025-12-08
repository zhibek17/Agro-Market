from kafka import KafkaProducer
import json
import time

def main():
    producer = KafkaProducer(
        bootstrap_servers="localhost:9092",   # используется когда Kafka запущена через docker-compose на Windows
        value_serializer=lambda x: json.dumps(x).encode("utf-8")
    )

    message = {
        "product": "Potato",
        "region": "Bishkek",
        "date": "2025-01-01",
        "price": 55.5,
        "volume": 120,
    }

    print("🚀 Kafka producer started. Sending messages every 5 seconds...")

    try:
        while True:
            producer.send("prices_topic", value=message)
            print("✔ Sent message:", message)
            time.sleep(5)
    except KeyboardInterrupt:
        print("\n🛑 Stopped by user")
    finally:
        producer.close()

if __name__ == "__main__":
    main()
