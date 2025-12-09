from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)


class AnalyticsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'analytics'  # <--- ВАЖНО: просто 'analytics', БЕЗ 'apps.analytics'
    
    def ready(self):
        """Инициализация при запуске Django приложения."""
        # Инициализируем Kafka кэш в фоновом режиме
        try:
            from .services.kafka_service import get_kafka_cache
            cache = get_kafka_cache()
            logger.info("Kafka cache service initialized")
        except Exception as e:
            logger.warning(f"Failed to initialize Kafka cache: {e}. Kafka real-time features will be unavailable.")