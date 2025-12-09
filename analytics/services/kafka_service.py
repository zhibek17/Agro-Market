"""
Сервис для чтения сообщений из Kafka с кэшированием в памяти.
Использует фоновый поток для чтения Kafka и хранения последних сообщений.
"""
import json
import threading
import time
from typing import List, Dict, Optional
from kafka import KafkaConsumer
from kafka.errors import KafkaError
import logging

logger = logging.getLogger(__name__)


class KafkaMessageCache:
    """
    Thread-safe кэш для хранения последних сообщений из Kafka.
    Использует фоновый поток для чтения из Kafka.
    """
    
    def __init__(
        self,
        bootstrap_servers: str = "localhost:9092",
        topic: str = "prices",
        max_messages: int = 50,
        poll_timeout_ms: int = 1000
    ):
        self.bootstrap_servers = bootstrap_servers
        self.topic = topic
        self.max_messages = max_messages
        self.poll_timeout_ms = poll_timeout_ms
        
        self._messages: List[Dict] = []
        self._lock = threading.Lock()
        self._consumer: Optional[KafkaConsumer] = None
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._last_error: Optional[str] = None
        self._is_connected = False
        
    def start(self):
        """Запускает фоновый поток для чтения Kafka."""
        if self._running:
            return
            
        self._running = True
        self._thread = threading.Thread(target=self._consume_loop, daemon=True)
        self._thread.start()
        logger.info(f"Kafka consumer thread started for topic '{self.topic}'")
    
    def stop(self):
        """Останавливает фоновый поток."""
        self._running = False
        if self._consumer:
            try:
                self._consumer.close()
            except Exception as e:
                logger.error(f"Error closing Kafka consumer: {e}")
        self._consumer = None
        logger.info("Kafka consumer thread stopped")
    
    def _consume_loop(self):
        """Основной цикл чтения из Kafka (работает в фоновом потоке)."""
        while self._running:
            try:
                if not self._consumer:
                    try:
                        self._consumer = KafkaConsumer(
                            self.topic,
                            bootstrap_servers=self.bootstrap_servers,
                            value_deserializer=lambda x: json.loads(x.decode('utf-8')) if x else None,
                            auto_offset_reset='latest',  # Читаем только новые сообщения (real-time)
                            consumer_timeout_ms=self.poll_timeout_ms,
                            enable_auto_commit=True,
                            group_id='agro_dashboard_consumer_realtime',  # Уникальная группа для real-time дашборда
                            api_version=(0, 10, 1),  # Явно указываем версию API
                        )
                        self._is_connected = True
                        self._last_error = None
                        logger.info(f"Connected to Kafka at {self.bootstrap_servers}, topic: {self.topic}")
                    except Exception as conn_error:
                        self._is_connected = False
                        self._last_error = f"Connection error: {str(conn_error)}"
                        logger.error(f"Failed to connect to Kafka: {conn_error}")
                        time.sleep(5)
                        continue
                
                # Читаем сообщения (неблокирующий вызов с timeout)
                try:
                    messages = self._consumer.poll(timeout_ms=self.poll_timeout_ms)
                except Exception as poll_error:
                    logger.warning(f"Error polling Kafka: {poll_error}")
                    messages = {}
                
                if messages:
                    new_messages = []
                    for topic_partition, records in messages.items():
                        for record in records:
                            if record.value:
                                try:
                                    msg = {
                                        'timestamp': record.timestamp / 1000 if record.timestamp else time.time(),
                                        'value': record.value,
                                        'partition': record.partition,
                                        'offset': record.offset,
                                    }
                                    new_messages.append(msg)
                                    logger.debug(f"Received message: {record.value}")
                                except Exception as msg_error:
                                    logger.warning(f"Error processing message: {msg_error}")
                                    continue
                    
                    # Добавляем новые сообщения в кэш
                    if new_messages:
                        with self._lock:
                            self._messages.extend(new_messages)
                            # Оставляем только последние max_messages
                            if len(self._messages) > self.max_messages:
                                self._messages = self._messages[-self.max_messages:]
                            logger.info(f"Added {len(new_messages)} messages to cache. Total cached: {len(self._messages)}")
                
            except KafkaError as e:
                self._is_connected = False
                self._last_error = str(e)
                logger.warning(f"Kafka error: {e}. Retrying in 5 seconds...")
                if self._consumer:
                    try:
                        self._consumer.close()
                    except:
                        pass
                    self._consumer = None
                time.sleep(5)  # Пауза перед повторной попыткой
                
            except Exception as e:
                self._is_connected = False
                self._last_error = str(e)
                logger.error(f"Unexpected error in Kafka consumer: {e}")
                if self._consumer:
                    try:
                        self._consumer.close()
                    except:
                        pass
                    self._consumer = None
                time.sleep(5)
    
    def get_latest_messages(self, limit: int = 20) -> Dict:
        """
        Возвращает последние сообщения из кэша.
        
        Args:
            limit: Максимальное количество сообщений для возврата
            
        Returns:
            Dict с ключами:
            - messages: список сообщений
            - is_connected: статус подключения к Kafka
            - error: текст ошибки (если есть)
        """
        with self._lock:
            messages = self._messages[-limit:] if limit < len(self._messages) else self._messages
            # Форматируем сообщения для фронтенда
            formatted = []
            for msg in messages:
                value = msg.get('value', {})
                formatted.append({
                    'timestamp': msg.get('timestamp', time.time()),
                    'product': value.get('product', 'Unknown'),
                    'region': value.get('region', 'Unknown'),
                    'price': value.get('price', 0),
                    'date': value.get('date', ''),
                    'volume': value.get('volume', 0),
                })
            # Сортируем по времени (новые первыми)
            formatted.sort(key=lambda x: x['timestamp'], reverse=True)
            
            return {
                'messages': formatted,
                'is_connected': self._is_connected,
                'error': self._last_error,
                'total_cached': len(self._messages),
            }


# Глобальный экземпляр кэша (singleton)
_kafka_cache: Optional[KafkaMessageCache] = None
_cache_lock = threading.Lock()


def get_kafka_cache() -> KafkaMessageCache:
    """Получает или создает глобальный экземпляр Kafka кэша."""
    global _kafka_cache
    
    if _kafka_cache is None:
        with _cache_lock:
            if _kafka_cache is None:
                # Настройки из переменных окружения или значения по умолчанию
                import os
                bootstrap_servers = os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092')
                topic = os.getenv('KAFKA_TOPIC', 'prices')
                
                _kafka_cache = KafkaMessageCache(
                    bootstrap_servers=bootstrap_servers,
                    topic=topic,
                    max_messages=50,
                )
                _kafka_cache.start()
                logger.info("Kafka cache initialized and started")
    
    return _kafka_cache

