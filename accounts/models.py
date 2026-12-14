from django.contrib.auth.models import AbstractUser
from django.db import models


class Department(models.Model):
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=100)
    # 2권에서 부서 트리로 넓힐 자리. 1권에서는 늘 비워 둔다.
    parent = models.ForeignKey('self', on_delete=models.PROTECT, null=True, blank=True,
                               related_name='children')
    is_active = models.BooleanField(default=True, db_default=True)

    def __str__(self):
        return self.name


class User(AbstractUser):
    employee_no = models.CharField(max_length=20, unique=True, null=True, blank=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, null=True, blank=True,
                                   related_name='members')
    position_code = models.CharField(max_length=30, blank=True)  # 공통 코드 POSITION
    retired_at = models.DateField(null=True, blank=True)

