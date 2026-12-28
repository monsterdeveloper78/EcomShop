from django.db import models, transaction


class ScheduledJob(models.Model):
    code = models.CharField(max_length=60, unique=True)
    name_fa = models.CharField(max_length=120)
    interval_minutes = models.PositiveIntegerField(default=15)
    is_enabled = models.BooleanField(default=True)
    is_running = models.BooleanField(default=False)
    last_run_at = models.DateTimeField(null=True, blank=True)
    last_status = models.CharField(max_length=40, default="idle")

    @classmethod
    @transaction.atomic
    def acquire_lock(cls, code: str) -> bool:
        job = cls.objects.select_for_update().get(code=code)
        if not job.is_enabled or job.is_running:
            return False
        job.is_running = True
        job.save(update_fields=["is_running"])
        return True

    @classmethod
    @transaction.atomic
    def release_lock(cls, code: str, status_text: str = "success") -> None:
        from django.utils import timezone

        job = cls.objects.select_for_update().get(code=code)
        job.is_running = False
        job.last_run_at = timezone.now()
        job.last_status = status_text
        job.save(update_fields=["is_running", "last_run_at", "last_status"])
