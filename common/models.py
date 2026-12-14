from django.conf import settings
from django.db import models


class Stamped(models.Model):
    """모든 업무 테이블의 공통 필드: 누가·언제 만들고 고쳤나."""
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   null=True, blank=True, related_name='+')
    updated_at = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                   null=True, blank=True, related_name='+')

    class Meta:
        abstract = True

