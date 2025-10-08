from celery import Celery

celery_app = Celery(
    "video_tasks",
    broker="redis://localhost:6379/0",  # Redis as broker
    backend="redis://localhost:6379/0", # Redis to store results
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
)
