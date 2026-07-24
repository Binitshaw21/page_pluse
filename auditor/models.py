from django.db import models  # type: ignore[reportMissingModuleSource]
from django.conf import settings  # type: ignore[reportMissingModuleSource]

class AuditHistory(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='audits')
    url = models.URLField(max_length=500)
    http_status = models.IntegerField()
    response_time_seconds = models.FloatField()
    title = models.CharField(max_length=500, null=True, blank=True)
    word_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at'] # Shows newest audits first

    def __str__(self):
        return f"{self.url} audited by {self.user.username}"