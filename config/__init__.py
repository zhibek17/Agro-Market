# Config package
# This will ensure that the Celery app is always imported when
# Django starts so that shared_task will use this app.
try:
    from .celery import app as celery_app
    __all__ = ('celery_app',)
except ImportError:
    # Celery не установлен - это нормально для разработки
    celery_app = None
    __all__ = ()
