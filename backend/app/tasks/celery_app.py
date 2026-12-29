"""Celery application configuration wired to Redis (with eager mode for dev/tests)."""

from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "hireflow",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_always_eager=settings.celery_task_always_eager,
    task_eager_propagates=True,
)
