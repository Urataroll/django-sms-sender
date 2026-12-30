from django.db import models


class SMSLog(models.Model):
    """One record per sending attempt (powers the history/dashboard feature)."""

    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted to provider"
        FAILED = "failed", "Failed"

    recipient = models.CharField(max_length=20)
    message = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices)
    detail = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.recipient} [{self.status}] {self.created_at:%Y-%m-%d %H:%M}"
